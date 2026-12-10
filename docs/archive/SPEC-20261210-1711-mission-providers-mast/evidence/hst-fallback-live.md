# Hubble against the real MAST — 2026-12-10 16:55

## Diagnosis (raw POST to `https://mast.stsci.edu/search/<mission>/api/v0.1/search`, `{"limit": 2, "skip_count": false}`)

| mission | HTTP | totalResults |
|---|---|---|
| hst | 200 | 0 (also with `sci_pep_id`, `sci_instrume`, target M51, `sci_start_time`) |
| roman_wfi | 200 | 912965 |
| hsla | 200 | 6878 |
| ullyses | 200 | 508 |
| jwst (no conditions) | 200 | 342306 |

CAOM: `Observations.query_criteria(obs_collection="HST", proposal_id="12451")` → 209 rows.
`MastMissions(mission="hst").get_product_list("jbtaa8010")` → 103 products (`_drz.fits`, `_drc.fits`, ...): the HST product list works, only the search index is empty.

## Live tests

`uv run pytest -m remote -q tests/remote/test_missions_live.py` → 7 passed (columns, real search JWST/HST, science file listed for JWST L3, HST L2 and HST L3).

## CLI end to end (Hubble through the fallback)

```
$ roman search --mission hst --target M51 --instrument WFC3 --filter F160W --limit 1 --refresh -o found.ecsv
warning: the MAST Hubble Space Telescope search returned no rows; the results come from the MAST Observations catalog instead
sci_data_set_name sci_pep_id sci_spec_1234 sci_instrume
        IEJK54010      16508         F160W      WFC3/IR
$ roman download --from found.ecsv --dest files
info: downloading iejk54afq_flt.fits (16.6 MB)
$ roman info files/iejk54afq_flt.fits
level L2 · filter F160W · detector IR · exposure 299.231 s · center 202.487092 +47.195217 (from wcs) · 1014 x 1014 · ELECTRONS/S
$ roman preview files/iejk54afq_flt.fits -o preview.png
```

Preview: `hst-m51-wfc3ir-preview.png` (M51 nucleus and arms).
