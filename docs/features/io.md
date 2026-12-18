# Feature: io

**Keywords:** asdf, roman_datamodels, ImageModel, MosaicModel, ScienceRawModel, L1, L2, L3, dq, unit, metadata, fits, sip, wcs, gwcs, WCSERRMX
**Main files:**
  - src/opentelescope/io.py
  - src/opentelescope/convert.py
  - src/opentelescope/_meta.py
  - tests/test_io.py, tests/test_convert.py, tests/conftest.py (synthetic files)
**Summary:** Opens Roman WFI ASDF files (L2/L3 images, L1/other metadata) into a `TelescopeImage` with data, err, dq, WCS, plain metadata and unit, and converts L2/L3 to FITS (SCI/ERR/DQ) with a SIP WCS whose maximum error is measured and written as `WCSERRMX`.

## Specs for this feature
### Completed
- SPEC-20261208-1848-roman-explorer-nucleo | 2026-12-09 | `12c2cef` | roman-explorer core
- SPEC-20261210-1711-mission-providers-mast | 2026-12-10 | `821c2fb` | open JWST and Hubble FITS images (info/preview work for them)
- SPEC-20261218-1652-rename-opentelescope | 2026-12-18 | `67fe34c` | `RomanImage` → `TelescopeImage`; FITS `ORIGIN = opentelescope`, `RE_VER` → `OT_VER`
### Planned (future/)
- (none in `future/` on this branch)

## Current state
Stack: roman_datamodels 1.2 (rad 1.2), asdf 6, gwcs 1.0 — the versions that write the public files; rdm 0.22 cannot open them.

`io.open_image(path, apply_dq=False, bad_bits=DO_NOT_USE)` → `TelescopeImage(data float32, err float32, dq uint32, wcs gwcs|None, meta dict, level "L2"|"L3", unit, path)`; arrays are copied and the file is closed. Levels by model type: `ImageModel` L2, `MosaicModel` L3, `ScienceRawModel` L1 (image request → `UnsupportedLevel`, "use romancal"); other Roman products → `UnsupportedLevel`; non-ASDF/non-Roman → `UnreadableFile`. Units: L3 MJy/sr; L2 MJy/sr only if `meta.cal_step.flux == "COMPLETE"`, else DN/s (public L2 `_cal` files are DN/s: flux INCOMPLETE, `meta.photometry.conversion_megajanskys` present); L1 DN. L3 has no `dq`: it is derived as `DO_NOT_USE` where `weight <= 0` or data not finite. `apply_dq=True` returns masked data/err. `meta` is a nested JSON-serializable dict (`Time` → ISO `isot` string, tables → row dicts, non-finite → None, WCS left out). `io.read_meta(path)` works for any Roman product; `io.summary(path)` → `ImageSummary` (level, filter, detector, exposure time, center from the WCS at the central pixel or `wcsinfo.ra_ref/dec_ref`, shape, unit). Metadata paths: L2 `instrument.{optical_element,detector}`, `exposure.{exposure_time,start_time}`, `observation.program`; L3 (rdm 1.2) `instrument.optical_element`, `observation.program`, `coadd_info.{exposure_time,time_first}`. Schema placeholders (-999999, "?", "") read as missing (`_meta.py`).

`convert.to_fits(path, out, overwrite=False)` writes PRIMARY (TELESCOP, INSTRUME, LEVEL, FILTER, DETECTOR, EXPTIME, PROGRAM, DATE-OBS, ORIGIN, OT_VER, FILENAME; missing values omitted), SCI and ERR (float32, `BUNIT`, WCS) and DQ (uint32, `DQSOURCE` pipeline|derived). WCS: `gwcs.to_fits_sip(bounding_box over the image, max_pix_error=0.1, degree=None)`; `sip_error_arcsec` compares gwcs and the FITS WCS on a 64×64 grid including the edges (ignoring points outside the gwcs bounding box) and writes the maximum as `WCSERRMX` (arcsec, 6 significant digits); above 0.1″ → `AstrometryWarning`; no WCS → `NoWcsWarning`, FITS without astrometry. `out` may be a directory. Real data: WCSERRMX 0.0057″ / 0.0089″ (L2 WFI01/WFI02, TAN-SIP order 4), 0.0046″ (L3, plain TAN); SCI and DQ identical to the ASDF; DS9 coordinates match Gaia DR3 (manual test 2026-12-09).

