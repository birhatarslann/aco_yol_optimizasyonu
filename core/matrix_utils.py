# core/matrix_utils.py
# Google Maps API ile:
#   1) adreslerden koordinat alma (Geocoding API)
#   2) noktalar arasi yol mesafesi matrisi (driving)
#      - once yeni Routes API (computeRouteMatrix) deneniyor
#      - olmazsa eski Distance Matrix API deneniyor
#        (Google, Distance Matrix API'yi 2025'te "legacy" yapti, yeni projelerde acilamiyor)
# googlemaps kutuphanesi yerine direkt requests ile API'ye istek atiyorum.
import json
import os

import numpy as np
import requests

from core.haversine import haversine
from core.osm_utils import osrm_matrix

GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
DISTANCE_URL = "https://maps.googleapis.com/maps/api/distancematrix/json"
ROUTES_URL = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"

# arayuzde gostermek icin en son alinan API hatalari
HATALAR = []


def get_api_key():
    """API anahtarini once .env'den sonra streamlit secrets'tan okur. Yoksa None."""
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    key = os.getenv("GOOGLE_MAPS_API_KEY")
    if key:
        return key.strip().strip('"').strip("'")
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
    basarili = 0
    for loc in locations:
        yeni = dict(loc)
        params = {"address": loc["adres"], "key": api_key, "region": "tr", "language": "tr"}
        r = requests.get(GEOCODE_URL, params=params, timeout=10).json()
        if r.get("status") == "OK":
            konum = r["results"][0]["geometry"]["location"]
            yeni["lat"], yeni["lng"] = konum["lat"], konum["lng"]
            yeni["google_adres"] = r["results"][0]["formatted_address"]
            basarili += 1
        else:
            hata = f"Geocoding: {r.get('status')} {r.get('error_message', '')}"
            print("Geocode olmadi:", loc["isim"], hata)
            if hata not in HATALAR:
                HATALAR.append(hata)
        result.append(yeni)

    if basarili == 0:
        return result, "dosya (geocoding başarısız)"
    # sadece hepsi basariliysa kaydet, yoksa bir dahakine tekrar denensin
    if cache_path and basarili == len(locations):
        _save_cache(cache_path, result)
    return result, "google"


def routes_api_matrix(locations, api_key):
    """Yeni Routes API (computeRouteMatrix) ile mesafe (km) ve sure (dk) matrisi.
    21x21 = 441 eleman, tek istekte sinir 625 oldugu icin tek seferde istenebiliyor."""
    n = len(locations)
    dist = np.full((n, n), np.inf)
    dur = np.full((n, n), np.inf)
    np.fill_diagonal(dist, 0)
    np.fill_diagonal(dur, 0)

    noktalar = [{"waypoint": {"location": {"latLng": {"latitude": l["lat"], "longitude": l["lng"]}}}}
                for l in locations]
    body = {"origins": noktalar, "destinations": noktalar, "travelMode": "DRIVE"}
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "originIndex,destinationIndex,distanceMeters,duration,condition",
    }
    r = requests.post(ROUTES_URL, json=body, headers=headers, timeout=30)
    data = r.json()
    if r.status_code != 200:
        if isinstance(data, list) and data:  # hata bazen liste icinde geliyor
            data = data[0]
        hata = data.get("error", {}) if isinstance(data, dict) else {}
        raise RuntimeError(f"Routes API: {hata.get('status', r.status_code)} {hata.get('message', '')}")

    for el in data:
        i, j = el.get("originIndex", 0), el.get("destinationIndex", 0)
        if i == j:
            continue
        if el.get("condition") == "ROUTE_EXISTS":
            dist[i][j] = el.get("distanceMeters", 0) / 1000.0
            dur[i][j] = float(el.get("duration", "0s").rstrip("s")) / 60.0
    return dist, dur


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
            raise RuntimeError("Distance Matrix API: " + str(r.get("status")) + " " + str(r.get("error_message", "")))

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
    Sira: Google (anahtar varsa) -> OpenStreetMap (OSRM) -> kus ucusu (haversine)"""
    if cache_path:
        cache = _load_cache(cache_path)
        eski_kaynak = cache.get("kaynak", "") if cache else ""
        # anahtar varsa ama cache google'dan degilse cache'i kullanma, google'i dene
        if cache and len(cache["dist"]) == len(locations) and not (api_key and not eski_kaynak.startswith("google")):
            return np.array(cache["dist"]), np.array(cache["dur"]), cache.get("kaynak", "cache") + " (cache)"

    denemeler = []
    if api_key:
        # once yeni Routes API, olmazsa eski Distance Matrix API
        denemeler.append(("google Routes API", lambda: routes_api_matrix(locations, api_key)))
        denemeler.append(("google Distance Matrix API", lambda: google_distance_matrix(locations, api_key)))
    denemeler.append(("OpenStreetMap (OSRM)", lambda: osrm_matrix(locations)))

    for isim, fonk in denemeler:
        try:
            dist, dur = fonk()
            if cache_path:
                _save_cache(cache_path, {"kaynak": isim, "dist": dist.tolist(), "dur": dur.tolist()})
            return dist, dur, isim
        except Exception as e:
            print(isim, "calismadi:", e)
            HATALAR.append(f"{isim}: {e}")

    print("Hicbir servis calismadi, haversine kullaniliyor")
    dist, dur = haversine_matrix(locations, road_factor)
    return dist, dur, "haversine"
