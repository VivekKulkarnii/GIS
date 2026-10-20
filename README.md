# 🏙️ Urban Infrastructure Planning Platform

A GIS-based decision-support system that helps urban planners identify underserved areas and recommend optimal locations for new urban facilities (healthcare, education, public transport).

---

## 🌟 Key Features

| Branch | Component | Description |
|--------|-----------|-------------|
| **Branch 1** | **Data & GIS** | Administrative zone boundaries, population aggregation, real OSM facility extraction via OSMnx, and metric projected road networks with speeds/travel times. |
| **Branch 2** | **ML Demand Prediction** | Automated feature engineering, synthetic historical demand generator, Linear Regression & Random Forest model training, and zone-level demand forecasting. |
| **Branch 3** | **Accessibility & Recommendations** | High-performance reverse multi-source Dijkstra for road network distance, accessibility scoring, infrastructure gap analysis, MCDA weighted composite priority scoring, and intersection-based site selection. |
| **Branch 4** | **Backend & Dashboard** | Flask REST API serving GeoJSON, interactive dark-themed Leaflet.js choropleth map with interactive layers, dynamic weight adjustment sliders with real-time recalculation, and Chart.js analytics. |

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Full End-to-End Pipeline

Run all 4 branches in sequence to ingest GIS data, train ML models, compute accessibility, and output recommendations:

```bash
python run_pipeline.py
```

*Optional CLI arguments:*
```bash
# Custom city and facility type
python run_pipeline.py --city "Bangalore, India" --facility healthcare
python run_pipeline.py --facility education
python run_pipeline.py --facility transport
```

### 3. Launch the Interactive Dashboard

```bash
python -m branch4_backend_frontend.app
```

Open your browser to: **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🧪 Running Unit Tests

Run the complete test suite across all 4 branches:

```bash
python -m unittest discover tests
```

---

## 📁 Project Directory Structure

```
Mini Project/
├── config.py                       # Global settings (city, CRS, weights, paths)
├── requirements.txt                # Python dependencies
├── run_pipeline.py                 # End-to-end pipeline orchestrator
├── README.md                       # Documentation
│
├── branch1_data_gis/               # Branch 1: Data Acquisition & GIS
│   ├── __init__.py
│   ├── fetch_boundaries.py         # Boundary shapefile/GeoJSON loader or OSMnx grid
│   ├── fetch_population.py         # Census population loader or synthetic generator
│   ├── fetch_facilities.py         # OSMnx facility downloader
│   ├── fetch_road_network.py       # OSMnx drivable/walkable street network graph
│   └── gis_preprocessing.py        # CRS projection, spatial join, facility counts
│
├── branch2_ml_demand/              # Branch 2: Machine Learning Demand
│   ├── __init__.py
│   ├── feature_engineering.py      # Zone feature matrix builder
│   ├── generate_historical.py      # Synthetic historical demand generator
│   ├── train_model.py              # Linear Regression & Random Forest training & evaluation
│   └── predict_demand.py           # Per-zone demand inference
│
├── branch3_accessibility/          # Branch 3: Accessibility & Recommendation
│   ├── __init__.py
│   ├── nearest_facility.py         # Reverse multi-source network Dijkstra
│   ├── accessibility_score.py      # Normalized accessibility index
│   ├── gap_analysis.py             # Demand vs supply infrastructure gap
│   ├── priority_score.py           # MCDA weighted composite priority rank
│   └── recommend_locations.py      # Road intersection candidate location finder (cKDTree)
│
├── branch4_backend_frontend/       # Branch 4: Backend API & Frontend Dashboard
│   ├── __init__.py
│   ├── app.py                      # Flask entry point
│   ├── routes/
│   │   ├── api.py                  # GeoJSON REST API (/api/zones, /api/facilities, /api/stats, /api/analyze)
│   │   └── pages.py                # Dashboard & About HTML routes
│   ├── static/
│   │   ├── css/style.css           # Premium dark theme, responsive grid, glassmorphism
│   │   └── js/
│   │       ├── map.js              # Leaflet map, choropleth layer, custom markers, popups
│   │       ├── charts.js           # Chart.js priority histogram, demand-vs-supply, accessibility
│   │       └── controls.js         # Layer toggles, interactive weight sliders, real-time re-analysis
│   └── templates/
│       ├── base.html               # Base layout template
│       ├── index.html              # Main dashboard view
│       └── about.html              # Methodology and platform documentation
│
├── data/                           # Data storage
│   ├── raw/                        # Boundaries, population, and facilities cache
│   ├── processed/                  # zones.geojson, facilities.geojson, road_network.graphml
│   └── models/                     # Saved demand_model.pkl
│
├── notebooks/                      # Jupyter exploration notebooks
│   ├── 01_data_exploration.ipynb   # Boundary, population, and facility mapping
│   ├── 02_ml_experiments.ipynb     # Model training and feature importance experiments
│   └── 03_accessibility_demo.ipynb # Network distance and priority sensitivity demo
│
└── tests/                          # Automated unit tests
    ├── test_gis.py                 # Branch 1 unit tests
    ├── test_ml.py                  # Branch 2 unit tests
    ├── test_accessibility.py       # Branch 3 unit tests
    └── test_api.py                 # Branch 4 REST API & page route tests
```

---

## 🛠️ Technology Stack

- **GIS & Spatial Analysis**: GeoPandas, Shapely, OSMnx, PyOgrio, PyProj, SciPy
- **Machine Learning**: Scikit-Learn (LinearRegression, RandomForestRegressor), Joblib, NumPy, Pandas
- **Network Analysis**: NetworkX (multi-source Dijkstra shortest path routing)
- **Backend**: Python 3.10+, Flask, Flask-CORS
- **Frontend**: Leaflet.js, Chart.js, HTML5, Vanilla CSS3 (Custom Design System), ES6+ JavaScript