FITS (SPEC-20261210-1711): `open_image`, `read_meta` and `summary` dispatch by extension — `.fits` goes to `_fits.py` (`is_fits`, `open_fits_image`, `fits_meta`, `fits_summary`), which fills the same `TelescopeImage`/`ImageSummary` from the SCI/ERR/DQ extensions with the WCS from the header (JWST and HST); a missing DQ is derived from WHT like Roman L3; `meta["mission"]` is set. So `viz.save_png`, `info` and `preview` work unchanged. `convert.to_fits` refuses a FITS input with `UnsupportedLevel` ("already a FITS file"). Real data: HST WFC3/IR `iejk54afq_flt.fits` → L2, F160W, IR, 299.231 s, ELECTRONS/S, center from WCS (2026-12-10).

## Active architectural decisions
- DEC-20261209-0745-open-via-asdf-first [active] (SPEC-20261208-1848-roman-explorer-nucleo) — `_open` opens with `asdf.open` and passes the file to `rdm.open`, because `rdm.open(path)` leaks the handle when it rejects a non-Roman ASDF.
- DEC-20261209-0745-nested-plain-meta [active] (SPEC-20261208-1848-roman-explorer-nucleo) — `meta` is a nested plain dict, not `to_flat_dict`, so it can be JSON-dumped and indexed as `meta["instrument"]["detector"]`.
- DEC-20261209-0950-sip-with-measured-error [active] (SPEC-20261208-1848-roman-explorer-nucleo) — FITS astrometry is a SIP fit with its max error measured and stored (`WCSERRMX`). Trade-off: approximate WCS, but readable by DS9/Aladin/astropy and the error is explicit.
- DEC-20261210-1723-fits-dispatch-by-extension [active] (SPEC-20261210-1711-mission-providers-mast) — `io` dispatches by extension (`.asdf` → roman_datamodels path, `.fits` → `_fits.py`) into the same `TelescopeImage`/`ImageSummary`, so `viz` and the CLI need no per-mission code. One class for every mission, named `TelescopeImage` since SPEC-20261218-1652-rename-opentelescope.
- DEC-20261209-1725-roman-stack-1-2 [active] (SPEC-20261208-1848-roman-explorer-nucleo) — pin `roman_datamodels>=1.2,<1.3`, `gwcs>=1.0,<1.1`, `asdf>=4.1,<7`, `asdf-astropy>=0.8,<0.13` (user decision 2026-12-09 17:08).

## Alternatives considered and rejected
- SPEC-20261208-1848-roman-explorer-nucleo | gwcs as an ASDF-in-FITS extension — rejected at 2026-12-08 19:54. DS9 does not read it.
- SPEC-20261208-1848-roman-explorer-nucleo | raise `NoWcs` when converting a file without WCS — rejected at 2026-12-09 09:50 (class removed 2026-12-09 20:02). Writing the FITS with a `NoWcsWarning` keeps the data usable.

## Gotchas
- SPEC-20261208-1848-roman-explorer-nucleo | rdm 1.2 removed `maker_utils` (2026-12-09 17:25) — test fixtures use `Model.create_fake_data(shape=...)`; the optional L2 `cal_step` must list every step of its schema (`get_latest_schema(".../l2_cal_step")["required"]`, the fake node misses some); keep schema dtypes (L2 `err` is float16).
- SPEC-20261208-1848-roman-explorer-nucleo | L3 metadata moved in rdm 1.2 (2026-12-09 17:25) — `meta.basic` and `resample.product_exposure_time` are gone; use `instrument`, `observation`, `coadd_info`.
- SPEC-20261208-1848-roman-explorer-nucleo | public L2 `_cal` files are not flux-calibrated (2026-12-09 19:22) — DN/s is correct for them; do not "fix" the unit to MJy/sr.
- SPEC-20261210-1711-mission-providers-mast | HST DQ bits differ per instrument (2026-12-10 17:23) — the `hst` mission has `dq_bad_bits=0`: previews mask only non-finite and zero-weight pixels; do not apply the JWST/Roman `DO_NOT_USE` bit to HST files.
- SPEC-20261208-1848-roman-explorer-nucleo | the gwcs returns NaN outside its `bounding_box` (2026-12-09 09:50) — the SIP error grid skips those points; with none defined `WCSERRMX` is not written.
