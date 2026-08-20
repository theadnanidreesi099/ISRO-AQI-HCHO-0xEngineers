# Model Documentation

This document provides a technical deep-dive into the machine learning and analytical algorithms powering the ISRO AQI & HCHO Platform.

## 1. Attention-BiLSTM for Surface AQI Estimation

Estimating surface-level PM2.5 from column-integrated Aerosol Optical Depth (AOD) requires modeling complex non-linear spatiotemporal relationships heavily influenced by meteorological conditions (Planetary Boundary Layer Height, relative humidity, and temperature).

### 1.1 Architecture
The platform utilizes a hybrid **Spatiotemporal Deep Learning** model:
- **1D CNN Layers**: Extracts local spatial/feature interactions between AOD, ERA5 meteorological data, and fire counts.
- **Bidirectional LSTM**: Captures temporal dependencies (e.g., aerosol accumulation and dispersion dynamics over the preceding 7-14 days).
- **Temporal Attention Mechanism**: A learned Bahdanau-style attention layer weights the most relevant historical time steps, allowing the model to focus on critical accumulation periods before predicting the current day's PM2.5.

### 1.2 Gaussian Negative Log-Likelihood (NLL) Loss
To provide decision-makers with confidence bounds, the model is trained as a Probabilistic Neural Network using a Gaussian NLL loss function. 
Instead of outputting a single deterministic PM2.5 value, the network features a bifurcated head that outputs:
1. **Mean ($\mu$)**: The predicted PM2.5 concentration.
2. **Log-Variance ($\log(\sigma^2)$)**: The predictive uncertainty.

*Loss Function*:
$L = \frac{1}{2} \sum \left( \log(\sigma^2) + \frac{(y - \mu)^2}{\sigma^2} \right)$

## 2. HCHO Hotspot Detection Pipeline

Tropospheric Formaldehyde (HCHO) is a proxy for Volatile Organic Compounds (VOCs). The platform uses statistical anomaly detection combined with spatial clustering to isolate meaningful emission events from TROPOMI data.

### 2.1 Anomaly Thresholding
1. **Quality Filtering**: Observations with a TROPOMI `quality_flag < 0.5` are discarded to mitigate cloud-cover interference.
2. **Baseline Computation**: A rolling median and standard deviation of HCHO values are computed over a 14-day trailing window.
3. **Z-Score Anomaly**:
   $Z = \frac{HCHO_{current} - HCHO_{median}}{HCHO_{std}}$
4. Only grid cells with $Z > 2.0$ are retained as potential hotspot nodes.

### 2.2 DBSCAN Clustering
The retained anomalous pixels are clustered using **Density-Based Spatial Clustering of Applications with Noise (DBSCAN)**.
- **Distance Metric**: Haversine (to correctly account for Earth's curvature).
- **Epsilon ($\epsilon$)**: 0.5 degrees.
- **Min Samples**: 3 contiguous grid cells.

The resulting clusters represent statistically significant, spatially coherent HCHO emission plumes.

## 3. Biomass Burning Impact & Source Region Identification

### 3.1 Fire Correlational Analysis
HCHO hotspots are spatially intersected with MODIS/VIIRS Active Fire point data. Hotspots that encapsulate a high density of Fire Radiative Power (FRP) anomalies are flagged as pyrogenic (biomass/forest fire origin).

### 3.2 Pollutant Transport (Wind Vector Trajectories)
To identify pollution source regions (e.g., attributing New Delhi's poor AQI to Punjab stubble burning), the system uses ERA5 10m U and V wind components. 
- Using simple Eulerian integration backwards in time, the platform estimates the trajectory of the air mass over the preceding 24-48 hours.
- These transport lines are visualized on the GIS Dashboard to trace observed pollution spikes back to their origin.
