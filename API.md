# Python API

The public API of `roman-explorer` is what this page lists: the names exported by
`roman_explorer` and the `__all__` of its public modules. Everything else, in
particular any name starting with `_`, is internal and may change in any release.
Changes follow the [versioning policy](#versioning) below and are recorded in
[CHANGELOG.md](CHANGELOG.md).

```python
import roman_explorer as rx

found = rx.search("jwst", target="M16", level="L3", since="2022-06-01", limit=5)
paths = rx.download("jwst", found[:1])  # one _i2d.fits into the cache
image = rx.open_image(paths[0], apply_dq=True)
rx.save_png(image, "pillars.png", size=1024)
```

`import roman_explorer` is fast: each name below is imported the first time it is used.

## Top level: `roman_explorer`

| Name | What it is |
|---|---|
| `search(mission, **criteria)` | Search a mission at MAST (`"roman"`, `"jwst"`, `"hst"`): `target` or `ra`/`dec` + `radius`, `program`, `instrument`, `filter`, `level` (`"L1"`, `"L2"`, `"L3"`), `limit`, `since`, `with_size`, `refresh`, `settings`. Returns an astropy `Table`; same as `providers.search`. |
| `download(mission, products, dest=None, **options)` | Download the science file of each dataset of a search table or of dataset IDs; returns the local paths. Same as `providers.download`. |
| `missions()` | Every known mission, available ones first (`Mission` records). |
| `open_image(path, *, apply_dq=False, bad_bits=DO_NOT_USE)` | Open an L2 or L3 image (Roman ASDF, JWST/Hubble FITS) as a `RomanImage` (data, error, DQ, WCS, metadata). |
| `preview(image, *, stretch, percentiles, cmap, ax, ...)` | A matplotlib `Figure` of the image with a colorbar, and RA/Dec axes when it has a WCS. |
| `save_png(image, path, *, size, stretch, percentiles, cmap, ...)` | Write a reduced PNG without axes; returns its path. |
| `to_fits(path, out=None, *, overwrite=False, ...)` | Write an L2 or L3 Roman ASDF file as FITS (SCI/ERR/DQ with a SIP WCS); returns the output path. |
| `Settings` | Cache directory, timeout, retries and search-cache lifetime. |
| `__version__` | The installed version. |

## Public modules

| Module | Public names |
|---|---|
| `roman_explorer.providers` | `search`, `download`, `missions`, `get_mission`, `get_provider`, `Mission`, `Provider`, `MISSIONS`, `LEVEL_MEANING` |
| `roman_explorer.archive` | Roman WFI only: `search`, `download`, `LEVELS`, `Since`, `OBS_DATE_COLUMN`, `SIZE_COLUMN` |
| `roman_explorer.io` | `open_image`, `read_meta`, `summary`, `RomanImage`, `ImageSummary`, `Level`, `DO_NOT_USE` |
| `roman_explorer.viz` | `preview`, `save_png`, `STRETCHES`, `BAD_COLOR` |
| `roman_explorer.convert` | `to_fits`, `sip_error_arcsec`, `SIP_ERROR_WARN_ARCSEC` |
| `roman_explorer.ids` | `parse_id`, `DatasetId`, `WFI_FILTERS` |
| `roman_explorer.config` | `Settings`, `default_cache_dir`, `CACHE_ENV`, `TOKEN_ENV` |
| `roman_explorer.errors` | `RomanExplorerError` and its subclasses (`InvalidDatasetId`, `MastUnavailable`, `MastQueryError`, `UnexpectedMastResponse`, `AuthRequired`, `UnsupportedLevel`, `UnreadableFile`, `OutputExists`, `MissionNotAvailable`); `RomanExplorerWarning` and its subclasses (`NoWcsWarning`, `NoValidPixelsWarning`, `AstrometryWarning`, `TruncatedSearchWarning`, `CatalogFallbackWarning`) |

Each function's docstring (`help(rx.search)`) gives its full arguments, return value and
errors.

## Search results

A search returns an astropy `Table` with the archive's own columns (they differ per
mission), plus:

- `obs_date`: when the observation started, ISO UTC to the second (`2026-11-09T11:58:00`),
  when the archive gives it;
- `size_bytes`: with `with_size=True`, the size of each row's science file at the
  searched level (one extra MAST request per dataset; masked when unknown);
- `meta["roman_explorer"]`: the query, the mission and when it was made.

`since` keeps the observations that started on or after a date or time, in UTC: a `date`,
a `datetime` (naive means UTC) or an ISO string such as `"2026-11-01"` or
`"2026-11-01T12:00:00Z"`.

## Versioning

`roman-explorer` follows [Semantic Versioning](https://semver.org/) for the public API
above.

- **1.0 and later:** a public name is removed or changed incompatibly only in a new major
  version. Minor versions add features; patch versions fix bugs.
- **0.x (now):** the API may still change in a minor version (0.1 → 0.2), never in a patch
  version (0.1.0 → 0.1.1). Every such change is listed under **Breaking** in the
  changelog, with what to use instead.
- When possible a name is deprecated first: it keeps working for at least one minor
  version and emits a `DeprecationWarning` naming its replacement.
- The command line (`roman ...`) follows the same rules for its commands and options.
- Not covered: internal names (`_`), log and warning wording, the exact columns MAST
  returns, and the on-disk cache layout (a new version may ignore an old cache).
