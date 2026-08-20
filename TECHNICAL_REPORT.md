# Technical Report: ISRO Air Quality & HCHO Platform

## 1. Executive Summary

Air pollution remains a critical environmental and public health challenge across India. The lack of uniform, high-density ground monitoring infrastructure makes it difficult to ascertain real-time exposure to particulate matter (PM2.5) and volatile organic compounds like Formaldehyde (HCHO), a key ozone precursor. 

This platform provides an **AI-driven geospatial solution** that fuses satellite Earth Observations (INSAT-3D, Sentinel-5P TROPOMI, MODIS) with meteorological models (ERA5) and ground truth (CPCB stations). By leveraging advanced spatiotemporal Deep Learning (Attention-BiLSTM) and spatial clustering (DBSCAN), the system estimates high-resolution surface AQI, detects anomalous HCHO hotspots from biomass burning, and simulates pollutant transport. 

## 2. System Architecture

The solution uses a modern, scalable microservice-oriented architecture.

```mermaid
graph TD
    subgraph Data Layer
        A[Google Earth Engine] --> |Satellite Data| C
        B[CPCB / IMDAA] --> |Ground Truth| C
    end
    
    subgraph Backend Services [FastAPI Backend]
        C[Data Ingestion Pipeline] --> D(PostgreSQL + PostGIS)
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

### 2.1 Frontend: Next.js 16 & MapLibre
The client application is an Interactive GIS Dashboard built entirely in **Next.js 16** utilizing the App Router.
- **Aesthetic**: An ultra-premium "Apple Glass" effect powered by **Tailwind CSS v4** and **Shadcn UI**. The design features heavy backdrop-blurring, translucent paneling, and curated typography (`Inter` and `JetBrains Mono`).
- **Geospatial Engine**: **MapLibre GL JS** handles rendering millions of gridded prediction points, HCHO hotspot clusters, and active FIRMS fire locations over a sleek CartoDB Dark Matter basemap.
- **State Management**: Asynchronous data fetching is optimized via `@tanstack/react-query`.

### 2.2 Backend: FastAPI & PostgreSQL/PostGIS
The core API is built on asynchronous **FastAPI**, enabling high-throughput data requests from the frontend.
- **Database**: PostgreSQL outfitted with the **PostGIS** extension handles spatial queries (e.g., matching a user's clicked coordinate to the nearest PM2.5 prediction cell or analyzing the radius of a hotspot).
- **Task Orchestration**: **Celery** (backed by Redis) is used for scheduling asynchronous background tasks—such as daily data pulling from Earth Engine APIs, spatial interpolations, and ML model inference.

## 3. Data Integration Pipeline

The platform leverages multi-modal remote sensing and ground datasets:

1. **Sentinel-5P (TROPOMI)**: Primary source for Tropospheric HCHO column density. Provides the raw chemical signal used to identify industrial and pyrogenic VOC emissions.
2. **MODIS / VIIRS (FIRMS)**: Active fire product data used to associate HCHO spikes with agricultural residue burning and forest fires.
3. **INSAT-3D / MODIS AOD**: Aerosol Optical Depth provides the primary column-integrated proxy for surface PM2.5.
4. **ERA5 Reanalysis**: Planetary Boundary Layer Height (PBLH), Temperature, Relative Humidity, and U/V Wind vectors at 10m. These dictate how pollutants are trapped and transported.
5. **CPCB Ground Stations**: Provides target variables (`y_train`) to calibrate the satellite-to-surface relationship.

## 4. Analytical Modules

1. **Surface AQI Estimation**: Converts atmospheric column measurements (AOD) into ground-level PM2.5 concentrations using the Attention-BiLSTM architecture.
2. **HCHO Hotspot Detection**: Filters out TROPOMI noise and applies a rolling Z-score statistical baseline. Pixels breaching an anomaly threshold are clustered using spatial DBSCAN.
3. **Transport Analysis**: Evaluates wind vectors (U and V components) to trace air mass history back to origin points (e.g., predicting how smoke from Punjab stubble burning reaches Delhi).

## 5. Deployment & Scalability

- The entire stack is containerized using **Docker** and orchestrated via **Docker Compose**.
- Production environments can independently scale the FastAPI web servers and the heavy Celery ML worker nodes to manage peak data processing times. 

## 6. Conclusion
By integrating satellite remote sensing with Deep Learning, this platform successfully democratizes high-resolution air quality intelligence, providing actionable insights for policymakers under the framework of the National Clean Air Programme (NCAP).
