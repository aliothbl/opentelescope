# PRD — roman-explorer core

**Origin:** local (based on `intake/spec-projeto-python-imagens-roman.md`, @Alioth, 2026-12-08; user answers on 2026-12-08 19:14)

## Overview

Since December 7, 2026, the Nancy Grace Roman Space Telescope has been publishing WFI images on MAST. They come out in ASDF, a format that everyday astronomy tools (DS9, Aladin) cannot open. Finding, downloading and inspecting this data today means stitching several libraries together by hand and coping with the instability of the MAST search in this early phase of the mission.

The `roman-explorer` core is a Python package, for personal use with public source code, that covers the "MAST observation → local file → summary → preview → FITS" path end to end. Access is through a simple Python API and a `roman` command line.

The project's larger goal is to **produce star catalogs** (the `catalog` module, the next SPEC). That is why the core prioritizes faithful data: correct astrometry (WCS), preserved physical units and an always-accessible quality mask. Color images come after the catalogs.

## Goals

- **End to end without code:** starting from a real Galactic Plane Survey ID (program 1004), the download → summarize → preview → convert steps run from the command line alone, and the FITS opens in DS9 with correct coordinates.
- **Ready for catalogs:** image, uncertainty, quality, WCS and physical unit of L2 and L3 are accessible in one call, without knowing the ASDF format.
- **Robust to an unstable MAST:** a search that fails temporarily is retried automatically, and repeating the same search within 24 h does not query MAST again.
- **Reliable without network:** the whole default test suite runs offline. Lint, types and tests pass in CI on every push.
- **Astrometry metric:** the maximum error of the approximate astrometry in the FITS is measured and documented for a test field.

## User stories

Primary persona: **independent researcher**. Uses Python in notebooks and scripts, runs locally and wants to get to star catalogs from Roman data.

Secondary persona: **reader of the public repository**. Installs from git and follows the README.

- As a researcher, I want to search Roman observations by target name, coordinates, program or filter, to find data for the field I care about.
- As a researcher, I want to download files only once into a local cache, so I don't waste time or bandwidth redoing downloads.
- As a researcher, I want the search to keep working when MAST is slow, so I don't have to retry by hand.
- As a researcher, I want to open an L2 or L3 file and get image, uncertainty, quality, WCS and metadata ready to use, to measure sources without studying the ASDF format.
- As a researcher, I want to understand a dataset ID (program, visit, detector, filter), to group exposures by filter and name outputs.
- As a researcher, I want a quick summary of a file, to decide whether it is worth analyzing.
- As a researcher, I want a preview with good contrast, to inspect the field and share it.
- As a researcher, I want to convert to FITS, to open it in DS9 and use tools I already know.
- As a repository reader, I want to install and run an example in a few minutes by following the README.

Edge cases:
- MAST down or slow: fails with a clear message after the retries.
- Interrupted download: the partial file is downloaded again.
- L1 file: metadata only.
- Malformed ID: the message points to the wrong part.
- All pixels bad, or file without WCS: preview without celestial axes, with a warning.
- Exclusive-access data without a credential: the message explains how to provide it.

## Core features

### Search and download (archive area)

The entry point to MAST must be fault tolerant and economical, because the Roman search times out under load in this phase of the mission.

- **FR-1** — Search Roman observations on MAST by target name, by coordinates with radius, by program, by filter and by product level (L1, L2, L3), combinable. The result is a table.
- **FR-2** — Download the products of a search, or of a dataset ID, to a configurable local cache. Files already complete are not downloaded again, and incomplete files are.
- **FR-3** — Automatically retry queries and downloads that fail due to timeout or temporary server error, with increasing wait between attempts and a configurable time limit. Once the attempts are exhausted, fail with a clear message.
- **FR-4** — Reuse the result of an identical search made less than 24 h ago, without a new MAST query, with an option to force a refresh.
- **FR-5** — Access exclusive-access data using a MAST credential provided by the user's environment. The credential is never written to disk, logs or output.
- **FR-6** — Decompose a Roman dataset ID into program, plan, pass, segment, observation, visit, exposure, detector and filter. Reject invalid IDs with a message that points to the invalid component.

### Opening files (io area)

