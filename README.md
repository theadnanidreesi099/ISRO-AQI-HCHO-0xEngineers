# ISRO AQI & HCHO Platform

## Overview
Air pollution remains a critical environmental and public health challenge across India. The lack of uniform, high-density ground monitoring infrastructure makes it difficult to ascertain real-time exposure to particulate matter (PM2.5) and volatile organic compounds like Formaldehyde (HCHO), a key ozone precursor. 

This platform provides an **AI-driven geospatial solution** that fuses satellite Earth Observations (INSAT-3D, Sentinel-5P TROPOMI, MODIS) with meteorological models (ERA5) and ground truth (CPCB stations). By leveraging advanced spatiotemporal Deep Learning (Attention-BiLSTM) and spatial clustering (DBSCAN), the system estimates high-resolution surface AQI, detects anomalous HCHO hotspots from biomass burning, and simulates pollutant transport. 

---

## 1. System Architecture

The solution uses a modern, scalable microservice-oriented architecture.

```mermaid
graph TD
    subgraph Data Layer
        A[Google Earth Engine] --> |Satellite Data| C
        B[CPCB / IMDAA] --> |Ground Truth| C
    end
    
    subgraph Backend Services [FastAPI Backend]
        C[Data Ingestion Pipeline] --> D(PostgreSQL / Supabase + PostGIS)
        C --> E[Celery Task Queue]
        E --> F((Attention-BiLSTM Model))
        E --> G((DBSCAN HCHO Clustering))
        F --> D
        G --> D
    end

    subgraph Client Application [Next.js Frontend]
        H[API Router] --> I[React Query State]
        I --> J[Apple Glass Dashboard UI]
        I --> K[MapLibre GL JS Engine]
        D <--> H
    end
```

### 1.1 Frontend: Next.js 16 & MapLibre
The client application is an Interactive GIS Dashboard built entirely in **Next.js 16** utilizing the App Router.
- **Aesthetic**: An ultra-premium "Apple Glass" effect powered by **Tailwind CSS v4** and **Shadcn UI**. 
- **Geospatial Engine**: **MapLibre GL JS** handles rendering millions of gridded prediction points, HCHO hotspot clusters, and active FIRMS fire locations over a sleek CartoDB Dark Matter basemap.
- **State Management**: Asynchronous data fetching is optimized via `@tanstack/react-query`.

### 1.2 Backend: FastAPI & PostgreSQL/Supabase
The core API is built on asynchronous **FastAPI**, enabling high-throughput data requests from the frontend.
- **Database**: PostgreSQL outfitted with the **PostGIS** extension handles spatial queries. Can be hosted via Supabase.
- **Task Orchestration**: **Celery** (backed by Redis) is used for scheduling asynchronous background tasks—such as daily data pulling from Earth Engine APIs, spatial interpolations, and ML model inference.

---

## 2. Complete Data & ML Pipeline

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

### 2.1 Data Ingestion & Preprocessing
- **Satellite & Met Data**: Queries Google Earth Engine Python API (`COPERNICUS/S5P/NRTI/L3_HCHO`, `MODIS/061/MCD19A2_GRANULES`) and Copernicus CDS API.
- **Spatial Alignment**: Resampled to a 0.1° x 0.1° grid over the Indian subcontinent. Kriging interpolation handles cloud cover gaps.

---

## 3. Analytical Modules & Machine Learning

### 3.1 Attention-BiLSTM for Surface AQI Estimation
Estimating surface-level PM2.5 from column-integrated AOD requires modeling complex non-linear spatiotemporal relationships heavily influenced by meteorology (Planetary Boundary Layer Height, relative humidity).
- **1D CNN Layers**: Extracts local spatial/feature interactions.
- **Bidirectional LSTM**: Captures temporal dependencies (aerosol accumulation/dispersion over 7-14 days).
- **Temporal Attention Mechanism**: Weights historical time steps to focus on critical accumulation periods.
- **Gaussian Negative Log-Likelihood (NLL) Loss**: The network predicts the **Mean ($\mu$)** PM2.5 and **Log-Variance ($\log(\sigma^2)$)** to provide predictive uncertainty bounds.

### 3.2 HCHO Hotspot Detection Pipeline
Tropospheric Formaldehyde (HCHO) is a proxy for Volatile Organic Compounds (VOCs). 
1. **Quality Filtering**: Observations with a TROPOMI `quality_flag < 0.5` are discarded.
2. **Z-Score Anomaly**: $Z = \frac{HCHO_{current} - HCHO_{median}}{HCHO_{std}}$ against a 14-day rolling baseline.
3. **DBSCAN Clustering**: Retained pixels ($Z > 2.0$) are clustered using Haversine distance ($\epsilon=0.5^\circ$, min_samples=3) to identify significant emission plumes.

### 3.3 Biomass Burning Impact & Transport Analysis
- **Fire Correlation**: HCHO hotspots are spatially intersected with MODIS/VIIRS Active Fire point data.
- **Pollutant Transport**: To attribute pollution sources (e.g., Punjab stubble burning), the system uses ERA5 10m U and V wind components to estimate backward air mass trajectories over 24-48 hours.

---

## 4. Deployment & Scalability

- The entire stack is containerized using **Docker** and orchestrated via **Docker Compose**.
- The Next.js frontend can be deployed statically or via Vercel.
- The backend relies on FastAPI web servers and heavy Celery ML worker nodes to manage peak data processing times, storing results in a PostGIS-enabled PostgreSQL instance (or Supabase).
