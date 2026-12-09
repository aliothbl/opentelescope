# SPEC-20261209-0926: color module — three-filter RGB composites

**Status:** draft
**Size:** M
**Owner:** @aliothbl
**Created:** 2026-12-09 09:26
**Activated:** —
**Completed:** —
**Paused at:** —
**Final commit:** —
**Keywords:** color, rgb, make_rgb, make_lupton_rgb, reproject, asinh, l3, mosaic, composite
**Features:** viz
**Branch:** —
**Program:** roman-community
**Workspace:** —
**Origin:** user on 2026-12-09 09:11 ("cria a SPEC do módulo color também"); content from the project intake "Spec projeto Python para imagens do Roman" (2026-12-08, @Alioth), section "color.py: composições coloridas"; needed by notebook 5 of SPEC-20261209-0845-notebook-tutorials
**Summary:** Optional `color` module and command that combine three Roman filters, reprojected onto one grid, into an RGB image without visible misalignment between colors.

## Goal

Make color images of a field from three WFI filters, for sharing and outreach, reusing the core's `open_image` and WCS. It is an optional extra (`pip install roman-explorer[color]`) that the core SPEC left out, and the base of the "Combining filters into a color image" tutorial.

## Scope

**IN:**
- Depends on the core SPEC SPEC-20261208-1848-roman-explorer-nucleo being `done` (it lives on its own branch, so it is not a node of the program manifest).
- `color.rgb(red, green, blue, stretch="asinh", Q=8) -> ndarray`: combines three filters (e.g. F184, F146 and F106, reddest to bluest) with `astropy.visualization.make_rgb` or `make_lupton_rgb`.
- Before combining, reprojects the three images onto one grid with `reproject`, using the WCS of the reference image.
- Prefers L3 mosaics, because L2 images cover one detector and their edges do not line up between filters; L2 inputs are accepted with a warning.
- Quality: pixels flagged `DO_NOT_USE` (default `bad_bits`, as in the core) or not finite do not contaminate the composite.
- Command: `color r.asdf g.asdf b.asdf -o rgb.png` in the package CLI (`roman color`, or `roman-get color` once SPEC-20261209-0845-roman-get-cli renames the CLI).
- `reproject` declared in the existing, empty `color` extra.

**OUT:**
- Source catalogs (`catalog` module): its own SPEC. User decision (PRD, 2026-12-08 19:14): catalogs come before color.
- More than three filters, narrow-band mapping, or color calibration beyond the stretch.

## Invariants

- NEVER combine images that do not overlap: fail with a readable error instead of a black composite.
- NEVER make the core depend on `reproject`: it lives only in the `color` extra.

## Implementation

`color.py`: open the three files with `io.open_image(apply_dq=True)`, choose the reference grid (the first input, or a `reference=` argument), `reproject.reproject_interp` the other two onto it (gwcs supports APE 14), mask bad pixels, normalize with the same interval logic as `viz`, combine with `make_rgb` (asinh by default) or `make_lupton_rgb(Q=...)`, return an `(ny, nx, 3)` uint8 array; `save_rgb` writes the PNG. The CLI command is a thin layer over it.

### Data model

| Entity | Fields / change |
|---|---|
| RGB composite | ndarray `(ny, nx, 3)` uint8 on the reference grid |

<!-- Alternatives: combining without reprojection (pixel-aligned only) — rejected: Roman filters are separate exposures/mosaics with different grids. -->

## Risks

- `reproject` of full 4k×4k or larger mosaics is slow and memory-hungry — mitigation: reproject onto the reference grid only, optional downsampling, and document timings.
- gwcs + `reproject` compatibility (APE 14 interface) — mitigation: test with the core's synthetic WCS and the distorted-WCS fixture.
- Little public multi-filter data early in the mission — mitigation: synthetic three-filter fixtures with known offsets; real field only for the manual criterion.

## Success signals

- A three-filter composite of one region shows no visible misalignment between the colors.

## Acceptance criteria

- [ ] `color.rgb` reprojects three synthetic images with offset WCSs onto the reference grid and returns an `(ny, nx, 3)` uint8 array in which a point source lands on the same pixel in the three channels | verify: `uv run pytest tests/test_color.py`
- [ ] `stretch` (asinh default) and `Q` are honored, and `DO_NOT_USE` / non-finite pixels do not contaminate the composite | verify: `uv run pytest tests/test_color.py -k "stretch or bad"`
- [ ] Non-overlapping inputs fail with a readable package error; L2 inputs warn that L3 is preferred | verify: `uv run pytest tests/test_color.py -k "overlap or l2"`
- [ ] The `color r.asdf g.asdf b.asdf -o rgb.png` command writes the PNG, with help and exit code ≠ 0 on error | verify: `uv run pytest tests/test_cli.py -k color`
- [ ] `reproject` is only in the `color` extra and the core imports without it | verify: `uv run pytest tests/test_color.py -k extra`
- [ ] A real three-filter composite of one region shows no visible misalignment between the colors | evidence: manual @aliothbl
