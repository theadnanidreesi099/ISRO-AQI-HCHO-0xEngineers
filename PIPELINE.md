# Complete Data & ML Pipeline

This document details the end-to-end data ingestion, processing, and machine learning pipeline for the ISRO AQI & HCHO Platform.

```mermaid
graph TD
    subgraph 1. Data Ingestion
        A[Google Earth Engine API] -->|TROPOMI HCHO, MODIS AOD| D(Raw Data Store)
        B[Copernicus CDS API] -->|ERA5 Met Data| D
        C[NASA FIRMS API] -->|Active Fires| D
    end

    subgraph 2. Preprocessing & Alignment
        D --> E[Spatial Resampling to 0.1° Grid]
        D --> F[Temporal Alignment daily]
        E --> G(Processed Data Store)
        F --> G
    end

    subgraph 3. Model Training & Validation
        G --> H[Spatial K-Fold Cross Validation]
        H --> I[Attention-BiLSTM Trainer]
        I -->|Gaussian NLL Loss| J[Evaluate Uncertainty]
        J --> K(MLflow Model Registry)
    end

    subgraph 4. Daily Inference & HCHO Clustering
        G --> L[Attention-BiLSTM Inference]
        L --> M[Surface PM2.5 & AQI Map]
        
        G --> N[TROPOMI Quality Filter & Baseline]
        N --> O[Z-Score Anomaly Thresholding]
        O --> P[DBSCAN Clustering]
        P --> Q[HCHO Hotspot Map]
    end

    subgraph 5. Database & UI
        M --> R[(PostgreSQL / Supabase)]
        Q --> R
        R --> S[FastAPI / Next.js Dashboard]
    end
```

## 1. Data Ingestion (Celery Tasks)
The pipeline is orchestrated by **Celery** workers running on a daily schedule.
- **`fetch_satellite_data`**: Queries the Google Earth Engine Python API for `COPERNICUS/S5P/NRTI/L3_HCHO` and `MODIS/061/MCD19A2_GRANULES` (AOD).
- **`fetch_weather_data`**: Connects to the Copernicus CDS API to download ERA5 planetary boundary layer height, temperature, relative humidity, and 10m u/v wind vectors.
- **`fetch_fire_data`**: Calls the NASA FIRMS Area API to retrieve active fire anomalies (FRP).

## 2. Preprocessing (Spatial & Temporal Alignment)
Because satellite orbits and weather models use different native resolutions, everything is aligned to a standard grid.
- **Resolution**: 0.1° x 0.1° (approx 11km) over the Indian subcontinent.
- **Missing Data Handling**: Kriging interpolation is used to fill minor gaps in AOD caused by cloud cover.

## 3. ML Model Training
The PM2.5 estimator is an **Attention-BiLSTM** built in PyTorch.
1. **Sequence Building**: `sequence_builder.py` constructs a sliding 7-day window of historical features (AOD, meteorological data) for every spatial grid cell.
2. **Spatial CV**: `spatial_cv.py` prevents data leakage by ensuring training and validation folds are geographically distinct.
3. **Trainer**: `trainer.py` executes the PyTorch training loop, minimizing the **Gaussian Negative Log-Likelihood (NLL)** to learn both the mean PM2.5 and the predictive uncertainty (variance).
4. **MLflow**: Training runs, metrics, and PyTorch weight artifacts `.pt` are logged to a local MLflow SQLite registry.

## 4. Daily Inference & Hotspot Detection
Once a model is trained, the daily Celery task switches to inference mode.
- **AQI Calculation**: The model predicts PM2.5 for the day. These values are mapped to the Indian National AQI index categories (Good to Severe).
- **HCHO DBSCAN**: The `HCHOHotspotDetector` computes a 14-day rolling median baseline. Cells exceeding a Z-score of 2.0 are clustered using the Haversine distance metric and DBSCAN.
- **Wind Transport**: For detected hotspots, the backend simulates a 24-hour backward trajectory using ERA5 wind components to estimate the pollution origin.

## 5. Storage and Serving
- All processed grids, active fires, and hotspots are pushed to the **Supabase PostgreSQL** database.
- PostGIS extensions enable efficient geographic bounding box queries from the FastAPI server to the Next.js MapLibre frontend.
