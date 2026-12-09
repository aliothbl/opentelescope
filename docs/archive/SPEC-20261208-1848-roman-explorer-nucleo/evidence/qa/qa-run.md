# QA round 1 — command log (2026-12-09 17:36–19:22)

Run from the repository root with the `roman` CLI of commit `860d4b3` against the real MAST
(public program 1006 data, no token). Downloaded files and FITS went to the SPEC's
`tmp/qa/` (not committed); PNGs are next to this file. Check scripts: `tmp/qa_meta.py`,
`tmp/qa_fits.py`.

## Search (FR-1, FR-4)

```
$ roman search --program 1006 --filter F213 --level L2 --limit 3 -o $SPEC/tmp/qa/found.ecsv
wrote 3 rows to .../tmp/qa/found.ecsv
r0100601001001001001_0001_wfi01_f213 / wfi02 / wfi03   1006  F213  "1, 2, 4"
$ roman -v search ...same...                → info: search served from cache (0.0 h old)
$ roman -v search ...same... --refresh      → no cache line; MAST queried again
$ roman search --ra 80.3794 --dec -69.3777 --radius "2 arcmin" --level L2 --limit 5   → 5 exposures
$ roman search --target "LMC" --radius "30 arcmin" --level L3 --limit 5               → 5 skycells r01006_p_v…_082m68x58y30_f213
```

### BUG-01

```
$ roman search --program 1006 --filter F213 --level L2 --limit 3 -o $SPEC/tmp/qa/found.ecsv   (tmp/qa/ missing)
error: [Errno 2] No such file or directory: '/home/.../tmp/qa/found.ecsv'      (exit 1)
$ roman to-fits <file> -o $SPEC/tmp/qa/newdir/x.fits   → written (folder created); preview also creates it
```

## Download (FR-2)

```
$ roman -v download --from found.ecsv --dest $SPEC/tmp/qa/files
info: downloading r0100601001001001001_0001_wfi01_f213_cal.asdf (207.3 MB)   (+ wfi02 207.2 MB, wfi03 207.0 MB)
→ 3 paths, exit 0 (only the _cal of each dataset; ~24 products listed per dataset)
$ roman -v download r0100601001001001001_0001_wfi01_f213 --dest ...
info: r0100601001001001001_0001_wfi01_f213_cal.asdf already downloaded (207.3 MB), skipped
$ roman -v download r01006_p_v01001001001001_082m68x58y30_f213 --dest ...      (L3 skycell ID → L3)
info: downloading r01006_p_v01001001001001_082m68x58y30_f213_coadd.asdf (466.4 MB)   → exit 0
```

Re-download of an incomplete file: covered by the offline tests (size mismatch / stream cut),
not repeated live (another 200 MB).

## Credential (FR-5)

```
$ MAST_API_TOKEN=qafaketoken0123456789abcdef roman --debug search --program 1006 --level L2 --limit 1 --refresh
error: MAST refused the token in MAST_API_TOKEN (invalid or expired): create a new one at https://auth.mast.stsci.edu/token (valid for 60 days)   (exit 1)
grep "qafaketoken" in the full --debug output: 0 matches; in ~/.cache/roman-explorer and the downloads: 0 files
```

## Info (FR-10, FR-7)

```
L2  r0100601001001001001_0001_wfi01_f213_cal.asdf  F213 WFI01 66.4119 s  05h21m31.05s -69d22m39.81s (wcs)  4088 x 4088  DN / s
L3  r01006_p_v01001001001001_082m68x58y30_f213_coadd.asdf  F213 -  66.4119 s  05h23m13.55s -69d44m12.35s (wcs)  5000 x 5000  MJy / sr
```

The L2 unit DN/s is correct: the file's `meta.cal_step.flux` is `INCOMPLETE` (photom COMPLETE,
`conversion_megajanskys` 1.053), median 1.38 DN/s. DO_NOT_USE fraction 0.82%.

## FITS (FR-11, FR-12)

| | L2 wfi01 | L3 skycell |
|---|---|---|
| HDUs | PRIMARY, SCI/ERR f4 4088², DQ uint32 | PRIMARY, SCI/ERR f4 5000², DQ uint32 |
| FILTER / DETECTOR / EXPTIME / PROGRAM / DATE-OBS | F213 / WFI01 / 66.41188 / 1006 / 2026-11-09T11:58:00.517 | F213 / — / 66.41188 / 1006 / 2026-11-09T11:58:00.517 |
| BUNIT | DN/s | MJy sr-1 |
| WCS | RA---TAN-SIP, A_ORDER 4 | RA---TAN (no SIP needed) |
| WCSERRMX | 0.0056854″ | 0.00463692″ |
| worst FITS−gwcs at 4 corners + center + (100,3000) | 0.00567″ ≤ WCSERRMX | 0.00464″ ≤ WCSERRMX |
| SCI == ASDF data, DQ == ASDF dq | yes, yes | yes, yes |

`hdul.verify("exception")` passes on both.

## Preview (FR-13, FR-14)

- `FR-13-preview-axes.png` (L2) and `FR-13-l3-preview-axes.png` (L3): RA/Dec axes, colorbar in
  the file's unit, flagged pixels in cyan with a legend; stars visible.
- `FR-14-preview.png` (`--size 1024`): 1022×1022 RGBA, stars visible; 74 719 transparent
  pixels (7.2%).
- BUG-02: `--size 512` → 511×511, 22.8% transparent (`BUG-02-preview-512.png`, and over white
  `BUG-02-preview-512-on-white.png`).

## Errors and help (FR-6, FR-15, FR-16)

```
$ roman download r0100601001001001001_0001_wfi99_f213
error: invalid dataset ID '...': detector: expected wfi01 to wfi18, got 'wfi99'                          (exit 1)
$ roman download r01006_p_v01001001001001_082m68x58y30_f999
error: invalid dataset ID '...': skycell filter: expected one of f062, ..., f213, got 'f999'           (exit 1)
$ roman search                 → usage error "give at least one of --target, --ra/--dec, --program or --filter" (exit 2)
$ roman search --ra 10 --program 1006 → usage error "give both ra and dec, or neither"                  (exit 2)
$ roman info /nonexistent.asdf → error: no such file: /nonexistent.asdf                                 (exit 1)
$ roman --help, roman preview --help → 5 commands, options with defaults
```

No traceback without `--debug`; with `--debug` the traceback is shown.

## Suite and CI (FR-17, FR-19)

- `uv run pytest`: 339 passed, 3 deselected (Python 3.11).
- `uv run --isolated --python 3.12 pytest`: 339 passed, 3 deselected.
- `uv run pytest -m remote`: 3 passed (task 9.0 run, 17:20).
- `.github/workflows/ci.yml`: on push and pull_request; matrix 3.11/3.12; ruff check + format
  check, mypy, pytest. Not yet run on GitHub (branch not pushed).
