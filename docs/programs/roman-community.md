# Program: roman-community

**Owner:** @aliothbl

- SPEC-20261209-0845-release-pypi | depends on: —
- SPEC-20261209-0845-roman-get-cli | depends on: SPEC-20261209-0845-release-pypi
- SPEC-20261209-0926-color-composites | depends on: —
- SPEC-20261209-0845-notebook-tutorials | depends on: SPEC-20261209-0845-release-pypi, SPEC-20261209-0926-color-composites
- SPEC-20261209-0845-auto-gallery | depends on: SPEC-20261209-0845-roman-get-cli
- SPEC-20261209-0845-static-viewer | depends on: SPEC-20261209-0845-auto-gallery
- SPEC-20261209-0845-adoption-signals | depends on: SPEC-20261209-0845-auto-gallery
- SPEC-20261210-1725-site-landing | depends on: —
- SPEC-20261209-0845-aws-on-demand | depends on: SPEC-20261209-0845-adoption-signals, SPEC-20261209-0845-static-viewer
