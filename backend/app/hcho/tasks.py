"""Celery tasks for HCHO hotspot detection with dynamic fire association."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
import pandas as pd
from sqlalchemy import select, func

from app.core.celery_app import celery_app
from app.core.config import settings
from app.hcho.detector import HCHOHotspotDetector
from app.db.session import sync_session_factory
from app.db.models import HCHOHotspot, SatelliteObservation, FireEvent
from app.ml.trainer import load_demo_dataset

logger = logging.getLogger(__name__)


@celery_app.task(name="app.hcho.tasks.run_hotspot_detection", queue="processing")
def run_hotspot_detection(date_str: str = None):
    """Run HCHO hotspot detection pipeline and compute dynamic fire associations."""
    logger.info(f"[HCHO] Running hotspot detection for {date_str or 'today'} (DEMO_MODE={settings.DEMO_MODE})")

    target_dt = datetime.now(timezone.utc)
    if date_str:
        try:
            target_dt = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except Exception:
            pass

    # Load dataset according to DEMO_MODE setting
    if settings.DEMO_MODE:
        df = load_demo_dataset()
        if "hcho_quality" not in df.columns:
            df["hcho_quality"] = 0.9
    else:
        with sync_session_factory() as session:
            stmt = select(
                SatelliteObservation.latitude,
                SatelliteObservation.longitude,
                SatelliteObservation.hcho,
                SatelliteObservation.hcho_quality
            ).where(SatelliteObservation.hcho.isnot(None))
            res = session.execute(stmt).all()
            if res:
                df = pd.DataFrame(res, columns=["latitude", "longitude", "hcho", "hcho_quality"])
            else:
                df = pd.DataFrame(columns=["latitude", "longitude", "hcho", "hcho_quality"])

    if df.empty:
        logger.warning("[HCHO] No observation data available for hotspot detection")
        return {"status": "no_data", "date": date_str, "hotspots_detected": 0}

    detector = HCHOHotspotDetector()
    clusters = detector.detect_hotspots(df, target_date=target_dt)

    # Calculate dynamic fire associations for detected clusters
    with sync_session_factory() as session:
        for c in clusters:
            lat_min, lat_max = c.centroid_lat - 0.5, c.centroid_lat + 0.5
            lon_min, lon_max = c.centroid_lon - 0.5, c.centroid_lon + 0.5

            # Query actual fire events in the centroid vicinity
            fire_stmt = select(
                func.count(FireEvent.id),
                func.coalesce(func.avg(FireEvent.frp), 0.0),
                func.coalesce(func.max(FireEvent.frp), 0.0)
            ).where(
                FireEvent.latitude.between(lat_min, lat_max),
                FireEvent.longitude.between(lon_min, lon_max)
            )

            fire_res = session.execute(fire_stmt).first()
            fire_count = fire_res[0] if fire_res else 0
            fire_frp_avg = float(fire_res[1]) if fire_res else 0.0
            fire_frp_max = float(fire_res[2]) if fire_res else 0.0

            # Derive fire association dynamically
            if fire_frp_max > 300:
                fire_assoc = "Potential forest fire (high FRP)"
            elif fire_frp_avg > 50 and c.hcho_anomaly > 2.0:
                fire_assoc = "Potential agricultural residue burning"
            elif fire_count > 10:
                fire_assoc = "Potential widespread fire activity"
            elif fire_count > 0:
                fire_assoc = "Potential low-intensity fire activity"
            else:
                fire_assoc = "No strong fire association"

            # Derive confidence dynamically
            if fire_count >= 5 and c.hcho_anomaly > 2.5:
                assoc_conf = "High"
            elif fire_count > 0:
                assoc_conf = "Moderate"
            else:
                assoc_conf = "Low"

            db_hotspot = HCHOHotspot(
                hotspot_id=c.hotspot_id,
                date=c.date,
                centroid_lat=c.centroid_lat,
                centroid_lon=c.centroid_lon,
                mean_hcho=c.mean_hcho,
                max_hcho=c.max_hcho,
                hcho_anomaly=c.hcho_anomaly,
                cluster_size=c.cluster_size,
                state=c.state or "Punjab/Haryana",
                nearby_fire_count=fire_count,
                nearby_fire_frp_mean=round(fire_frp_avg, 2) if fire_count > 0 else None,
                fire_association=fire_assoc,
                fire_association_confidence=assoc_conf,
            )
            session.add(db_hotspot)
        session.commit()

    logger.info(f"[HCHO] Saved {len(clusters)} hotspots with dynamic fire associations")
    return {"status": "ok", "date": date_str, "hotspots_detected": len(clusters)}
