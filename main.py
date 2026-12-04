# main.py
# Streamlit arayuzu - Senaryo 4: Antalya Muratpasa kargo dagitim rotasi (ACO)
# Calistirmak icin:  streamlit run main.py
import os

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import config
from core.ant_algorithm import AntColony
from core import matrix_utils
from core.matrix_utils import build_distance_matrix, geocode_locations, get_api_key
from core.osm_utils import nominatim_geocode
from data.coordinates import get_locations
from visual.plotting import convergence_plot, route_map

st.set_page_config(page_title="ACO Kargo Rotası - Muratpaşa", page_icon="🐜", layout="wide")

st.title("🐜 Karınca Kolonisi ile Kargo Rotası")
st.caption("Senaryo 4 · Antalya Muratpaşa'daki kargo şubesinden çıkıp 20 mağazaya uğrayan ve "
           "şubeye geri dönen en kısa rota")


# ---------------- veriyi hazirla ----------------
@st.cache_data(show_spinner="Koordinatlar ve mesafe matrisi hazırlanıyor (ilk açılışta ~30 sn sürebilir)...")
def veriyi_yukle(api_key):
    matrix_utils.HATALAR.clear()
    locations = get_locations()
    coord_kaynak = "dosya (yaklaşık)"
    if api_key:
        try:
            locations, coord_kaynak = geocode_locations(locations, api_key, config.COORD_CACHE)
        except Exception as e:
            matrix_utils.HATALAR.append(f"Geocoding: {e}")

    # google'dan koordinat gelmediyse OpenStreetMap (Nominatim) ile dene
    if coord_kaynak not in ("google", "cache"):
        cache = matrix_utils._load_cache(config.OSM_COORD_CACHE)
        if cache and len(cache) == len(locations):
            locations, coord_kaynak = cache, "OpenStreetMap (cache)"
        else:
            try:
                osm_locs, bulunan = nominatim_geocode(locations)
                if bulunan > 0:
                    locations = osm_locs
                    coord_kaynak = f"OpenStreetMap ({bulunan}/{len(locations)} adres bulundu)"
                    matrix_utils._save_cache(config.OSM_COORD_CACHE, locations)
            except Exception as e:
                matrix_utils.HATALAR.append(f"Nominatim: {e}")

    dist, dur, kaynak = build_distance_matrix(locations, api_key, config.ROAD_FACTOR,
                                              config.DISTANCE_CACHE)
    return locations, dist, dur, coord_kaynak, kaynak, list(matrix_utils.HATALAR)


api_key = get_api_key()
locations, dist, dur, coord_kaynak, mesafe_kaynak, hatalar = veriyi_yukle(api_key)

