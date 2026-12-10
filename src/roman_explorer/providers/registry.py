"""The missions known to roman-explorer, available and planned.

MAST column names for JWST and HST come from the astroquery "Mission Searches" docs and
the MAST JWST metadata notebook (checked 2026-12-10); ``tests/remote/test_missions_live.py``
confirms them against the real archive.
"""

from __future__ import annotations

from .base import Mission

ROMAN = Mission(
    name="roman",
    title="Nancy Grace Roman Space Telescope (WFI)",
    archive="MAST",
    provider="mast",
    status="available",
    description="WFI images: L1 raw ramps, L2 calibrated exposures, L3 mosaics (ASDF)",
    file_format="asdf",
    mast_name="roman_wfi",
)

JWST = Mission(
    name="jwst",
    title="James Webb Space Telescope",
    archive="MAST",
    provider="mast",
    status="available",
    description="NIRCam, NIRISS, MIRI imaging: _uncal, _cal and _i2d mosaics (FITS)",
    mast_name="jwst",
    columns={
        "dataset": "fileSetName",
        "program": "program",
        "instrument": "instrume",
        "filter": "opticalElements",
        "level": "productLevel",
    },
    level_values={"L1": "1b", "L2": "2b", "L3": "3"},
    level_suffixes={"L1": ("_uncal",), "L2": ("_cal",), "L3": ("_i2d",)},
    fixed_criteria={"exp_type": "*IMAGE*"},
    filter_wildcard=True,
    dq_bad_bits=1,  # DO_NOT_USE, as in Roman
)

HST = Mission(
    name="hst",
    title="Hubble Space Telescope",
    archive="MAST",
    provider="mast",
    status="available",
    description="ACS, WFC3, WFPC2... imaging: _raw, _flt/_flc and _drz/_drc (FITS)",
    mast_name="hst",
    columns={
        "dataset": "sci_data_set_name",
        "program": "sci_pep_id",
        "instrument": "sci_instrume",
        "filter": "sci_spec_1234",
    },
    # HST datasets hold every level: the level only picks the file.
    level_values={"L1": None, "L2": None, "L3": None},
    level_suffixes={"L1": ("_raw",), "L2": ("_flc", "_flt"), "L3": ("_drc", "_drz")},
    fixed_criteria={"sci_obs_type": "IMAGE"},
    filter_wildcard=True,
    # HST DQ bits differ per instrument; previews only mask non-finite pixels and
    # pixels without coverage.
    dq_bad_bits=0,
)

_PLANNED = (
    Mission(
        name="tess",
        title="Transiting Exoplanet Survey Satellite",
        archive="MAST",
        provider="mast",
        status="planned",
        description="light curves, target pixel files and full-frame image cutouts",
    ),
    Mission(
        name="gaia",
        title="Gaia (ESA)",
        archive="ESA",
        provider="esa",
        status="planned",
        description="star catalog: positions, distances, motions, magnitudes",
    ),
    Mission(
        name="euclid",
        title="Euclid (ESA)",
        archive="ESA",
        provider="esa",
        status="planned",
        description="wide-field images, the natural companion of Roman",
    ),
    Mission(
        name="sdss",
        title="Sloan Digital Sky Survey",
        archive="SDSS",
        provider="sdss",
        status="planned",
        description="classic images and spectra, widely used in teaching",
    ),
    Mission(
        name="rubin",
        title="Vera C. Rubin Observatory (LSST)",
        archive="Rubin",
        provider="rubin",
        status="planned",
        description="when its data is publicly reachable (most data has a proprietary period)",
    ),
)

MISSIONS: dict[str, Mission] = {m.name: m for m in (ROMAN, JWST, HST, *_PLANNED)}
