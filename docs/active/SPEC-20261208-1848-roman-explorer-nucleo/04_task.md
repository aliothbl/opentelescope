# Task 4.0: `convert.py` — ASDF to FITS with SIP and WCSERRMX

<critical>Read prd.md and techspec.md in this folder; without that reading the task is invalid</critical>

## Overview

Convert L2/L3 to a FITS file that DS9 opens with correct coordinates, with SCI/ERR/DQ extensions, the unit in `BUNIT`, the main metadata and the maximum error of the approximate astrometry (`WCSERRMX`, in arcsec). This is the path of the "real ID to FITS" gate.

<skills>
### Standard Skills Compliance

- `sdd-run-task` / `sdd-task-reviewer`.
- `gwcs.WCS.to_fits_sip` (gwcs 0.24) confirmed in the techspec.
</skills>

<requirements>
- FR-11: SCI, ERR and DQ in separate extensions; WCS readable by DS9; filter, detector, exposure time, program and observation date in the header.
- FR-12: unit preserved; maximum SIP error relative to the gwcs computed and written to the header.
</requirements>

## Subtasks

- [x] 4.1 `sip_error_arcsec`: n×n grid including the edges, angular separation between the gwcs and `astropy.wcs.WCS(header)`, maximum in arcsec. (2026-12-09 11:12, commit `0dde5de`)
- [x] 4.2 `to_fits`: builds the HDUList per the techspec; default output name `<stem>.fits` next to the input file; `overwrite=False` raises a readable error if the file exists. (2026-12-09 11:12, commit `0dde5de`)
- [x] 4.3 No-WCS case: writes without astrometry and emits a warning; SIP error above 0.1″: warning. (2026-12-09 11:12, commit `0dde5de`)
- [x] 4.4 Fixture with polynomial distortion (add to `conftest.py`) to really exercise the SIP. (2026-12-09 11:12, commit `0dde5de`)
- [x] 4.5 Tests `tests/test_convert.py`: HDUs and names; `BUNIT` in both units; metadata headers; `WCSERRMX` present and numeric; 5 points (center and corners) of the `astropy.wcs` agree with the gwcs within `WCSERRMX`; DQ preserves dtype and values; no-WCS case; `overwrite`. (2026-12-09 11:12, commit `0dde5de`)

## Implementation Details

See techspec.md: "Integration Points" → FITS, and "Key Decisions" (SIP `max_pix_error=0.1`; ASDF-in-FITS rejected).

## Success Criteria

- `uv run pytest tests/test_convert.py` passes (`convert` criterion in main.md).
- The FITS generated from the fixture opens with `astropy.io.fits` and `astropy.wcs.WCS` without invalid-header warnings.

## Task Tests

- [x] Unit tests (`test_convert.py`) (2026-12-09 11:12, commit `0dde5de`)
- [x] Integration tests: `io.open_image` → `to_fits` → reopen and compare arrays byte for byte (2026-12-09 11:12, commit `0dde5de`)
- [ ] E2E: opening in DS9 is left to task 9.0 (manual)

<critical>ALWAYS CREATE AND RUN THE TASK TESTS BEFORE CONSIDERING IT DONE</critical>

## Relevant Files

- `src/roman_explorer/convert.py`, `src/roman_explorer/io.py`
- `tests/conftest.py`, `tests/test_convert.py`
