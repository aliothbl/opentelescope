# Technical Specification: roman-explorer core

**SPEC:** SPEC-20261208-1848-roman-explorer-nucleo · **PRD:** prd.md (FR-1..FR-19) · **Date:** 2026-12-08 19:22

## Executive Summary

The core is a Python package with a `src/` layout (`roman_explorer`), one module per responsibility and a thin `typer` CLI on top. Public functions take and return simple types (`Path`, `ndarray`, `astropy.table.Table`, dataclasses). The details of the Roman libraries stay hidden in three modules: `archive` wraps `astroquery.mast.MastMissions(mission="roman_wfi")`, `io` wraps `roman_datamodels.open`, and `convert` wraps `gwcs.WCS.to_fits_sip`. A `RomanImage` (dataclass) is the contract between `io`, `viz`, `convert` and, later, `catalog`.

The strategy is outside-in and offline first. Tests use small synthetic ASDF (`roman_datamodels.maker_utils`) and a fake MAST injected by a fixture. Robustness against the unstable MAST comes from `tenacity` (exponential backoff), an on-disk search cache (JSON + ECSV, valid for 24 h) and atomic downloads (a private directory next to the target followed by rename, with a size check). Versions are pinned in `uv.lock`. CI runs ruff, mypy and pytest on 3.11 and 3.12.

## System Architecture

### Component Overview

All components are new (the repository has no code yet):

- `src/roman_explorer/config.py`: the `Settings` dataclass (cache directory, timeout, retries, search TTL), resolved from parameter, then `ROMAN_EXPLORER_CACHE`, then `XDG_CACHE_HOME`, then `~/.cache/roman-explorer`. Exposes `mast_token()`, which reads `MAST_API_TOKEN` in memory.
- `ids.py`: `DatasetId` (frozen dataclass) and `parse_id` (FR-6). Per-component regex, with a message that names the invalid component. No dependencies.
- `errors.py`: the `RomanExplorerError` hierarchy, with `InvalidDatasetId`, `MastUnavailable`, `AuthRequired`, `UnsupportedLevel` and `NoWcs` (removed 2026-12-09 20:02, feature review L-2: never raised, `NoWcsWarning` replaced it; warnings `NoWcsWarning`, `NoValidPixelsWarning`, `AstrometryWarning`, `TruncatedSearchWarning`). The CLI turns this hierarchy into a message plus an exit code.
- `archive.py`: `search`, `download` and `_client()` (FR-1..FR-5). Uses `config`, `ids` and the search cache (`_search_cache`, private).
- `io.py`: `open_image`, `read_meta`, `summary`, `RomanImage` and `ImageSummary` (FR-7..FR-10).
- `viz.py`: `preview` and `save_png` (FR-13, FR-14). Consumes `RomanImage`.
- `convert.py`: `to_fits` and `sip_error_arcsec` (FR-11, FR-12). Consumes `RomanImage`.
- `cli.py`: `typer` app `roman`, with the `search`, `download`, `info`, `preview` and `to-fits` commands (FR-15, FR-16). Entry-point script `roman = "roman_explorer.cli:app"`.
- `color.py` and `catalog.py`: not created. Only the empty `color` and `catalog` extras are declared in `pyproject.toml`.
- Repository root: `pyproject.toml`, `uv.lock`, `README.md`, `LICENSE` (BSD-3-Clause), `.github/workflows/ci.yml`. The `.gitignore` gains `data/`, `*.asdf`, `*.fits`, `.venv/` and caches.

Data flow:

```
CLI/notebook → archive.search ─(MAST + 24h cache)→ Table
             → archive.download ─(file cache)→ list[Path]
             → io.open_image(Path) → RomanImage ─┬→ viz.preview/save_png → Figure/PNG
                                                  └→ convert.to_fits → Path (.fits)
```

## Implementation Design

### Main Interfaces

