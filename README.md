# OpenTelescope

> **Work in progress.** This project is under active development: the Roman core works
> today, the other telescopes are being added in phases (see [Roadmap](#roadmap)), and
> names, commands and options may still change before the first release on PyPI.

Space-telescope images without having to learn Python. OpenTelescope gives you a few
simple commands (and a small Python API) to **search** public archives, **download** the
right file, **open** it, make a **preview** PNG and **convert** it to FITS, all running
locally on your computer. It started with the Nancy Grace Roman Space Telescope and is
growing to the other telescopes people use the most: the same commands, you only pick
the mission.

> **Naming.** The package, the import and the command are all `opentelescope`; the
> site is **[opentelescope.click](https://opentelescope.click)**. The release candidate 0.1.0rc2 was published
> under the project's first name, `roman-explorer`, which gets no further versions.

## What works today

Roman WFI images from MAST:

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
unavailable. Reduction from L1 data and a web interface are out of scope.

## Roadmap

The project grows in phases. Each phase is a set of specs in [`docs/`](docs/PROGRAMS.md);
the status below is updated as they land.

| Phase | What it brings | Status |
|---|---|---|
| **1 — Roman core** | Search, download, open, preview and FITS conversion for Roman WFI, from Python and the `opentelescope` command line | ✅ done |
| **1.5 — More telescopes** | A *provider* per data archive behind the same commands (`--mission`): | 🚧 in progress |
| | • MAST provider: **JWST** and **Hubble** images | 🚧 in progress |
| | • **TESS** light curves and image cutouts (MAST) | 📋 planned |
| | • ESA provider: **Gaia** star catalogs and **Euclid** images | 📋 planned |
| | • **SDSS** images and spectra (great for teaching) | 📋 planned |
| | • **Rubin/LSST**, once its data is publicly reachable | 📋 later |
| **2 — Community** | PyPI release, a beginner-friendly CLI, notebook tutorials (EN/PT/ES), an automatic gallery and a static viewer, all free on GitHub | 📋 planned |
| **2+ — In the browser** | Search and preview JWST and Hubble images at opentelescope.click, nothing to install (paid by the maintainer; contributions welcome) | 📋 planned, after the landing page |

### How the providers work

Every telescope is described once (its archive, column names, product files and file
format) and served by the provider of its archive:

```
opentelescope search / download / info / preview / to-fits   <- same commands for everyone
                    |
          --mission roman | jwst | hst | tess | gaia | euclid | sdss | rubin
                    |
   MAST provider (Roman, JWST, Hubble, TESS)   ESA provider (Gaia, Euclid)   SDSS   Rubin
```

So adding a telescope means describing it and, if its archive is new, writing one
provider; the commands you learned stay the same. `opentelescope missions` lists the missions and
whether each one is available yet.

## Install

Python 3.11 or later. From the repository, with [uv](https://docs.astral.sh/uv/):

```bash
uv add "opentelescope @ git+https://github.com/aliothbl/opentelescope"
# or, as a standalone command-line tool:
uv tool install "git+https://github.com/aliothbl/opentelescope"
```

or with pip:

```bash
pip install "git+https://github.com/aliothbl/opentelescope"
```

## Python example

```python
from opentelescope import archive, convert, io, viz

found = archive.search(program=1006, filter="F213", level="L2", limit=10)
paths = archive.download(found[:1])  # one _cal.asdf (~200 MB) into the cache (see below)

image = io.open_image(paths[0], apply_dq=True)
print(io.summary(paths[0]))  # level, filter, detector, center, size
viz.save_png(image, "preview.png", size=1024)
convert.to_fits(paths[0], "image.fits")  # SCI/ERR/DQ with a SIP WCS
```

The public API (top-level `search`, `download`, `open_image`, `preview`, `save_png`,
`to_fits`, and the modules above) and its versioning policy are in [API.md](API.md);
changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Command line

Every command has its own `--help`. Errors are printed as `error: ...` (exit code 1);
warnings as `warning: ...`. Add `-v` for progress messages and `--debug` for full
tracebacks.

| Command | What it does |
|---|---|
| `opentelescope search --program 1006 --filter F213 -o found.ecsv` | Search MAST (`--target`, `--ra/--dec/--radius`, `--program`, `--filter`, `--level`, `--limit`, `--since DATE` for observations on or after a date in UTC, `--with-size` for the file size, `--refresh`); `-o` saves the full table (`--overwrite` to replace an existing file) |
| `opentelescope download DATASET_ID ...` or `opentelescope download --from found.ecsv` | Download one science file per dataset (`--dest DIR`; `--level` to choose L1/L2/L3, otherwise the search's level, or L2 for exposure IDs and L3 for skycell IDs); prints their paths |
| `opentelescope info FILE` | Level, filter, detector, exposure time, center and size |
| `opentelescope preview FILE -o out.png` | PNG preview (`--stretch`, `--pmin/--pmax`, `--cmap`, `--size`, `--axes` for RA/Dec axes) |
| `opentelescope to-fits FILE -o out.fits` | Convert to FITS (`--overwrite`; `-o DIR/` writes into a directory) |

A typical session:

```bash
opentelescope search --program 1006 --level L2 --limit 1 -o found.ecsv
opentelescope download --from found.ecsv
opentelescope info ~/.cache/opentelescope/files/<dataset_id>/<file>.asdf
opentelescope preview <file>.asdf -o preview.png --axes
opentelescope to-fits <file>.asdf -o image.fits
```

## Other telescopes (preview: JWST and Hubble)

Phase 1.5 is under way: JWST and Hubble images from MAST already work with the same
commands. Add `--mission jwst` or `--mission hst` (`opentelescope missions` lists every mission
and whether it is available yet):

```bash
opentelescope missions
opentelescope search --mission jwst --program 1345 --instrument nircam --level L3 -o found.ecsv
opentelescope download --from found.ecsv              # the mission is read from the table
opentelescope info <file>_i2d.fits
opentelescope preview <file>_i2d.fits -o preview.png --axes
```

```python
from opentelescope import io, providers, viz

found = providers.search("hst", program=12451, filter="F606W", level="L3", limit=5)
paths = providers.download("hst", found[:1])  # _drc/_drz.fits
viz.save_png(io.open_image(paths[0]), "hubble.png")
```

Levels mean the same for every mission: L1 raw exposure (JWST `_uncal`, Hubble `_raw`),
L2 calibrated exposure (JWST `_cal`, Hubble `_flc`/`_flt`) and L3 combined image (JWST
`_i2d`, Hubble `_drc`/`_drz`). JWST and Hubble files are already FITS, so `to-fits` is
only for Roman. The JWST/Hubble column names were taken from the MAST documentation and
are checked by `uv run pytest -m remote`.

## Cache and credentials

- Search results and files are cached in `~/.cache/opentelescope` (or
  `$XDG_CACHE_HOME/opentelescope`); set `OPENTELESCOPE_CACHE` to use another folder.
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

## Contributing

Ideas, bug reports and pull requests are welcome, especially from people who use these
telescopes' data: open an issue describing what you would like to do with which mission.

## Development

```bash
uv sync
uv run pytest                    # offline suite: no network access
uv run pytest -m remote          # tests against the real MAST (network)
uv run mypy src
uv run ruff check . && uv run ruff format --check .
```

The default suite runs without network access; the `remote` tests check the archive's
column names, a real search and a real download. `tests/test_install.py` builds the
wheel and installs it into a clean tool directory (offline from the uv cache, skipped
when the cache lacks a package); `OPENTELESCOPE_INSTALL_TEST=pipx uv run pytest
tests/test_install.py` installs it with pipx and network, as the `install` CI job does on
Linux, macOS and Windows.

### Releasing

Releases go to PyPI from GitHub Actions (`.github/workflows/release.yml`) with Trusted
Publishing; no token is stored. The one-time setup (trusted publishers on PyPI and
TestPyPI, GitHub environments `testpypi` and `pypi`) is described at the top of that file.

1. Set `__version__` in `src/opentelescope/__init__.py` (e.g. `0.1.0`), and in
   `CHANGELOG.md` turn `## [0.1.0] — unreleased` into `## [0.1.0] — YYYY-MM-DD`.
2. Merge to `main`, then tag that commit and push the tag:
   `git tag v0.1.0 && git push origin v0.1.0`.
3. The workflow checks that the tag, `__version__` and the changelog agree, runs the
   tests, builds, publishes to TestPyPI, installs from TestPyPI with pipx on Linux, macOS
   and Windows, and only then publishes to PyPI.
4. Set `__version__` to the next development version (e.g. `0.2.0.dev0`) and open a new
   `## [0.2.0] — unreleased` section.

## License

BSD 3-Clause (see `LICENSE`).
