import os
import random
import uuid
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv

# We use the official supabase python client
try:
    from supabase import create_client, Client
except ImportError:
    print("Please install supabase: pip install supabase")
    exit(1)

# Load environment variables
load_dotenv(dotenv_path="../.env")

url = os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

if not url or not key:
    print("Error: NEXT_PUBLIC_SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY not found in .env")
    exit(1)

supabase: Client = create_client(url, key)

def generate_aqi_cells(num_cells=500):
    cells = []
    # Bounding box for India
    lat_min, lat_max = 8.0, 37.5
    lon_min, lon_max = 68.0, 97.5

    now = datetime.now(timezone.utc).isoformat()

    categories = ['Good', 'Satisfactory', 'Moderate', 'Poor', 'Very Poor', 'Severe']

    for _ in range(num_cells):
        pm25 = random.uniform(10.0, 300.0)
        
        # Calculate AQI roughly
        if pm25 <= 30:
            aqi = int((pm25/30)*50)
            cat = 'Good'
        elif pm25 <= 60:
            aqi = int(51 + ((pm25-30)/30)*49)
            cat = 'Satisfactory'
        elif pm25 <= 90:
            aqi = int(101 + ((pm25-60)/30)*99)
            cat = 'Moderate'
        elif pm25 <= 120:
            aqi = int(201 + ((pm25-90)/30)*99)
            cat = 'Poor'
        elif pm25 <= 250:
            aqi = int(301 + ((pm25-120)/130)*99)
            cat = 'Very Poor'
        else:
            aqi = int(min(500, 401 + ((pm25-250)/130)*99))
            cat = 'Severe'

        cells.append({
            "timestamp": now,
            "latitude": random.uniform(lat_min, lat_max),
            "longitude": random.uniform(lon_min, lon_max),
            "pm25_predicted": round(pm25, 2),
            "pm25_uncertainty": round(random.uniform(1.0, 15.0), 2),
            "aqi": aqi,
            "aqi_category": cat,
            "model_name": "Attention-BiLSTM",
            "model_version": "1.0.0",
            "confidence": random.choice(["High", "Moderate", "Low"]),
            "data_mode": "Demo",
            "scientific_disclaimer": "AI-generated demo data based on satellite proxies."
        })
    return cells

def generate_hcho_hotspots(num_hotspots=20):
    hotspots = []
    lat_min, lat_max = 8.0, 37.5
    lon_min, lon_max = 68.0, 97.5
    today = datetime.now(timezone.utc).date().isoformat()

    states = ["Punjab", "Haryana", "Delhi", "Uttar Pradesh", "Maharashtra", "Tamil Nadu", "Odisha"]

    for _ in range(num_hotspots):
        mean_hcho = random.uniform(0.0001, 0.0005)
        hotspots.append({
            "date": today,
            "centroid_lat": random.uniform(lat_min, lat_max),
            "centroid_lon": random.uniform(lon_min, lon_max),
            "mean_hcho": mean_hcho,
            "max_hcho": mean_hcho * random.uniform(1.1, 1.5),
            "hcho_anomaly": round(random.uniform(2.0, 6.0), 2),
            "cluster_size": random.randint(3, 50),
            "state": random.choice(states),
            "nearby_fire_count": random.randint(0, 150),
            "nearby_fire_frp_mean": random.uniform(10.0, 200.0),
            "fire_association": random.choice(["Strong", "Moderate", "Weak", "None"]),
            "fire_association_confidence": random.choice(["High", "Moderate", "Low"])
        })
    return hotspots

def push_data():
    print("Clearing existing data...")
    # Clear existing demo data
    try:
        # Note: Delete without filters deletes all rows, but supabase-py requires an eq filter or something usually.
        # We'll delete where data_mode = 'Demo'
        supabase.table("aqi_cells").delete().eq("data_mode", "Demo").execute()
        # For hotspots, delete by today's date
        today = datetime.now(timezone.utc).date().isoformat()
        supabase.table("hcho_hotspots").delete().eq("date", today).execute()
        supabase.table("overview_stats").delete().eq("date", today).execute()
    except Exception as e:
        print(f"Warning on clear: {e}")

    print("Generating new demo data...")
    cells = generate_aqi_cells(800)
    hotspots = generate_hcho_hotspots(35)
    
    # Overview stats
    avg_pm25 = sum(c['pm25_predicted'] for c in cells) / len(cells)
    avg_aqi = sum(c['aqi'] for c in cells) / len(cells)
    max_aqi = max(c['aqi'] for c in cells)
    min_aqi = min(c['aqi'] for c in cells)

    overview = {
        "date": datetime.now(timezone.utc).date().isoformat(),
        "total_aqi_cells": len(cells),
        "national_avg_pm25": round(avg_pm25, 2),
        "national_avg_aqi": round(avg_aqi, 2),
        "max_aqi": max_aqi,
        "min_aqi": min_aqi,
        "hotspot_count": len(hotspots),
        "total_fires": sum(h['nearby_fire_count'] for h in hotspots),
        "demo_mode": True,
        "data_sources_healthy": 5,
        "data_sources_total": 5
    }

    print("Pushing AQI cells...")
    # Supabase allows max 1000 rows per insert usually, we have 800
    res = supabase.table("aqi_cells").insert(cells).execute()
    print(f"Inserted {len(res.data)} AQI cells.")

    print("Pushing HCHO hotspots...")
    res = supabase.table("hcho_hotspots").insert(hotspots).execute()
    print(f"Inserted {len(res.data)} hotspots.")

    print("Pushing Overview stats...")
    res = supabase.table("overview_stats").insert(overview).execute()
    print(f"Inserted overview stats.")

if __name__ == "__main__":
    push_data()
    print("Done! Data successfully pushed to Supabase.")
