"""
accessibility_score.py
─────────────────────────────────────────────────────────
Compute a normalised accessibility score for every zone based on
the network distance to the nearest facility.

    accessibility_i = 1 − (dist_i / max_dist)

So zones close to a facility → score near 1.0;
zones far away → score near 0.0.
"""

import geopandas as gpd


def compute_accessibility(zones: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """
    Add an ``accessibility`` column (float, 0–1) to *zones*.

    Requires ``nearest_facility_dist`` column from
    :func:`nearest_facility.compute_nearest_facility`.
    """
    print("[B3] Computing accessibility scores ...")

    zones = zones.copy()
    max_dist = zones["nearest_facility_dist"].max()

    if max_dist == 0:
        zones["accessibility"] = 1.0
    else:
        zones["accessibility"] = 1 - (zones["nearest_facility_dist"] / max_dist)

    # Clip to [0, 1]
    zones["accessibility"] = zones["accessibility"].clip(0, 1)

    print(f"[B3] Accessibility -- "
          f"min={zones['accessibility'].min():.3f}, "
          f"max={zones['accessibility'].max():.3f}, "
          f"mean={zones['accessibility'].mean():.3f}")

    return zones
