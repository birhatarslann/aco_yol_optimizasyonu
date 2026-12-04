# data/coordinates.py
# Senaryo 4: Antalya Muratpasa'daki kargo firmasi her gun 20 magazaya ugruyor.
# Ilk eleman kargo subesi (depo), rota buradan baslayip buraya donuyor.
#
# "adres" alanlari Google Geocoding API'ye gonderiliyor ve gercek koordinatlar oradan aliniyor.
# "lat"/"lng" alanlari ise API anahtari olmadan da uygulama calissin diye yazdigim
# yaklasik koordinatlar (haritadan bakarak). API calisinca bunlarin yerine API sonucu kullaniliyor.

DEPOT = {
    "isim": "Kargo Şubesi (Depo)",
    "adres": "Doğuyaka Mahallesi, Muratpaşa, Antalya",
    "lat": 36.9050, "lng": 30.7330,
}

STORES = [
    {"isim": "Mağaza 1 - Kaleiçi",        "adres": "Barbaros Mahallesi, Kaleiçi, Muratpaşa, Antalya", "lat": 36.8841, "lng": 30.7056},
    {"isim": "Mağaza 2 - MarkAntalya",    "adres": "MarkAntalya AVM, Tahılpazarı Mahallesi, Muratpaşa, Antalya", "lat": 36.8927, "lng": 30.7037},
    {"isim": "Mağaza 3 - Işıklar",        "adres": "Işıklar Caddesi, Muratpaşa, Antalya", "lat": 36.8835, "lng": 30.7120},
    {"isim": "Mağaza 4 - Şirinyalı",      "adres": "Şirinyalı Mahallesi, Muratpaşa, Antalya", "lat": 36.8580, "lng": 30.7520},
    {"isim": "Mağaza 5 - TerraCity",      "adres": "TerraCity AVM, Fener Mahallesi, Muratpaşa, Antalya", "lat": 36.8530, "lng": 30.7590},
    {"isim": "Mağaza 6 - Güzeloba",       "adres": "Güzeloba Mahallesi, Muratpaşa, Antalya", "lat": 36.8640, "lng": 30.7850},
    {"isim": "Mağaza 7 - Yeşilbahçe",     "adres": "Yeşilbahçe Mahallesi, Muratpaşa, Antalya", "lat": 36.8780, "lng": 30.7330},
    {"isim": "Mağaza 8 - Çağlayan",       "adres": "Çağlayan Mahallesi, Muratpaşa, Antalya", "lat": 36.8800, "lng": 30.7650},
    {"isim": "Mağaza 9 - Kızıltoprak",    "adres": "Kızıltoprak Mahallesi, Muratpaşa, Antalya", "lat": 36.8960, "lng": 30.7200},
    {"isim": "Mağaza 10 - Meltem",        "adres": "Meltem Mahallesi, Muratpaşa, Antalya", "lat": 36.8870, "lng": 30.6650},
    {"isim": "Mağaza 11 - Etiler",        "adres": "Etiler Mahallesi, Muratpaşa, Antalya", "lat": 36.8880, "lng": 30.7320},
    {"isim": "Mağaza 12 - Memurevleri",   "adres": "Memurevleri Mahallesi, Muratpaşa, Antalya", "lat": 36.8880, "lng": 30.7230},
    {"isim": "Mağaza 13 - Ermenek",       "adres": "Ermenek Mahallesi, Muratpaşa, Antalya", "lat": 36.8960, "lng": 30.7400},
    {"isim": "Mağaza 14 - Demircikara",   "adres": "Demircikara Mahallesi, Muratpaşa, Antalya", "lat": 36.8980, "lng": 30.6800},
    {"isim": "Mağaza 15 - Bahçelievler",  "adres": "Bahçelievler Mahallesi, Muratpaşa, Antalya", "lat": 36.8870, "lng": 30.6880},
    {"isim": "Mağaza 16 - Kışla",         "adres": "Kışla Mahallesi, Muratpaşa, Antalya", "lat": 36.8730, "lng": 30.7230},
    {"isim": "Mağaza 17 - Yenigün",       "adres": "Yenigün Mahallesi, Muratpaşa, Antalya", "lat": 36.9040, "lng": 30.7450},
    {"isim": "Mağaza 18 - Altındağ",      "adres": "Altındağ Mahallesi, Muratpaşa, Antalya", "lat": 36.9020, "lng": 30.6960},
    {"isim": "Mağaza 19 - Konuksever",    "adres": "Konuksever Mahallesi, Muratpaşa, Antalya", "lat": 36.9030, "lng": 30.7220},
    {"isim": "Mağaza 20 - Lara Caddesi",  "adres": "Lara Caddesi, Muratpaşa, Antalya", "lat": 36.8650, "lng": 30.7420},
]


def get_locations():
    """Depo + magazalar tek liste halinde (depo hep 0. indekste)."""
    return [DEPOT] + STORES