if st.sidebar.button("🔄 Verileri yeniden yükle (cache temizle)"):
    st.cache_data.clear()
    for f in [config.DISTANCE_CACHE, config.COORD_CACHE, config.OSM_COORD_CACHE]:
        if os.path.exists(f):
            os.remove(f)
    (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()

if mesafe_kaynak == "haversine":
    st.error("Ne Google ne de OpenStreetMap'ten mesafe alınamadı, mesafeler kuş uçuşu × "
             f"{config.ROAD_FACTOR} ile yaklaşık hesaplandı. İnternet bağlantısını kontrol edin.")
    with st.expander("Servislerden gelen hata mesajları"):
        for h in hatalar:
            st.code(h)
elif "OpenStreetMap" in mesafe_kaynak:
    st.info(f"Yol mesafeleri OpenStreetMap (OSRM) servisinden alındı. Google Maps API anahtarı "
            f"eklenince Google mesafeleri kullanılır. (koordinat kaynağı: {coord_kaynak})")
    if api_key and hatalar:
        with st.expander("Google'dan gelen hata mesajları"):
            for h in hatalar:
                st.code(h)
else:
    st.success(f"Yol mesafeleri Google'dan alındı (kaynak: {mesafe_kaynak}).")


# ---------------- yan menu: parametreler ----------------
st.sidebar.header("⚙️ ACO Parametreleri")
n_ants = st.sidebar.slider("Karınca sayısı", 5, 100, config.ANT_COUNT, step=5)
n_iter = st.sidebar.slider("İterasyon sayısı", 10, 500, config.ITERATIONS, step=10)
alpha = st.sidebar.slider("α (feromon etkisi)", 0.0, 5.0, config.ALPHA, step=0.1)
beta = st.sidebar.slider("β (mesafe etkisi)", 0.0, 10.0, config.BETA, step=0.5)
rho = st.sidebar.slider("Buharlaşma oranı (ρ)", 0.05, 0.95, config.EVAPORATION, step=0.05)
q = st.sidebar.number_input("Q (feromon sabiti)", 1.0, 1000.0, config.Q, step=10.0)
optimize = st.sidebar.radio("Neye göre optimize edilsin?", ["Mesafe (km)", "Süre (dk)"])
seed_kullan = st.sidebar.checkbox("Sabit seed (tekrarlanabilir sonuç)", value=False)
seed = st.sidebar.number_input("Seed", 0, 9999, 42) if seed_kullan else None

baslat = st.sidebar.button("🚀 Algoritmayı Başlat", type="primary")


# ---------------- lokasyonlar ----------------
with st.expander(f"📍 Lokasyonlar ({len(locations)} nokta, koordinat kaynağı: {coord_kaynak})"):
    df = pd.DataFrame([{"Nokta": l["isim"], "Adres": l.get("google_adres", l["adres"]),
                        "Enlem": round(l["lat"], 5), "Boylam": round(l["lng"], 5)} for l in locations])
    st.dataframe(df, hide_index=True)

with st.expander("📏 Mesafe matrisi (km)"):
    isimler = [l["isim"].split(" - ")[-1] for l in locations]
    st.dataframe(pd.DataFrame(dist, index=isimler, columns=isimler).round(2))


# ---------------- algoritma ----------------
if baslat:
    matris = dist if optimize.startswith("Mesafe") else dur
    colony = AntColony(matris, n_ants=n_ants, n_iterations=n_iter, alpha=alpha, beta=beta,
                       evaporation=rho, q=q, initial_pheromone=config.INITIAL_PHEROMONE, seed=seed)

    bar = st.progress(0, text="Karıncalar yola çıktı...")

    def guncelle(it, toplam, en_iyi):
        bar.progress(it / toplam, text=f"İterasyon {it}/{toplam} · en iyi: {en_iyi:.2f}")

    path, length = colony.run(callback=guncelle)
    bar.empty()

    # sonuclari sakla ki slider oynayinca kaybolmasin
    st.session_state["sonuc"] = {
        "path": path, "history": colony.history, "iter_best": colony.iter_best,
        "km": sum(dist[path[i]][path[i + 1]] for i in range(len(path) - 1)),
        "dk": sum(dur[path[i]][path[i + 1]] for i in range(len(path) - 1)),
        "birim": "km" if optimize.startswith("Mesafe") else "dk",
    }

if "sonuc" in st.session_state:
    s = st.session_state["sonuc"]
    path = s["path"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Toplam mesafe", f"{s['km']:.2f} km")
    c2.metric("Tahmini süre", f"{s['dk']:.0f} dk")
    c3.metric("Durak sayısı", f"{len(path) - 2} mağaza")

    sol, sag = st.columns([3, 2])
    with sol:
        st.subheader("🗺️ En kısa rota")
        st_folium(route_map(locations, path), height=520, use_container_width=True, returned_objects=[])
    with sag:
        st.subheader("📉 İterasyonlara göre en kısa mesafe")
        os.makedirs("figure", exist_ok=True)
        fig = convergence_plot(s["history"], s["iter_best"], save_path="figure/convergence.png")
        fig.axes[0].set_ylabel(f"Toplam ({s['birim']})")
        st.pyplot(fig)

        st.subheader("🧭 Rota sırası")
        sira = [{"Sıra": k, "Nokta": locations[i]["isim"],
                 "Önceki noktadan (km)": round(dist[path[k - 1]][i], 2) if k > 0 else 0.0}
                for k, i in enumerate(path)]
        st.dataframe(pd.DataFrame(sira), hide_index=True, height=300)
else:
    st.info("👈 Soldan parametreleri seçip **Algoritmayı Başlat** butonuna basın.")
