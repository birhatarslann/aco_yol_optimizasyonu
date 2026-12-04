# core/haversine.py
# Iki koordinat arasindaki kus ucusu mesafe (km).
# Derste yaptigimiz ornekteki formul, Google API calismazsa yedek olarak kullaniyorum.
import math


def haversine(lat1, lng1, lat2, lng2):
    R = 6371.0  # dunya yaricapi km
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lng2 - lng1)

    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c
