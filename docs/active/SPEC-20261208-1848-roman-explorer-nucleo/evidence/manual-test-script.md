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

- Date/time of the run: ____
- roman-explorer commit: ____ (`git log --oneline -1`)

## 1. Search

```bash
uv run roman search --program 1006 --level L2 --limit 5 -o "$EV/found-1006.ecsv"
```

- Rows found: ____
- Dataset ID chosen: `r________________________` (copy from the `fileSetName` column)

If the search finds nothing, stop here and record it in the journal for the user's
decision (on 2026-12-09 program 1006 had public L2 exposures in F213 and F062).

## 2. Download

```bash
uv run roman download <ID>
```

Downloads one file, `<ID>_cal.asdf` (about 200 MB), into the cache.

- File path printed: ____
- Run the same command again: it must print `info: ... already downloaded ..., skipped`
  and finish immediately. OK? ____

## 3. Info

```bash
uv run roman info <file>
```

- Level / filter / detector: ____ / ____ / ____
- Exposure time (s): ____
- Center (RA, Dec): ____

## 4. Preview

```bash
uv run roman preview <file> -o "$EV/field.png"
uv run roman preview <file> -o "$EV/field-axes.png" --axes
```

- Both PNGs open and show the field (stars, not noise or a blank image)? ____
- `field-axes.png` has RA/Dec axes and a colorbar in the file's unit? ____

## 5. Convert to FITS

```bash
uv run roman -v to-fits <file> -o "$TMP/field.fits"
```

- `WCSERRMX` (arcsec), from the INFO line or
  `uv run fitsheader -e SCI "$TMP/field.fits" | grep WCSERRMX`: ____
  (the remote test measured 0.0057″ on `r0100601001001001001_0001_wfi01_f213_cal.asdf`;
  if the value differs a lot, note it here)
- Any `warning:` printed? ____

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
| 1 (center) | | | |
| 2 (corner) | | | |
| 3 | | | |

- Expected: differences of the order of Roman's pointing accuracy plus `WCSERRMX`
  (well under 1″). Larger offsets, or a mirrored/rotated field, mean the WCS is wrong.
- Screenshot of DS9 with the coordinate readout: `$EV/ds9.png`

## Result

- [ ] Passed — criterion can be ticked by @aliothbl with this file as evidence
- Notes: ____