This is the foundation of the catalogs: the data must reach the analysis with unit and astrometry intact.

- **FR-7** — Open L2 (per-detector image) and L3 (mosaic) files and expose image, uncertainty, quality mask, WCS and metadata, with the physical unit recorded.
- **FR-8** — Read the metadata of L1 files. Requesting the image data of an L1 results in an explanatory error, because reducing L1 is the job of the official pipeline.
- **FR-9** — Apply the quality mask on demand, marking bad pixels as invalid in the image and in the uncertainty.
- **FR-10** — Show a summary of the file: level, filter, detector, exposure time, center coordinates and dimensions.

### Conversion to FITS (io area)

- **FR-11** — Convert L2 and L3 to FITS with image, uncertainty and quality in separate extensions, astrometry that DS9 understands, and the main metadata in the header (filter, detector, exposure time, program, observation date).
- **FR-12** — Preserve the physical unit in the FITS and report the precision of the approximate astrometry: the maximum error relative to the original WCS, in arcsec, is computed and recorded in the header.

### Visualization (viz area)

- **FR-13** — Generate a preview with configurable contrast stretch (default asinh, percentile clipping) and celestial-coordinate axes when there is a WCS.
- **FR-14** — Export a reduced PNG for sharing, without axes, with configurable maximum size and transparent bad pixels.

### Command line (cli area)

- **FR-15** — Provide the `search`, `download`, `info`, `preview` and `to-fits` commands, equivalent to the capabilities FR-1, FR-2, FR-10, FR-13/FR-14 and FR-11.
- **FR-16** — Each command has its own help, returns a non-zero exit code on error and shows readable error messages, without a stack trace by default.

### Quality and distribution

- **FR-17** — The default test suite runs without network and without large files, using small synthetic data. Tests against the real MAST live in a separate group, run only by hand.
- **FR-18** — Repository with a README (installation from git, short Python example, list of commands and astrometry precision) and a BSD-3-Clause license.
- **FR-19** — Continuous integration runs lint, type checking and tests on Python 3.11 and 3.12 on every push and pull request.

## User experience

- **Main flow:**
  1. `roman search --program 1004 --level L2`
  2. `roman download <ID>`
  3. `roman info <file>`
  4. `roman preview <file> -o field.png`
  5. `roman to-fits <file>`
  6. Open the FITS in DS9.
- **Python flow:** the same capabilities as functions that take and return common types (paths, arrays, tables), usable in a notebook.
- **Feedback:** long downloads show progress. Retries against MAST are announced, so the user knows the program has not hung.
- **Messages:** in plain language, saying what to do next, for example "set MAST_API_TOKEN" or "the ID has 8 program digits, expected 5".
- **Language:** all user-facing text (CLI, errors, docs) is in English (user decision 2026-12-08 20:18).
- **Accessibility:**
  - CLI output does not rely on color alone to convey state.
  - The default colormap for previews is grayscale.
  - Alternative colormaps are configurable, with a preference for perceptually uniform maps.

## High-level technical constraints

- **Mandatory integration:** the MAST archive (Roman search and download) and the official Roman ASDF format, at levels L1, L2 and L3.
- **Language:** Python 3.11 or newer. Runs locally on Linux. Use on the Roman Research Nexus is not a requirement.
- **MAST instability:** the search times out under load in this phase of the mission. The system cannot depend on a single attempt.
- **Data size:** an L2 file is tens of MB, and L3 mosaics are larger. Data never enters the repository.
- **Security:** the MAST credential comes only from the environment and is never persisted or displayed.
- **Compatibility:** the official Roman format libraries change often. Compatible versions must be pinned and checked in CI.
- **License:** BSD-3-Clause, compatible with the Astropy/STScI ecosystem. Public repository.

## Out of scope

- Color composites (`color` module) and source catalogs (`catalog` module). They are the next SPECs, catalogs first, after the "real ID to FITS" gate is met.
- Data reduction from L1 (the official pipeline's job).
- Spectroscopy (grism and prism), L4 catalogs and web interface.
- Publishing on PyPI. The package is installed from git, for personal use.
- Running on and optimizing for the Roman Research Nexus or direct access to the cloud buckets.
- Introductory notebook. Deferred until after the manual test with real data.
