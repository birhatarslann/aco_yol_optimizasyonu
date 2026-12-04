# config.py
# ACO parametrelerinin varsayilan degerleri burada.
# Streamlit arayuzunden de degistirilebiliyor ama kodda degistirmek isteyen buradan degistirebilir.

ANT_COUNT = 30          # karinca sayisi
ITERATIONS = 150        # iterasyon sayisi
ALPHA = 1.0             # feromonun etkisi (alfa)
BETA = 2.0              # mesafenin etkisi (beta) -> 1/mesafe
EVAPORATION = 0.1       # buharlasma orani (rho), denemelerde 0.1 daha iyi sonuc verdi
Q = 100.0               # karincanin biraktigi feromon miktari sabiti
INITIAL_PHEROMONE = 1.0 # baslangic feromonu

# Google API yoksa kus ucusu mesafe yol mesafesine yaklassin diye carpan
# (sehir ici yollar duz gitmedigi icin ~1.3 civari kullaniliyor)
ROAD_FACTOR = 1.3

# Mesafe matrisi her seferinde API'den cekilmesin diye buraya kaydediliyor
DISTANCE_CACHE = "data/cache/distance_matrix.json"
COORD_CACHE = "data/cache/coordinates.json"
OSM_COORD_CACHE = "data/cache/osm_coordinates.json"  # OpenStreetMap (Nominatim) koordinatlari
