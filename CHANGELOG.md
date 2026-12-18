# Changelog

All notable changes to `opentelescope` are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow the policy in
[API.md](API.md#versioning) (Semantic Versioning; in 0.x a minor version may break the
API, always listed under **Breaking**).

## [0.1.0] — unreleased

First release on PyPI. A release candidate, 0.1.0rc3, is published first to check the
release pipeline (`pip install --pre opentelescope` installs it). The earlier candidate,
0.1.0rc2, was published as `roman-explorer`, the project's first name: since then the
package, the import and the command are `opentelescope`, the cache folder and the
`OPENTELESCOPE_CACHE` variable follow, and `RomanImage`, `RomanExplorerError` and
`RomanExplorerWarning` are `TelescopeImage`, `OpenTelescopeError` and
`OpenTelescopeWarning`. Nothing reads the old names.

### Added

- Search MAST for Nancy Grace Roman Space Telescope WFI observations (`archive.search`,
  `opentelescope search`): by target name, coordinates and radius, program, filter and level,
  with retries on transient failures and a 24 h on-disk search cache.
- Download one science file per dataset (`archive.download`, `opentelescope download`): `_cal`
  (L2), `_coadd` (L3) or `_uncal` (L1); a complete file is skipped, a partial one is
  downloaded again, and a file only appears once it is complete.
- Open Roman ASDF images with their WCS and quality flags (`io.open_image`,
  `io.summary`, `opentelescope info`).
- PNG previews with stretches and percentile limits (`viz.preview`, `viz.save_png`,
  `opentelescope preview`).
- ASDF → FITS conversion with a SIP WCS and its accuracy checked (`convert.to_fits`,
  `opentelescope to-fits`).
- JWST and Hubble through the same commands (`providers.search`, `providers.download`,
  `--mission jwst|hst`, `opentelescope missions`); Hubble searches fall back to the MAST
  Observations catalog when the Hubble mission index returns nothing
  (`CatalogFallbackWarning`). JWST/Hubble FITS images open, preview and show `info` like
  Roman ones.
- `since`: only observations that started on or after a date or time, in UTC, for every
  mission (`search(..., since=...)`, `opentelescope search --since`).
- `obs_date` in every search result: the observation start, ISO UTC.
- `with_size=True` / `opentelescope search --with-size`: `size_bytes`, the size of each row's
  science file (one extra MAST request per dataset).
- A declared public API (`opentelescope.__all__`, [API.md](API.md)) with top-level
  `search`, `download`, `missions`, `open_image`, `preview`, `save_png`, `to_fits` and
  `Settings`, and this changelog.
