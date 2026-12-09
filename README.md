# roman-explorer

Search MAST for Nancy Grace Roman Space Telescope WFI images, download them, open them,
make quick-look previews and convert them from ASDF to FITS, from Python or from the
`roman` command line.

- **Search** the `roman_wfi` archive by target name, coordinates, program, filter and
  product level (L1/L2/L3), with an on-disk cache of identical searches (24 h).
- **Download** the science file of each dataset of a search, or of dataset IDs, into a
  local cache: `_cal.asdf` for L2, `_coadd.asdf` for L3, `_uncal.asdf` for L1 (MAST also
  lists catalogs, previews and reference files, which are skipped). Complete files are not
  downloaded twice and interrupted ones are fetched again.
- **Open** L2/L3 images (data, error, quality flags, WCS, metadata and unit) and read the
  metadata of any level, including L1.
- **Preview** an image as a PNG, bare or with RA/Dec axes and a colorbar.
- **Convert** L2/L3 images to FITS (SCI, ERR, DQ) with a SIP approximation of the WCS
  that DS9, Aladin and astropy read.

Requests to MAST are retried with backoff when the archive is slow or temporarily
unavailable. Reduction from L1 data, spectroscopy and a web interface are out of scope.

## Install

Python 3.11 or later. From the repository, with [uv](https://docs.astral.sh/uv/):

```bash
uv add "roman-explorer @ git+https://github.com/aliothbl/roman-explorer"
# or, as a standalone command-line tool:
uv tool install "git+https://github.com/aliothbl/roman-explorer"
```

or with pip:

```bash
pip install "git+https://github.com/aliothbl/roman-explorer"
```

## Python example

```python
from roman_explorer import archive, convert, io, viz

found = archive.search(program=1006, filter="F213", level="L2", limit=10)
paths = archive.download(found[:1])  # one _cal.asdf (~200 MB) into the cache (see below)

image = io.open_image(paths[0], apply_dq=True)
print(io.summary(paths[0]))  # level, filter, detector, center, size
viz.save_png(image, "preview.png", size=1024)
convert.to_fits(paths[0], "image.fits")  # SCI/ERR/DQ with a SIP WCS
```

## Command line

Every command has its own `--help`. Errors are printed as `error: ...` (exit code 1);
warnings as `warning: ...`. Add `-v` for progress messages and `--debug` for full
tracebacks.

| Command | What it does |
|---|---|
| `roman search --program 1006 --filter F213 -o found.ecsv` | Search MAST (`--target`, `--ra/--dec/--radius`, `--program`, `--filter`, `--level`, `--limit`, `--refresh`); `-o` saves the full table (`--overwrite` to replace an existing file) |
| `roman download DATASET_ID ...` or `roman download --from found.ecsv` | Download one science file per dataset (`--dest DIR`; `--level` to choose L1/L2/L3, otherwise the search's level, or L2 for exposure IDs and L3 for skycell IDs); prints their paths |
| `roman info FILE` | Level, filter, detector, exposure time, center and size |
| `roman preview FILE -o out.png` | PNG preview (`--stretch`, `--pmin/--pmax`, `--cmap`, `--size`, `--axes` for RA/Dec axes) |
| `roman to-fits FILE -o out.fits` | Convert to FITS (`--overwrite`; `-o DIR/` writes into a directory) |

A typical session:

```bash
roman search --program 1006 --level L2 --limit 1 -o found.ecsv
roman download --from found.ecsv
roman info ~/.cache/roman-explorer/files/<dataset_id>/<file>.asdf
roman preview <file>.asdf -o preview.png --axes
roman to-fits <file>.asdf -o image.fits
```

## Cache and credentials

- Search results and files are cached in `~/.cache/roman-explorer` (or
  `$XDG_CACHE_HOME/roman-explorer`); set `ROMAN_EXPLORER_CACHE` to use another folder.
  Delete the folder to clear it.
- Exclusive-access data needs a MAST token: create one at
  <https://auth.mast.stsci.edu/token> (valid for 60 days) and export it as
  `MAST_API_TOKEN`. The token is read from the environment only; it is never written to
  disk, to logs or to the cache.
- The search cache does not depend on the token: after setting or changing
  `MAST_API_TOKEN`, repeat a search with `--refresh` (`refresh=True` in Python), or a
  result cached without the token (without the exclusive-access rows) is reused for up
  to 24 h.
- A search returns at most `--limit` rows (default 5000). When it returns exactly that
  many, a warning says MAST may have more: raise the limit or narrow the search.

## Astrometry accuracy

Roman WCSs are `gwcs` objects with distortion, which FITS cannot store directly. `to-fits`
fits a SIP approximation and measures, on a grid that includes the image edges, the
largest difference between the SIP WCS and the original `gwcs`. The value is written to
the `SCI` header as `WCSERRMX` (arcseconds), and a warning is shown when it exceeds 0.1″.

Measured on real data (2026-12-09, program 1006, detector WFI01, F213 exposure
`r0100601001001001001_0001_wfi01_f213_cal.asdf`): `WCSERRMX` = 0.0057″, about 5% of a
WFI pixel (0.11″).

## Development

```bash
uv sync
uv run pytest                    # offline suite: no network access
uv run pytest -m remote          # tests against the real MAST (network)
uv run mypy src
uv run ruff check . && uv run ruff format --check .
```

The default suite runs without network access; the `remote` tests check the archive's
column names, a real search and a real download.

## License

BSD 3-Clause (see `LICENSE`).
