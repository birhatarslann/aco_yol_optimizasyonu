# core/matrix_utils.py
# Google Maps API ile:
#   1) adreslerden koordinat alma (Geocoding API)
#   2) noktalar arasi yol mesafesi matrisi (Distance Matrix API, driving)
# googlemaps kutuphanesi yerine direkt requests ile API'ye istek atiyorum.
import json
import os

import numpy as np
import requests

from core.haversine import haversine

GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
DISTANCE_URL = "https://maps.googleapis.com/maps/api/distancematrix/json"


def get_api_key():
    """API anahtarini once .env'den sonra streamlit secrets'tan okur. Yoksa None."""
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    key = os.getenv("GOOGLE_MAPS_API_KEY")
    if key:
        return key
    try:
        import streamlit as st
        return st.secrets["GOOGLE_MAPS_API_KEY"]
    except Exception:
        return None


def _load_cache(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def _save_cache(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def geocode_locations(locations, api_key, cache_path=None):
    """Her lokasyonun adresini Geocoding API'ye gonderip lat/lng gunceller.
    Basarisiz olursa dosyadaki yaklasik koordinat kalir."""
    if cache_path:
        cache = _load_cache(cache_path)
        if cache and len(cache) == len(locations):
            return cache, "cache"

    result = []
    for loc in locations:
        yeni = dict(loc)
        params = {"address": loc["adres"], "key": api_key, "region": "tr", "language": "tr"}
        r = requests.get(GEOCODE_URL, params=params, timeout=10).json()
        if r.get("status") == "OK":
            konum = r["results"][0]["geometry"]["location"]
            yeni["lat"], yeni["lng"] = konum["lat"], konum["lng"]
            yeni["google_adres"] = r["results"][0]["formatted_address"]
        else:
            print("Geocode olmadi:", loc["isim"], r.get("status"))
        result.append(yeni)

    if cache_path:
        _save_cache(cache_path, result)
    return result, "google"


def google_distance_matrix(locations, api_key):
    """Distance Matrix API ile yol mesafesi (km) ve sure (dk) matrisleri.
    API bir istekte en fazla 100 eleman veriyor, o yuzden satir satir parcalayarak istiyorum."""
    n = len(locations)
    dist = np.zeros((n, n))
    dur = np.zeros((n, n))
    coords = [f"{l['lat']},{l['lng']}" for l in locations]

    satir_sayisi = max(1, 100 // n)  # bir istekte kac origin gonderilecek
    for start in range(0, n, satir_sayisi):
        origins = coords[start:start + satir_sayisi]
        params = {
            "origins": "|".join(origins),
            "destinations": "|".join(coords),
            "mode": "driving",
            "units": "metric",
            "key": api_key,
        }
        r = requests.get(DISTANCE_URL, params=params, timeout=20).json()
        if r.get("status") != "OK":
            raise RuntimeError("Distance Matrix hatasi: " + str(r.get("status")) + " " + str(r.get("error_message", "")))

        for i, row in enumerate(r["rows"]):
            for j, el in enumerate(row["elements"]):
                if el.get("status") == "OK":
                    dist[start + i][j] = el["distance"]["value"] / 1000.0   # metre -> km
                    dur[start + i][j] = el["duration"]["value"] / 60.0      # saniye -> dk
                else:
                    dist[start + i][j] = np.inf
                    dur[start + i][j] = np.inf
    return dist, dur


def haversine_matrix(locations, road_factor=1.0):
    """API yoksa kus ucusu * katsayi ile yaklasik matris."""
    n = len(locations)
    dist = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i != j:
                dist[i][j] = haversine(locations[i]["lat"], locations[i]["lng"],
                                       locations[j]["lat"], locations[j]["lng"]) * road_factor
    # sehir icinde ortalama 30 km/sa kabul edip sureyi kabaca hesapliyorum
    dur = dist / 30.0 * 60.0
    return dist, dur


def build_distance_matrix(locations, api_key=None, road_factor=1.3, cache_path=None):
    """Ana fonksiyon. Donus: (mesafe_matrisi, sure_matrisi, kaynak)
    kaynak: 'google', 'cache' ya da 'haversine'"""
    if api_key:
        if cache_path:
            cache = _load_cache(cache_path)
            if cache and len(cache["dist"]) == len(locations):
                return np.array(cache["dist"]), np.array(cache["dur"]), "cache"
        try:
            dist, dur = google_distance_matrix(locations, api_key)
            if cache_path:
                _save_cache(cache_path, {"dist": dist.tolist(), "dur": dur.tolist()})
            return dist, dur, "google"
        except Exception as e:
            print("Google API calismadi, haversine kullaniliyor:", e)

    dist, dur = haversine_matrix(locations, road_factor)
    return dist, dur, "haversine"
