# Task 7.0: `archive.download` — file cache and atomic download

<critical>Read prd.md and techspec.md in this folder; without that reading the task is invalid</critical>

## Overview

Download the products of a search, or of dataset IDs, to the local cache: complete files are not downloaded again, incomplete ones are. Uses the same retry as task 6.0.

<skills>
### Standard Skills Compliance

- `sdd-run-task` / `sdd-task-reviewer`.
- `MastMissions.get_product_list` / `filter_products` / `download_products(download_dir=..., flat=True)` confirmed in the techspec.
</skills>

<requirements>
- FR-2: accepts a `Table` from `search`, an ID or a list of IDs (validated by `ids.parse_id`); destination = cache (`files/<dataset_id>/`) or `dest`; skips complete files (same size); re-downloads partial ones.
- FR-3: retry on `get_product_list` and on each file.
- PRD, Feedback: visible progress on long downloads (one line per file + astroquery's progress).
</requirements>

## Subtasks

- [x] 7.1 Normalize the input (`Table | str | Sequence[str]`) to the list of dataset ids. (2026-12-09 16:25, commit `2ce9a06`)
- [x] 7.2 List and filter the science products (asdf) with retry; an empty response raises a readable error with the ID. (2026-12-09 16:25, commit `2ce9a06`)
- [x] 7.3 Download to a temporary directory inside the cache, size check and `os.replace` to the destination; a `.part`/size-mismatched file is downloaded again; a complete one is skipped with an INFO log. (2026-12-09 16:25, commit `2ce9a06`)
- [x] 7.4 Return `list[Path]` in input order. (2026-12-09 16:25, commit `2ce9a06`)
- [x] 7.5 Extend the fake MAST (writes files of controlled size, can "interrupt") and the tests in `tests/test_archive.py`: complete file skipped (0 downloads on the 2nd call), partial file re-downloaded, size mismatch after download raises an error and leaves no debris at the destination, retry on download, invalid ID rejected before calling MAST. (2026-12-09 16:25, commit `2ce9a06`)

## Implementation Details

See techspec.md: "Integration Points" → Download; "Data Models" → On-disk cache; "Key Decisions" (atomic download; hash rejected).

## Success Criteria

- `uv run pytest tests/test_archive.py` passes in full (closes the `archive` criterion in main.md together with task 6.0).

## Task Tests

- [x] Unit tests (`test_archive.py`, download part) (2026-12-09 16:25, commit `2ce9a06`)
- [x] Integration tests: `search` → `download` with the fake MAST → `io.open_image` on the downloaded file (synthetic fixture served by the fake) (2026-12-09 16:25, commit `2ce9a06`)
- [ ] E2E: the real download is in the `remote` test and the manual test (task 9.0)

<critical>ALWAYS CREATE AND RUN THE TASK TESTS BEFORE CONSIDERING IT DONE</critical>

## Relevant Files

- `src/roman_explorer/archive.py`, `src/roman_explorer/ids.py`
- `tests/fakes.py`, `tests/test_archive.py`