```python
# ids.py
def parse_id(dataset_id: str) -> DatasetId: ...        # raises InvalidDatasetId(component=..., expected=...)

# archive.py
def search(*, target: str | None = None, ra: float | None = None, dec: float | None = None,
           radius: str = "3 arcmin", program: int | None = None, filter: str | None = None,
           level: Literal["L1", "L2", "L3"] = "L2", refresh: bool = False,
           settings: Settings | None = None) -> Table: ...
def download(products: Table | str | Sequence[str], dest: Path | None = None,
             *, settings: Settings | None = None, progress: bool = True) -> list[Path]: ...

# io.py
def open_image(path: Path | str, *, apply_dq: bool = False, bad_bits: int = DO_NOT_USE) -> RomanImage: ...
def read_meta(path: Path | str) -> dict[str, Any]: ...  # works on L1/L2/L3
def summary(path: Path | str) -> ImageSummary: ...

# viz.py
def preview(image: RomanImage, *, stretch: str = "asinh", percentiles: tuple[float, float] = (0.5, 99.5),
            cmap: str = "gray", ax: Axes | None = None) -> Figure: ...
def save_png(image: RomanImage, path: Path | str, *, size: int = 2048, stretch: str = "asinh",
             percentiles: tuple[float, float] = (0.5, 99.5), cmap: str = "gray", bad_bits: int = DO_NOT_USE) -> Path: ...

# convert.py
def to_fits(path: Path | str, out: Path | str | None = None, *, overwrite: bool = False,
            max_pix_error: float = 0.1) -> Path: ...
def sip_error_arcsec(gwcs_obj: gwcs.WCS, header: fits.Header, shape: tuple[int, int], *, n: int = 64) -> float: ...
```

### Data Models

- **`DatasetId`** (frozen): `program:int`, `plan:int`, `pass_:int`, `segment:int`, `observation:int`, `visit:int`, `exposure:int`, `detector:str` (`wfi01`..`wfi18`), `filter:str` (`f062|f087|f106|f129|f146|f158|f184|f213`), `raw:str`, and the properties `detector_num` and `group_key` (to group exposures by filter). Format: `r` + 5 program digits + 2 plan + 3 pass + 3 segment + 3 observation + 3 visit, followed by `_` + 4 exposure digits + `_wfiNN_fXXX`. Each component is validated separately, so the message says, for example: "program: expected 5 digits, got 8". The exact slicing is confirmed against the intake's example ID in the test.
- **`RomanImage`**: `data: ndarray` (float32), `err: ndarray`, `dq: ndarray[uint32]`, `wcs: gwcs.WCS | None`, `meta: dict` (the `meta` tree converted with `to_flat_dict`/`dict`), `level: Literal["L2","L3"]`, `unit: astropy.units.Unit`, `path: Path`. With `apply_dq=True`, `data` and `err` come back as `numpy.ma.MaskedArray` with `mask = (dq & bad_bits) != 0`. The raw array stays accessible in `.dq`.
- **Unit (FR-7/FR-12):** in `roman_datamodels` 0.22 the arrays are plain `ndarray` and the unit comes from the schema. Rule: in L2, `MJy/sr` if `meta.cal_step.flux == "COMPLETE"`, otherwise `DN/s`. In L3, `MJy/sr`. The rule is centralized in `io._infer_unit` and tested in both cases.
- **Deviations found in task 3.0 (2026-12-09 07:45, against the installed rdm 0.22; journal decision 2026-12-09):**
  - L3 `MosaicModel` has **no `dq` array**. `RomanImage.dq` for L3 is **derived**: `DO_NOT_USE` where `weight <= 0` (no coverage) or `data` is not finite, 0 elsewhere. The L3 `DQ` HDU written by `convert` (task 4.0) therefore holds derived flags, and its header must say so.
  - `meta` is a **nested** plain dict (JSON-serializable: `Time` → ISO string, `QTable` → list of row dicts, non-finite floats → `None`, gwcs left out), not `to_flat_dict`. Example: `meta["instrument"]["detector"]`.
  - `ImageSummary` gains `path` and `center_source` (`"wcs"`, `"wcsinfo"` or `None`); schema placeholders (`-999999`, `999999`, `"?"`, `"N/A"`) are reported as unknown. `summary` also covers L1 (unit `DN`, 3-D shape), so `roman info` needs no level branching.
  - Only `ScienceRawModel` is L1. Any other Roman model (reference file, catalog, association) makes `open_image`/`summary` raise `UnsupportedLevel`; `read_meta` works on any model with metadata.
  - New `errors.UnreadableFile`: missing path, not a file, not ASDF, or not readable as a Roman product. Files are opened with `asdf.open` first (inside an `ExitStack`), because `rdm.open(path)` leaks the handle of a non-Roman ASDF file.
