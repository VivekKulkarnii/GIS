"""
predict_demand.py
─────────────────────────────────────────────────────────
Load the persisted demand model and predict demand per zone.
Attaches a ``predicted_demand`` column to the zones GeoDataFrame.
"""

import os
import joblib
import pandas as pd
import geopandas as gpd

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config

from branch2_ml_demand.feature_engineering import build_features


def predict(zones: gpd.GeoDataFrame,
            model_path: str = None) -> gpd.GeoDataFrame:
    """
    Predict demand for every zone using the saved model.

    Parameters
    ----------
    zones : GeoDataFrame
        Enriched zones (from Branch 1).
    model_path : str | None
        Path to the saved sklearn estimator.

    Returns
    -------
    GeoDataFrame with a new ``predicted_demand`` column.
    """
    model_path = model_path or os.path.join(config.MODEL_DIR,
                                            "demand_model.pkl")
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"Model not found at {model_path}. Run train_model.py first."
        )

    model = joblib.load(model_path)
    features = build_features(zones)

    preds = model.predict(features)
    preds = preds.clip(min=0).astype(int)

    zones = zones.copy()
    zones["predicted_demand"] = preds

    print(f"[B2] Predicted demand -- "
          f"min={preds.min()}, max={preds.max()}, mean={preds.mean():.0f}")

    return zones
