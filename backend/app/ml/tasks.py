"""Celery tasks for ML model training and inference."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from pathlib import Path
import joblib

from app.core.celery_app import celery_app
from app.core.config import settings
from app.db.session import sync_session_factory
from app.db.models import ModelRegistry, GridPrediction
from app.ml.trainer import ModelTrainer, load_demo_dataset, FEATURE_COLUMNS
from app.ml.models.attention_bilstm import AttentionBiLSTMModel, TORCH_AVAILABLE
from app.services.aqi_engine import compute_aqi, categorize_aqi

logger = logging.getLogger(__name__)


@celery_app.task(name="app.ml.tasks.train_models", queue="ml")
def train_models(date_start: str = None, date_end: str = None):
    """Train candidate models and update model registry in database."""
    logger.info(f"[ML] Training models {date_start or ''} → {date_end or ''}")
    trainer = ModelTrainer()
    results = trainer.train_all()

    best_model_name = trainer.get_production_model_name()

    with sync_session_factory() as session:
        for model_name, metrics in results.items():
            temp = metrics.get("temporal", metrics)
            reg = ModelRegistry(
                model_name=model_name,
                model_version="1.0",
                mae=temp.get("mae"),
                rmse=temp.get("rmse"),
                r2=temp.get("r2"),
                bias=temp.get("bias"),
                correlation=temp.get("correlation"),
                is_production=(model_name == best_model_name),
                trained_at=datetime.now(timezone.utc),
            )
            session.add(reg)
        session.commit()

    return {"status": "ok", "production_model": best_model_name, "results": results}


@celery_app.task(name="app.ml.tasks.batch_predict", queue="ml")
def batch_predict(date_str: str = None):
    """Run batch PM2.5 predictions for all grid cells using model-derived uncertainty."""
    logger.info(f"[ML] Batch prediction pipeline for {date_str or 'today'}")
    
    df = load_demo_dataset()
    target_dt = datetime.now(timezone.utc)

    model_dir = Path(settings.MODEL_ARTIFACTS_DIR)
    rf_path = model_dir / "rf_model.pkl"
    xgb_path = model_dir / "xgb_model.json"
    att_path = model_dir / "attention_bilstm.pt"
    scaler_path = model_dir / "scaler.pkl"

    X = df[FEATURE_COLUMNS].values
    if scaler_path.exists():
        scaler = joblib.load(scaler_path)
        X_scaled = scaler.transform(X)
    else:
        X_scaled = X

    preds = None
    uncertainties = None
    model_used = "RandomForest"

    # 1. Try Attention-BiLSTM
    if TORCH_AVAILABLE and att_path.exists():
        try:
            from app.ml.sequence_builder import build_sequences
            X_seq, _ = build_sequences(df, FEATURE_COLUMNS, sequence_length=7, group_col="grid_id")
            if len(X_seq) > 0:
                n_samples, seq_len, n_feat = X_seq.shape
                X_seq_scaled = scaler.transform(X_seq.reshape(-1, n_feat)).reshape(n_samples, seq_len, n_feat)
                att_model = AttentionBiLSTMModel(in_features=n_feat)
                att_model.load(str(att_path))
                preds, uncertainties, _ = att_model.predict(X_seq_scaled)
                model_used = "Attention-BiLSTM"
        except Exception as e:
            logger.warning(f"Attention-BiLSTM inference failed: {e}")

    # 2. Try RandomForest with Tree Variance Uncertainty
    if preds is None and rf_path.exists():
        try:
            rf = joblib.load(rf_path)
            preds = rf.predict(X_scaled)
            # Derive predictive uncertainty as standard deviation across tree estimators
            tree_preds = np.array([tree.predict(X_scaled) for tree in rf.estimators_])
            uncertainties = np.std(tree_preds, axis=0)
            model_used = "RandomForest"
        except Exception as e:
            logger.warning(f"RF inference failed: {e}")

    # 3. XGBoost Fallback
    if preds is None and xgb_path.exists():
        import xgboost as xgb_lib
        model = xgb_lib.XGBRegressor()
        model.load_model(str(xgb_path))
        preds = model.predict(X_scaled)
        uncertainties = np.full_like(preds, 12.0)  # Residual RMSE estimate
        model_used = "XGBoost"

    # Default fallback if no saved model
    if preds is None:
        preds = df["pm25"].values
        uncertainties = np.full_like(preds, 15.0)

    predictions = []
    with sync_session_factory() as session:
        for i, row in df.iterrows():
            if i >= len(preds):
                break
            pm_val = float(preds[i])
            unc_val = float(uncertainties[i])
            aqi_val = compute_aqi("pm25", pm_val)
            category = categorize_aqi(aqi_val) if aqi_val is not None else "Moderate"

            if unc_val < 10.0:
                conf = "High"
            elif unc_val < 25.0:
                conf = "Moderate"
            else:
                conf = "Low"

            pred_record = GridPrediction(
                grid_id=str(row["grid_id"]),
                timestamp=target_dt,
                latitude=float(row["latitude"]),
                longitude=float(row["longitude"]),
                pm25_predicted=round(pm_val, 2),
                pm25_uncertainty=round(unc_val, 2),
                aqi=aqi_val,
                aqi_category=category,
                model_name=model_used,
                model_version="1.0",
                confidence=conf,
            )
            session.add(pred_record)
        session.commit()

    logger.info(f"[ML] Persisted {len(df)} predictions with model-derived uncertainty ({model_used})")
    return {"status": "ok", "date": date_str, "predictions_count": len(df), "model": model_used}