- **Deviations found in task 4.0 (2026-12-09 09:50, gwcs 0.24 / astropy 8; journal decision 2026-12-09 "task 04 convert.py"):**
  - The WCS goes to `SCI`, `ERR` **and** `DQ`. `DQ` carries `DQSOURCE` = `pipeline` (L2) or `derived` (L3). The primary header adds `TELESCOP`, `INSTRUME`, `LEVEL` and `FILENAME`; keywords with placeholder values are omitted.
  - `BUNIT`: `MJy sr-1` (FITS-standard form of MJy/sr); `DN/s` in generic form, since `DN` is not FITS-standard.
  - No WCS, a SIP fit that does not converge, an error above 0.1″ or an unmeasurable error are **Python warnings** (`errors.RomanExplorerWarning` → `NoWcsWarning`, `AstrometryWarning`), not exceptions: the FITS is still written. The CLI (task 8.0) prints them as `warning:` lines.
  - `sip_error_arcsec` ignores grid points where the gwcs is undefined (NaN outside its `bounding_box`) and returns `nan` if none is defined; then `WCSERRMX` is not written. `WCSERRMX` keeps 6 significant digits.
  - New `errors.OutputExists`: output exists without `overwrite`, or output = input. `out` may be a file, an existing directory or a path ending in `/`. The write goes to `<out>.part` and is renamed.
  - Placeholder-aware meta readers live in `roman_explorer/_meta.py` (`meta_number`, `meta_text`), shared by `io` and `convert`.
- **Deviations found in task 5.0 (2026-12-09 11:25; journal decision 2026-12-09 "task 05 viz.py"):**
  - Signatures: `preview(image, *, stretch="asinh", percentiles=(0.5, 99.5), cmap="gray", ax=None, bad_bits=DO_NOT_USE, bad_color="cyan") -> Figure`; `save_png` as above. Invalid `stretch`/`cmap`/`percentiles`/`bad_color`/`size` → `ValueError` listing what is accepted.
  - `preview` draws invalid pixels (dq & `bad_bits`, non-finite) in `bad_color` (cyan, outside gray/viridis/magma) with a legend "flagged or non-finite pixel"; only `save_png` makes them transparent. So the CLI's `roman preview --axes` (figure) shows bad pixels in cyan and `--no-axes` (PNG) shows them transparent.
  - All pixels bad → `errors.NoValidPixelsWarning` (pixel axes in `preview`, fully transparent PNG in `save_png`); no WCS → `NoWcsWarning`.
  - `ImageNormalize(clip=False)`: `clip=True` drops the mask in astropy 8. Colorbar ticks are evenly spaced along the bar. Figures are built without pyplot. `save_png` reduces with `block_reduce(func=np.mean)` in float32 (partial edge blocks are dropped) and refuses a `size` that would reduce the shorter side to 0.
