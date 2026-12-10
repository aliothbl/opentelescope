# Digest — SPEC-20261209-0845-release-pypi: Release to PyPI with a stable public API and date-filtered search
<!-- ≤2000 bytes LF; the tool measures -->

**Summary:** Publish roman-explorer on PyPI, freeze the public API that phase 2 consumes, and add the date filter the gallery needs, so phase 2 can start.
**Size:** M · **Features:** archive, cli · **Created:** 2026-12-09 08:45 · **Completed:** 2026-12-10 21:15
**Criteria:** 5/5 closed · **Final commit:** `a414990`
**Delivered:** COMPLETE. 0.1.0rc2 published on PyPI (release run 48653072538 green: build → TestPyPI → install on 3 OS → PyPI; checked with uvx). rc1 burned on TestPyPI (dependency-confusion fix b0705ff). `__version__` back to 0.1.0.dev0. Gotchas TestPyPI dependency confusion and pip index cache added to cli.md (user 21:15).
**Decisions:**
- Package name stays roman-explorer, command roman
- since and size for every mission; size only on request
- since inclusive in UTC, date column per mission, size_bytes on request
- User confirms since includes the day
- Criterion 1 proven by a 0.1.0rc1 release from the branch
- Feature docs, decisions and gotchas approved; close waits for the rc1 release
- Retry as 0.1.0rc2 with the fixed install step
- Next version 0.1.0.dev0; close the SPEC

_Full context: journal.md + main.md in this folder._
