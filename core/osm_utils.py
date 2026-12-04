# core/osm_utils.py
# Google API anahtari olmadiginda OpenStreetMap tabanli ucretsiz servisler:
#   - Nominatim: adres -> koordinat
#   - OSRM: noktalar arasi gercek yol (driving) mesafe ve sure matrisi
# Ikisi de anahtar istemiyor ama demo sunucular, cok sik istek atmamak lazim.
# Sonuclar cache klasorune kaydediliyor, bir kere cekilince tekrar istek atilmiyor.
import time

import numpy as np
import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OSRM_URL = "https://router.project-osrm.org/table/v1/driving/"

# Nominatim kurallari geregi uygulamanin adini User-Agent olarak gondermek gerekiyor
HEADERS = {"User-Agent": "aco-kargo-rotasi-odev/1.0"}

# Muratpasa civari (sol, ust, sag, alt) -> yanlis sehirde sonuc gelmesin diye
VIEWBOX = "30.60,36.95,30.85,36.82"


def _nominatim_ara(sorgu):
    params = {"q": sorgu, "format": "json", "limit": 1, "countrycodes": "tr",
              "viewbox": VIEWBOX, "bounded": 1}
    r = requests.get(NOMINATIM_URL, params=params, headers=HEADERS, timeout=15)
    r.raise_for_status()
    sonuc = r.json()
    time.sleep(1.1)  # Nominatim saniyede en fazla 1 istek istiyor
    return sonuc[0] if sonuc else None


def nominatim_geocode(locations):
    """Adresleri OpenStreetMap Nominatim ile koordinata cevirir.
    Bulamazsa dosyadaki yaklasik koordinat kalir. Donus: (liste, bulunan_sayisi)"""
    result = []
    bulunan = 0
    for loc in locations:
        yeni = dict(loc)
        # once tam adres, bulamazsa "Mahallesi" kelimesi olmadan dene
        sorgular = [loc["adres"], loc["adres"].replace(" Mahallesi", "")]
        for sorgu in sorgular:
            try:
                s = _nominatim_ara(sorgu)
            except Exception as e:
                # servise hic ulasilamiyorsa her adres icin bekleyip durmasin, direkt hata versin
                raise RuntimeError(f"Nominatim'e ulasilamadi: {e}")
            if s:
                yeni["lat"], yeni["lng"] = float(s["lat"]), float(s["lon"])
                yeni["google_adres"] = s.get("display_name", loc["adres"])  # arayuzde adres olarak gorunuyor
                bulunan += 1
                break
        else:
            print("OSM'de bulunamadi, yaklasik koordinat kullaniliyor:", loc["isim"])
        result.append(yeni)
    return result, bulunan


def osrm_matrix(locations):
    """OSRM table servisi ile yol mesafesi (km) ve sure (dk) matrisi."""
    # OSRM koordinatlari "boylam,enlem" sirasiyla istiyor
    koordinatlar = ";".join(f"{l['lng']},{l['lat']}" for l in locations)
    r = requests.get(OSRM_URL + koordinatlar, params={"annotations": "distance,duration"},
                     headers=HEADERS, timeout=30)
    data = r.json()
    if data.get("code") != "Ok":
        raise RuntimeError(f"OSRM: {data.get('code')} {data.get('message', '')}")

    dist = np.array(data["distances"], dtype=float) / 1000.0   # metre -> km
    dur = np.array(data["durations"], dtype=float) / 60.0      # saniye -> dk
    # yol bulunamayan yerler None geliyor -> nan oluyor, onlari sonsuz yapiyorum
    dist[np.isnan(dist)] = np.inf
    dur[np.isnan(dur)] = np.inf
    return dist, dur
