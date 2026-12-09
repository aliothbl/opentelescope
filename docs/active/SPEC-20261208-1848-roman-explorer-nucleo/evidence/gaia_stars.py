"""Gaia DR3 reference stars for the manual DS9 check of a FITS written by `roman to-fits`.

Picks bright, isolated, unsaturated-looking Gaia stars inside the image (one near the
center, one near each of two opposite corners), propagates them to the observation date
with their proper motion, and prints their DS9 pixel position (1-based) and RA/Dec.
Also measures, for information, the offset between each star's centroid in the image and
its Gaia position (this does not replace the DS9 check).
"""

import sys
import warnings

import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS, FITSFixedWarning
from astroquery.gaia import Gaia

path = sys.argv[1]
with fits.open(path) as hdul:
    header = hdul["SCI"].header
    data = np.asarray(hdul["SCI"].data, dtype=float)
    dq = np.asarray(hdul["DQ"].data)
    date_obs = Time(hdul[0].header["DATE-OBS"])
with warnings.catch_warnings():
    warnings.simplefilter("ignore", FITSFixedWarning)
    wcs = WCS(header)
ny, nx = data.shape
center = wcs.pixel_to_world((nx - 1) / 2, (ny - 1) / 2)

Gaia.ROW_LIMIT = -1
query = f"""
SELECT source_id, ra, dec, pmra, pmdec, parallax, phot_g_mean_mag
FROM gaiadr3.gaia_source
WHERE 1 = CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {center.ra.deg}, {center.dec.deg}, 0.05))
  AND phot_g_mean_mag < 19
"""
stars = Gaia.launch_job_async(query).get_results()
print(f"{len(stars)} Gaia DR3 sources with G < 19 within 3 arcmin of the center")

pm_ok = np.isfinite(np.asarray(stars["pmra"], float)) & np.isfinite(np.asarray(stars["pmdec"], float))
coords = SkyCoord(
    ra=np.asarray(stars["ra"], float) * u.deg,
    dec=np.asarray(stars["dec"], float) * u.deg,
    pm_ra_cosdec=np.where(pm_ok, np.asarray(stars["pmra"], float), 0.0) * u.mas / u.yr,
    pm_dec=np.where(pm_ok, np.asarray(stars["pmdec"], float), 0.0) * u.mas / u.yr,
    obstime=Time(2016.0, format="jyear"),
)
now = coords.apply_space_motion(new_obstime=date_obs)
x, y = wcs.world_to_pixel(now)
g = np.asarray(stars["phot_g_mean_mag"], float)

inside = (x > 60) & (x < nx - 61) & (y > 60) & (y < ny - 61)
# isolated: no other source with G < g + 3 within 6 arcsec
sep_idx = now.search_around_sky(now, 6 * u.arcsec)
crowded = np.zeros(len(now), bool)
for i, j in zip(sep_idx[0], sep_idx[1], strict=True):
    if i != j and g[j] < g[i] + 3:
        crowded[i] = True
# bright but not saturated in a 66 s F213 exposure: take 15 < G < 17.5
candidates = np.nonzero(inside & ~crowded & (g > 15) & (g < 17.5) & pm_ok)[0]
print(f"{len(candidates)} isolated candidates with 15 < G < 17.5")


def pick(tx: float, ty: float) -> int:
    d = np.hypot(x[candidates] - tx, y[candidates] - ty)
    return int(candidates[np.argmin(d)])


targets = {
    "1 (center)": pick((nx - 1) / 2, (ny - 1) / 2),
    "2 (corner x=0,y=0)": pick(300, 300),
    "3 (corner x=max,y=max)": pick(nx - 301, ny - 301),
}


def centroid(xc: float, yc: float, half: int = 6) -> tuple[float, float]:
    x0, y0 = int(round(xc)), int(round(yc))
    cut = data[y0 - half : y0 + half + 1, x0 - half : x0 + half + 1].copy()
    bad = dq[y0 - half : y0 + half + 1, x0 - half : x0 + half + 1] & 1
    cut[(bad != 0) | ~np.isfinite(cut)] = np.nan
    cut = cut - np.nanmedian(cut)
    cut[cut < 0] = 0
    cut = np.nan_to_num(cut)
    yy, xx = np.mgrid[-half : half + 1, -half : half + 1]
    return x0 + float((xx * cut).sum() / cut.sum()), y0 + float((yy * cut).sum() / cut.sum())


print(f"\nobservation date {date_obs.isot}; Gaia positions propagated from J2016.0 with proper motion")
print("DS9 pixel = 1-based (image x, y); coordinates ICRS, degrees\n")
print(f"{'star':24s} {'DS9 x':>8s} {'DS9 y':>8s} {'Gaia RA':>12s} {'Gaia Dec':>12s} {'G':>5s}   image centroid vs Gaia")
for label, i in targets.items():
    cx, cy = centroid(float(x[i]), float(y[i]))
    measured = wcs.pixel_to_world(cx, cy)
    offset = measured.separation(now[i]).to(u.arcsec).value
    print(
        f"{label:24s} {x[i] + 1:8.1f} {y[i] + 1:8.1f} {now[i].ra.deg:12.6f} {now[i].dec.deg:12.6f} {g[i]:5.2f}"
        f"   {offset:.3f}\"  (source_id {stars['source_id'][i]})"
    )
