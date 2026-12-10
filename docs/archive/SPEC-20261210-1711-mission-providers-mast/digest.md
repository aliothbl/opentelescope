# Digest — SPEC-20261210-1711-mission-providers-mast: Mission providers and JWST/Hubble through MAST
<!-- ≤2000 bytes LF; the tool measures -->

**Summary:** A provider layer that lets the same search/download/open/preview/convert commands work for several telescopes, starting with JWST and Hubble through MAST, without changing Roman behavior.
**Size:** M · **Features:** archive, io, cli · **Created:** 2026-12-10 17:11 · **Completed:** 2026-12-10 17:08
**Criteria:** 8/8 closed · **Final commit:** `984b77c`
**Delivered:** COMPLETE — 8/8 criteria [x]; completion logged (17:07); R.7 done in features archive/io/cli; user authorized the close ("pode fechar a spec", 2026-12-10 17:02)
**Decisions:**
- Provider layer over the existing archive module
- Hubble: CAOM fallback when the HST mission index is empty

_Full context: journal.md + main.md in this folder._
