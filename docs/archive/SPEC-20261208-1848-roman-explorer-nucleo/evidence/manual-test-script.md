# Manual test — real program 1006 ID → DS9

Closes the manual criterion in `main.md`: "From a real program 1006 ID,
`download → info → preview → to-fits` run in sequence and the FITS opens in DS9 with
correct coordinates (covers FR-2, FR-11)". The criterion moved from program 1004 to 1006 on
2026-12-09 17:08 (user decision): 1004 had no public data. Run by @aliothbl; fill in the
blanks and save the screenshots in `evidence/` (this folder).

## Setup

Run every command from the repository root. `uv run` uses the project's environment, so
nothing needs to be on `PATH`. Small outputs go to the SPEC's `evidence/` (kept); the large
FITS file goes to its `tmp/` (disposable, never committed).

```bash
cd <repository root>
uv sync
SPEC=docs/active/SPEC-20261208-1848-roman-explorer-nucleo
EV=$SPEC/evidence
TMP=$SPEC/tmp
mkdir -p "$TMP"
export MAST_API_TOKEN=...        # only if the data is exclusive-access; never paste it here
uv run roman --version
```

- Date/time of the run: 2026-12-09 20:05–20:15 (@aliothbl)
- roman-explorer commit: `6bc31af`
- Shortcut used: the file had been downloaded in QA round 1 into `$TMP/qa/files/`, so the
  search step was skipped and `download` was run with `--dest $TMP/qa/files` (it skipped the
  complete file, as step 2 expects).

## 1. Search

```bash
uv run roman search --program 1006 --level L2 --limit 5 -o "$EV/found-1006.ecsv"
```

- Rows found: 3 (same search in QA round 1, `evidence/qa/qa-run.md`)
- Dataset ID chosen: `r0100601001001001001_0001_wfi01_f213`

If the search finds nothing, stop here and record it in the journal for the user's
decision (on 2026-12-09 program 1006 had public L2 exposures in F213 and F062).

## 2. Download

```bash
uv run roman download <ID>
```

Downloads one file, `<ID>_cal.asdf` (about 200 MB), into the cache.

- File path printed: `$TMP/qa/files/r0100601001001001001_0001_wfi01_f213_cal.asdf`
- Run the same command again: it must print `info: ... already downloaded ..., skipped`
  and finish immediately. OK? yes — `info: r0100601001001001001_0001_wfi01_f213_cal.asdf already downloaded (207.3 MB), skipped`

## 3. Info

```bash
uv run roman info <file>
```

- Level / filter / detector: L2 / F213 / WFI01
- Exposure time (s): 66.4119
- Center (RA, Dec): 05h21m31.05s −69d22m39.81s (80.379387 −69.377726 deg, from wcs); shape 4088 × 4088; unit DN / s

## 4. Preview

```bash
uv run roman preview <file> -o "$EV/field.png"
uv run roman preview <file> -o "$EV/field-axes.png" --axes
```

- Both PNGs open and show the field (stars, not noise or a blank image)? yes (`field.png`, `field-axes.png` in this folder; `field.png` re-rendered at `--size 1024` to keep the repository small, the run used the default 2048)
- `field-axes.png` has RA/Dec axes and a colorbar in the file's unit? yes (DN / s)

## 5. Convert to FITS

```bash
uv run roman -v to-fits <file> -o "$TMP/field.fits"
```

- `WCSERRMX` (arcsec), from the INFO line or
  `uv run fitsheader -e SCI "$TMP/field.fits" | grep WCSERRMX`: 0.005685 (`info: ... SIP astrometry max error 0.005685 arcsec`)
  (the remote test measured 0.0057″ on `r0100601001001001001_0001_wfi01_f213_cal.asdf`;
  if the value differs a lot, note it here)
- Any `warning:` printed? no

Never commit the FITS or the ASDF (data is never committed); keep only the screenshots and
this file.

## 6. DS9 check

```bash
ds9 "$TMP/field.fits[SCI]" -zscale -cmap grey &
```

1. In DS9, set the coordinate display to fk5/ICRS degrees.
2. Pick 2–3 bright, isolated stars spread over the field (one near a corner).
3. For each, read RA/Dec in DS9, then look up the same star in Aladin or the Gaia
   archive (Gaia DR3, cone search of 5″ around the position).

| Star | DS9 RA, Dec (deg) | Gaia RA, Dec (deg) | Difference (″) |
|---|---|---|---|
| 1 (center) — DS9 image (2188.1, 2366.7) | matches Gaia (read by @aliothbl) | 80.404927, −69.372007 | image centroid: 0.010 |
| 2 (toward corner 0,0) — DS9 image (940.1, 826.6) | matches Gaia (read by @aliothbl) | 80.289588, −69.416282 | image centroid: 0.013 |
| 3 (toward corner max,max) — DS9 image (3022.9, 3310.5) | matches Gaia (read by @aliothbl) | 80.474956, −69.342637 | image centroid: 0.017 |

Gaia DR3 positions propagated to the observation date (2026-11-09T11:58) with proper motion,
G 15.8–16.3, isolated (no source with G < G+3 within 6″); list made by `evidence/gaia_stars.py` (`uv run python $EV/gaia_stars.py $TMP/field.fits`)
(source_ids 4658083008322320896, 4658176363716529280, 4658084584494621568). The
"Difference" column is the distance between each star's light centroid in the FITS (via
its WCS) and Gaia, computed by the same script; the DS9 readings were checked by
@aliothbl against the Gaia column, who reported (2026-12-09 20:15): "abriu, os valores batem
com o Gaia". The DS9 values themselves were not transcribed.

- Expected: differences of the order of Roman's pointing accuracy plus `WCSERRMX`
  (well under 1″). Larger offsets, or a mirrored/rotated field, mean the WCS is wrong.
- Screenshot of DS9 with the coordinate readout: `$EV/ds9.png` — not saved

## Result

- [x] Passed — criterion can be ticked by @aliothbl with this file as evidence (2026-12-09 20:15)
- Notes: DS9 (saods9 from apt) was installed for this run. The FITS opened in DS9 with
  RA/Dec matching Gaia DR3 at the three stars (user report); independent centroid check:
  0.010–0.017″, consistent with `WCSERRMX` = 0.0057″.
