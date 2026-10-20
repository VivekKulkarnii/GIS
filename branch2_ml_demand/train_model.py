"""
train_model.py
─────────────────────────────────────────────────────────
Train Linear Regression and Random Forest models on the zone-level
feature matrix, evaluate both, and persist the best model.
"""

import os
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config


def _evaluate(name: str, y_true, y_pred) -> dict:
    """Compute and print MAE / RMSE / R² for a model."""
    mae = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2 = r2_score(y_true, y_pred)
    print(f"  {name:25s}  MAE={mae:8.2f}  RMSE={rmse:8.2f}  R2={r2:.4f}")
    return {"model": name, "mae": mae, "rmse": rmse, "r2": r2}


def train_and_save(features: pd.DataFrame,
                   target: pd.Series,
                   test_size: float = 0.2,
                   seed: int = 42) -> dict:
    """
    Train LR + RF, evaluate on a hold-out set, save the best model.

    Parameters
    ----------
    features : pd.DataFrame
        Feature matrix (zone_id as index).
    target : pd.Series
        Target variable (demand), same index as features.
    test_size : float
        Fraction of data for testing.
    seed : int
        Random seed.

    Returns
    -------
    dict  — { 'model': fitted estimator,
              'metrics': { 'lr': {...}, 'rf': {...} },
              'best_name': str }
    """
    X_train, X_test, y_train, y_test = train_test_split(
        features, target, test_size=test_size, random_state=seed
    )

    print(f"[B2] Training set: {len(X_train)} zones | Test set: {len(X_test)} zones")

    # ── Linear Regression ──────────────────────────────────
    lr = LinearRegression()
    lr.fit(X_train, y_train)
    lr_metrics = _evaluate("Linear Regression", y_test, lr.predict(X_test))

    # ── Random Forest ──────────────────────────────────────
    rf = RandomForestRegressor(n_estimators=100, max_depth=8,
                               random_state=seed, n_jobs=-1)
    rf.fit(X_train, y_train)
    rf_metrics = _evaluate("Random Forest", y_test, rf.predict(X_test))

    # ── Select best by R² ──────────────────────────────────
    if rf_metrics["r2"] >= lr_metrics["r2"]:
        best_model, best_name = rf, "RandomForest"
    else:
        best_model, best_name = lr, "LinearRegression"

    print(f"[B2] Best model: {best_name}")

    # Save
    model_path = os.path.join(config.MODEL_DIR, "demand_model.pkl")
    joblib.dump(best_model, model_path)
    print(f"[B2] Model saved -> {model_path}")

    # Feature importances (RF only)
    if best_name == "RandomForest":
        importances = pd.Series(best_model.feature_importances_,
                                index=features.columns).sort_values(ascending=False)
        print("[B2] Feature importances:")
        for feat, imp in importances.items():
            print(f"     {feat:25s} {imp:.4f}")

    return {
        "model": best_model,
        "metrics": {"lr": lr_metrics, "rf": rf_metrics},
        "best_name": best_name,
    }