- **Deviations found in tasks 6.0–7.0 (2026-12-09 16:20, astroquery 0.4.12; journal decisions 2026-12-09 "task 6.0 …" and "task 7.0 …"):**
  - `search` has a `limit` parameter (default 5000) and makes one `query_criteria` call. New errors `MastQueryError` (rejected query, unknown target) and `UnexpectedMastResponse` (unreadable answer, missing column). `requests` is a direct dependency.
  - Timeout: astroquery reads `conf.timeout` (whole seconds) only when the client is built, so `_client` builds it inside `conf.set_temp`, mounts an adapter with a socket timeout on its session, and the whole exchange runs under a temporary `socket.setdefaulttimeout` (covers astroquery's bare `requests.get` calls). A session hook raises HTTP 5xx before astroquery folds 500 into `InvalidQueryError`, so 500 is retried. `LoginError` → `AuthRequired`.
  - Download uses `get_product_list` + `filter_products(extension="asdf")` + per-file `download_file(..., cache=False, verbose=True)`, not `download_products`. Each attempt writes into a private `.download-*` directory next to the target (not `<file>.part`), checks the size and `os.replace`s the file; the directory is always removed, and ones older than 24 h (killed processes) are cleaned up. `download_file`'s error status is rebuilt into `HTTPError`/`ConnectionError` for the retry. A stream cut mid-transfer (`ChunkedEncodingError`) is retried; a size mismatch after a complete transfer raises `UnexpectedMastResponse` and is not retried. The progress bar is hidden by raising astroquery's log level (never `verbose=False`, which buffers the whole file in memory).
  - Tests inject the fake by patching `archive.MastMissions` (not `archive._client`), so `_client`'s own logic runs in every test.
- **Deviations found in task 9.0 (2026-12-09 17:25, remote run against the real MAST; journal 16:48 and user decisions 17:08: "Upgrade now, inside this SPEC (Recommended)", "Use program 1006 (Recommended)"):** these replace the older statements below about pins, `maker_utils` and the L3 metadata paths.
  - **Stack:** public Roman files are written with roman_datamodels 1.2.0 / rad 1.2.1 / asdf 6.0 / gwcs 1.0.3; rdm 0.22 cannot open them ("Unknown datamodel type: TaggedDict"). Pins: `roman_datamodels>=1.2,<1.3`, `asdf>=4.1`, `asdf-astropy>=0.8`, `gwcs>=1.0,<1.1` (lock: rdm 1.2.0, rad 1.2.1, asdf 6.0.0, asdf-astropy 0.12.0, gwcs 1.0.3).
  - **L3 metadata (rdm 1.2 `MosaicModel`):** filter in `meta.instrument.optical_element`, program in `meta.observation.program`, exposure time in `meta.coadd_info.exposure_time`, `DATE-OBS` from `meta.coadd_info.time_first` (`meta.basic` and `meta.resample.product_exposure_time` no longer exist). L3 still has no `dq`; the derived `dq` rule is unchanged.
  - **Fixtures:** `maker_utils` was removed; `tests/conftest.py` uses `Model.create_fake_data(shape=...)`. The L2 `cal_step` is optional and, when present, needs every step its schema lists (built from `roman_datamodels.get_latest_schema`). The L2 `err` is float16 in the schema (`io` still returns float32). Every rdm 1.2 model has `meta`, so the `read_meta` "no metadata" branch is tested with a stub.
  - **MAST `roman_wfi` columns:** dataset `fileSetName`, program `program`, filter `optical_element` (upper case), level `productLevel` with digit values (`"2"`, `"3"`; exposures read `"1, 2"`, skycells `"3, 4"`). Product lists: `filename`, `size`, `uri`, `file_suffix`.
  - **Download = one science file per dataset:** an L2 dataset lists about 24 products, among them ~15 CRDS reference files of up to 738 MB. `download` keeps only the `.asdf` whose suffix matches the level (`_cal` L2, `_coadd` L3, `_uncal` L1), and fails with `MastQueryError` if there is none. The level comes from `download(level=...)` / `roman download --level`, else the search's metadata, else a single-level `productLevel` value, else the ID kind (exposure → L2, L3 skycell `r01006_p_v…_<filter>` → L3).
  - **Measured:** `WCSERRMX` = 0.0057″ on `r0100601001001001001_0001_wfi01_f213_cal.asdf` (README).
- **`ImageSummary`** (dataclass, with tabular `__str__`): level, filter, detector (`None` in L3), `exposure_time` (s), `center: SkyCoord | None` (the WCS evaluated at the central pixel; fallback `meta.wcsinfo.ra_ref/dec_ref`), `shape`, `unit`.
- **On-disk cache** (`<cache>/`):
  - `searches/<sha256(normalized params)>.ecsv`, with `created_at` (UTC) in the table metadata. Valid while `now - created_at < ttl` (24 h), and `refresh=True` ignores it. The token never enters the hash or the file.
  - `files/<dataset_id>/<file>`: the download goes to a private `.download-*` directory next to it and is moved in only if the size matches the `size` reported by MAST. An existing file with the same size is skipped (FR-2). (Changed in task 7.0 from `<file>.part`: see the deviations above.)

### API Endpoints

Not applicable: the package exposes no HTTP. The external surface is the CLI:

| Command | Main options | Calls |
|---|---|---|
| `roman search` | `--target`, `--ra/--dec/--radius`, `--program`, `--filter`, `--level`, `--refresh`, `-o table.ecsv` | `archive.search` |
| `roman download` | `IDS...` or `--from table.ecsv`, `--dest` | `archive.download` |
| `roman info` | `FILE` | `io.summary` (L1 via `read_meta`) |
| `roman preview` | `FILE -o png`, `--stretch`, `--pmin/--pmax`, `--cmap`, `--size`, `--axes/--no-axes` | `viz.preview` / `viz.save_png` |
| `roman to-fits` | `FILE`, `-o`, `--overwrite` | `convert.to_fits` |

Global `--debug` option: shows the stack trace. Without it, a `RomanExplorerError` becomes a message on stderr with a textual prefix (`error:`, `warning:`), not relying on color, and exit code 1. A usage error becomes exit code 2 (typer/click default).

## Integration Points

- **MAST, via `astroquery.mast.MastMissions(mission="roman_wfi", mast_token=...)`:** this is the class documented for per-mission search (`query_criteria`, `query_region`, `get_product_list`, `filter_products`, `download_products`). It replaces the `Observations(obs_collection="ROMAN")` planned in `main.md`, because the Roman documentation does not list that collection. The Roman column names (program, filter, level) are not documented. They live in a single map `archive._COLUMNS`, discovered with `get_column_list()` in the first `remote` test and saved as a fixture (`tests/data/roman_wfi_columns.json`). The level (L1/L2/L3) is filtered by column, if one exists, or by the product suffix (`_uncal`/`_cal`/`_coadd`), confirmed in the same test.
- **Authentication (FR-5):** `MAST_API_TOKEN` is read from `os.environ` only when the client is created and passed as `mast_token`. `store_token`/keyring are not used, nothing goes to disk, and the `repr` of `Settings` does not include the token. A 401/403 becomes `AuthRequired("set MAST_API_TOKEN (a MyST token, valid for 60 days)")`. A test ensures the token value does not appear in the log or the cache.
- **Retry (FR-3):** the `tenacity.retry` decorator wraps the search, `get_product_list` and the download of each file. Parameters: `stop_after_attempt(settings.retries=5) | stop_after_delay(settings.max_wait)`, `wait_exponential(multiplier=2, min=2, max=60)` and `retry_if_exception(_is_transient)`. Transient errors: `requests.Timeout`, `ConnectionError`, HTTP 5xx and 429. A 4xx fails immediately. The HTTP timeout comes from `astroquery.mast.conf.timeout = settings.timeout` (default 120 s). On each retry, `before_sleep` logs a WARNING ("MAST did not respond, attempt 2/5 in 4 s"). Once the attempts are exhausted, it raises `MastUnavailable` with the cause.
- **Download:** per-file `download_file` into a private directory next to the target, followed by a size check and `os.replace` into the cache (task 7.0 deviation; it replaced `download_products(..., download_dir=tmp, flat=True)`). Progress comes from astroquery itself (spinner/log) and from one line per file in the CLI.
- **Roman format:** `roman_datamodels.open(path)` (in a `with`). `ImageModel` is L2 and `MosaicModel` is L3. `ScienceRawModel`, or any other model, is treated as L1: `read_meta` works and `open_image` raises `UnsupportedLevel("L1 files are raw ramps; use romancal to reduce them")`. Arrays are copied (`np.array(..., copy=True)`) before closing the file, so the file is not kept open via memmap.
- **FITS (FR-11/FR-12):** `hdr_wcs = image.wcs.to_fits_sip(bounding_box=((0,nx-1),(0,ny-1)), max_pix_error=0.1, degree=None)`. Output with a `PrimaryHDU` (metadata: `FILTER`, `DETECTOR`, `EXPTIME`, `PROGRAM`, `DATE-OBS`, `ORIGIN=roman-explorer`, `RE_VER`) and `ImageHDU`s `SCI` (WCS + `BUNIT`), `ERR` (WCS + `BUNIT`) and `DQ` (uint32). The astrometry error (`sip_error_arcsec`) compares, on a 64×64 grid that includes the edges, `image.wcs(x, y)` with `astropy.wcs.WCS(hdr).pixel_to_world(x, y)` via `SkyCoord.separation`. The maximum goes into the `SCI` header as `WCSERRMX` (arcsec), with a comment, and is logged. Without a WCS, `to_fits` writes without astrometry and emits a warning (`NoWcsWarning`).
- **Visualization:** `astropy.visualization.ImageNormalize(interval=AsymmetricPercentileInterval(pmin,pmax), stretch=AsinhStretch()|LinearStretch()|LogStretch()|SqrtStretch())`, computed over valid pixels only. With a WCS, `fig.add_subplot(projection=image.wcs)` produces RA/Dec axes (gwcs implements APE 14). Without a WCS, or with all pixels bad, the axes are in pixels and a warning is emitted. `save_png` downsamples by block mean (`astropy.nddata.block_reduce`, factor `ceil(max(shape)/size)`), applies the normalization and writes RGBA with `matplotlib.pyplot.imsave`, with alpha = 0 where `(dq & bad_bits) != 0` or where the data is not finite. The backend is `Agg`. (Changed 2026-12-09 19:45, BUG-02 from QA round 1: when reducing, each block is the mean of its valid pixels only, and is transparent only when it has no valid pixel; the first version blanked any block with one bad pixel, 7–23% of the PNG on real L2 data.)

## Testing Approach

### Unit Tests

- `tests/conftest.py`: `session` fixtures that generate with `maker_utils`, in `tmp_path_factory`, the files `l2.asdf` (`mk_level2_image(shape=(64,64), n_groups=2)`), `l3.asdf` (`mk_level3_mosaic(shape=(64,64), n_images=1)`) and `l1.asdf` (`mk_level1_science_raw(shape=(2,72,72))`). The data are a Gaussian over noise, some pixels carry `DO_NOT_USE`, and the unit is controlled via `meta.cal_step.flux`. The synthetic WCS is `mk_wcs()` (TAN, 0.1″/px). A variant with polynomial distortion tests the SIP. An `autouse` fixture blocks the network (`socket.socket` raises an error), except in `@pytest.mark.remote` tests.
- `test_ids.py`: the intake ID decomposed, a table of IDs invalid per component (the message contains the component), detector `wfi19` and unknown filter.
- `test_archive.py`: the fake MAST is a class imitating `MastMissions` (`query_criteria`, `get_product_list`, `filter_products`, `download_file`), injected by `monkeypatch` into `archive.MastMissions` (task 6.0 deviation; planned: `archive._client`). Scenarios: filters become the expected criteria; the search cache serves the second call (the fake MAST is called once) and expires with a controlled clock (25 h); `refresh=True` queries again; a timeout followed by success results in 3 calls, with `wait` zeroed in tests; exhausted attempts result in `MastUnavailable`; a 404 is not retried; a complete file is skipped and a partial/mismatched size is downloaded again; the token from `monkeypatch.setenv` reaches the constructor and does not appear in `caplog` or in the cache files.
- `test_io.py`: L2 and L3 with shapes, dtypes, non-null `wcs` and unit in both cases; `apply_dq` masks only `DO_NOT_USE`; `read_meta` on L1; `open_image(L1)` raises `UnsupportedLevel`; `summary` returns the fields and a center consistent with the WCS.
- `test_viz.py`: the figure with a WCS has `WCSAxes` axes; without a WCS or with everything bad, pixel axes and a warning; the PNG read back has `max(shape) <= size` and alpha 0 on bad pixels.
- `test_convert.py`: the FITS has 4 HDUs with names, `BUNIT`, metadata and `WCSERRMX`; `astropy.wcs.WCS(SCI)` is valid; `pixel_to_world` at 5 points agrees with gwcs within `WCSERRMX`; the no-WCS case emits a warning.
- `test_cli.py`: `typer.testing.CliRunner` for each command over the fixtures and the fake MAST; `--help` for all; invalid ID and missing file exit with code ≠ 0, a readable message and no `Traceback`.

### Integration Tests

- `tests/remote/test_mast_live.py` (`@pytest.mark.remote`, outside the default suite: `addopts = -m "not remote"`): real search `program=1004, level=L2, limit=5`, saves the column list to the fixture and downloads one file, followed by `open_image` and `to_fits`. Run by hand with `uv run pytest -m remote`.

### E2E Tests

There is no UI. The E2E is the manual criterion in `main.md`: a real program-1004 ID run through `download → info → preview → to-fits` and the FITS opened in DS9. The evidence (commands, `WCSERRMX` and a DS9 screenshot) goes into `evidence/`.

## Development Sequencing

### Build Order

1. **Skeleton:** install uv, create `pyproject.toml` (hatchling, Python `>=3.11`, empty `color`/`catalog` extras, `dev` group), `uv.lock`, ruff/mypy/pytest configuration, `.gitignore`, `LICENSE`, `ci.yml` and `errors.py`/`config.py`. The manifest's `commands` labels are filled with `uv run pytest`, `uv run mypy src` and `uv run ruff check .`. It comes first because it unblocks CI and the type gate.
2. **`ids.py`:** has no dependencies.
3. **`io.py` and the synthetic fixtures:** the base for `viz` and `convert`.
4. **`convert.py`:** the gate path (FITS in DS9) and the astrometry metric.
5. **`viz.py`.**
6. **`archive.py` with the fake MAST:** independent of 3 to 5 and can be done in parallel.
7. **`cli.py`:** depends on all of the above.
8. **README and `remote` test,** then the manual test with the real ID and recording the astrometry error in the README.

### Technical Dependencies

- **uv installed for the user** (official installer in `~/.local/bin`) and `uv python install 3.11`. The system Python is 3.10. Authorized by the user on 2026-12-08 19:22.
- **Pinned versions** (the newest compatible on the index on 2026-12-08), with a minor-version upper bound on the Roman libs: `roman_datamodels==0.22.*` (which pulls `rad==0.22.*`), `asdf>=3.3,<4` (resolved 3.5.0: `rad` 0.22 requires `asdf<4`, journal decision 2026-12-08 20:17), `asdf-astropy`, `gwcs>=0.24,<0.25`, `astroquery>=0.4.12`, `astropy>=7`, `numpy>=2`, `matplotlib`, `typer`, `tenacity`. Dev group: `pytest`, `ruff`, `mypy`. `uv lock` resolves the combination.
- MAST reachable only for the `remote` test and the manual one. A real program-1004 ID is still open, to be chosen at the time of the manual test.

## Monitoring and Observability

The package is local and has no metrics. The minimum viable approach is:

- `logging.getLogger("roman_explorer.<module>")`, with no handler configured in the library (library convention). The CLI configures WARNING by default, INFO with `-v` and DEBUG with `--debug`.
- **WARNING:** retries against MAST, file without a WCS, all pixels bad, SIP error above 0.1″.
- **INFO:** search served from cache (with its age), file skipped because it is already complete, computed `WCSERRMX`.
- **DEBUG:** normalized query parameters. The token is never logged, not even masked.

## Technical Considerations

### Key Decisions

- **`MastMissions("roman_wfi")` instead of `Observations(obs_collection="ROMAN")`:** it is the interface the astroquery documentation lists for Roman. Trade-off: the column names are not documented and are isolated in a map validated by the `remote` test.
- **Bad pixels = only `DO_NOT_USE` by default**, with configurable `bad_bits` (user's choice on 2026-12-08 19:22). Conservative for the catalogs: the user decides whether to exclude saturation and cosmic rays.
- **Cache in `~/.cache/roman-explorer`** (XDG, overridable by `ROMAN_EXPLORER_CACHE` or parameter; user's choice). It stays outside the repository and is shared across projects.
- **Search cache in ECSV + hash of the parameters** instead of `requests-cache`/SQLite: no extra dependency, readable and with an explicit TTL. Rejected: astroquery's own cache (`cache=True`), which has no controllable TTL and does not cover failures.
- **Atomic download (private `.download-*` directory + `os.replace`) with a size check:** covers an interrupted download. Rejected: hash checking, because MAST does not guarantee a per-product checksum for Roman.
- **`RomanImage` with copied arrays and the file closed:** costs memory (tens of MB for L2), but avoids open handles and invalid memmaps. A large L3 still fits in memory for local use. Lazy loading is left for the future, if needed.
- **SIP with `max_pix_error=0.1` and the error measured on a grid that includes the edges:** meets FR-12 with a verifiable number in the header. Rejected: writing the gwcs as an ASDF-in-FITS extension, which DS9 does not read.
- **Rejected: `romancal` as a dependency.** It is heavy, and the core does not reduce data (same verdict as `main.md`).

### Known Risks

- **Unknown `roman_wfi` column and level names:** the search may filter incorrectly. Mitigation: a single map, a `remote` test that validates and saves the columns, and an error message listing the available columns.
- **`roman_datamodels`/`asdf` incompatibility, or a changing `maker_utils` API** (future versions may replace it with `Model.create_fake_data`). Mitigation: minor-version bound, fixtures isolated in `conftest.py`, CI.
- **Inaccurate SIP at the edges for strong distortions:** the error is measured and recorded; above the threshold there is a warning, and the README documents the actual value for the test field.
- **Little public data until 2027-01-01:** the tests are all synthetic; the manual test depends on a public program-1004 L2 existing.
- **Memory with large L3 mosaics:** the risk is accepted in the core; the PNG's `block_reduce` operates on the copy.

### Standard Skills Compliance

- `.claude/skills/sdd-*`: the SDD pipeline (create-tasks, run-task + `sdd-task-reviewer`, run-qa, review-feature) is the next step.
- Context7 MCP unavailable in this session. The APIs were verified by reading the wheels of `roman_datamodels` 0.22.0, `rad` 0.22.0, `gwcs` 0.24.0 and `astroquery` 0.4.12, and the Roman Data Handbook and astroquery (MastMissions) documentation.
- `frontend-design`: not applicable (no UI). `dataviz` (user skill): load it in the `viz.py` task. The colormap follows the PRD (grayscale by default, perceptually uniform maps as alternatives).
- Project conventions: CLAUDE.md (temporary files in the SPEC's `tmp/`, commits with the `Spec:` trailer), CONSTITUTION.md (empty) and the manifest's `commands` (filled in task 1). All code, user-facing messages and docs are in English (user decision 2026-12-08 20:18).

### Relevant and Dependent Files

- New: `pyproject.toml`, `uv.lock`, `README.md`, `LICENSE`, `.github/workflows/ci.yml`, `src/roman_explorer/{__init__,config,errors,ids,archive,io,viz,convert,cli}.py`, `tests/{conftest,test_ids,test_archive,test_io,test_viz,test_convert,test_cli}.py`, `tests/remote/test_mast_live.py`, `tests/data/roman_wfi_columns.json`.
- Modified: `.gitignore`, `docs/.spec-system.json` (`commands`), `docs/ARCHITECTURE.md` (region→feature map), `docs/features/{archive,io,viz,cli}.md` (at close).
- Do not touch: `.github/workflows/docs-gate.yml` (the project CI is a separate workflow).
