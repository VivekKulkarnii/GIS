"""
gap_analysis.py
─────────────────────────────────────────────────────────
Compute infrastructure gap per zone:

    gap_i = predicted_demand_i − current_supply_i

where current_supply is approximated by ``num_facilities``.
A positive gap means the zone is under-served.
"""

import geopandas as gpd


def compute_gap(zones: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """
    Add an ``infrastructure_gap`` column to *zones*.

    Requires:
        predicted_demand  (from Branch 2)
        num_facilities    (from Branch 1)
    """
    print("[B3] Computing infrastructure gap ...")

    zones = zones.copy()

    # Normalise supply to the same scale as demand so the gap is meaningful
    demand = zones["predicted_demand"].values.astype(float)
    supply = zones["num_facilities"].values.astype(float)

    # Scale supply to demand range so subtraction is fair
    if supply.max() > 0:
        supply_scaled = supply / supply.max() * demand.max()
    else:
        supply_scaled = supply

    zones["infrastructure_gap"] = demand - supply_scaled
    zones["infrastructure_gap"] = zones["infrastructure_gap"].clip(lower=0)

    print(f"[B3] Gap -- min={zones['infrastructure_gap'].min():.0f}, "
          f"max={zones['infrastructure_gap'].max():.0f}, "
          f"mean={zones['infrastructure_gap'].mean():.0f}")

    return zones
