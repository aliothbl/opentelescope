# TAXONOMY.md — canonical area vocabulary

> Target budget: ≤1,600 bytes. Every feature in `docs/features/` MUST match an area here (R.4).
> New area = explicit user confirmation (R.13). Namespaces with `/` (e.g. `api/auth`).
> Line format: `- <area> — 1-line definition (forbidden aliases: x→area)`

## Areas

- archive — search, download and cache across archive providers (MAST, ESA, SDSS...), plus the dataset ID parser (forbidden aliases: mast→archive, download→archive, ids→archive, providers→archive)
- io — open Roman ASDF (L1/L2/L3) and other missions' FITS, and convert to FITS (forbidden aliases: asdf→io, convert→io, fits→io)
- viz — stretch, normalization and PNG preview (forbidden aliases: preview→viz, png→viz)
- cli — the `opentelescope` command line (forbidden aliases: commands→cli)
- docs — community-facing docs and the project site (opentelescope.click; gallery tiles may stay on GitHub Pages): READMEs, landing, notebook tutorials, gallery, viewer, adoption signals (forbidden aliases: tutorials→docs, gallery→docs, site→docs)
