# ARCHIVE-INDEX

> GENERATED — specctl index — DO NOT EDIT

SPEC-20261208-1848-roman-explorer-nucleo | done | archive, io, viz, cli | roman, mast, asdf, fits, wfi, astroquery, roman_datamodels, preview | Core of the roman-explorer Python package: search and download Roman WFI images from MAST, open ASDF, render PNG and convert to FITS, via API and CLI.
SPEC-20261209-0845-release-pypi | done | archive, cli | pypi, release, trusted-publishing, semver, public-api, search-since, phase-2 | Publish roman-explorer on PyPI, freeze the public API that phase 2 consumes, and add the date filter the gallery needs, so phase 2 can start.
SPEC-20261210-1711-mission-providers-mast | done | archive, io, cli | providers, mission, mast, jwst, hst, hubble, fits, phase-1.5 | A provider layer that lets the same search/download/open/preview/convert commands work for several telescopes, starting with JWST and Hubble through MAST, without changing Roman behavior.
SPEC-20261210-1713-output-polish | done | archive, viz, cli | plural, progress-bar, astroquery, matplotlib, set_bad, with_extremes, output | Fix three output details seen in the mission-providers manual tests: correct plurals, one line per download on a terminal, and no matplotlib `set_bad` deprecation.
SPEC-20261210-1725-site-landing | done | docs | site, landing, i18n, pt-br, es, en, astro, react, s3, cloudfront, flat-rate, oidc, phase-2 | A static landing at https://opentelescope.click in pt-BR, es and en that explains what OpenTelescope is for, who it serves and where it is going, and sends people to the repository — on S3 + CloudFront's flat-rate Free plan.
SPEC-20261218-1652-rename-opentelescope | done | archive, cli, io, viz, docs | rename, opentelescope, package, command, pypi, cache, public-api | The Python package, the import and the command become `opentelescope`, the name the project, repository and site already use, before 0.1.0 is published.
SPEC-20261218-1931-site-install-first | done | docs | site, landing, install, uv, example | The copyable example on the landing installs the tool first, so pasting it works on a machine that has only uv.
