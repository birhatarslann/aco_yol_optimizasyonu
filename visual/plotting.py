# visual/plotting.py
# Rota haritasi (folium) ve yakinsama grafigi (matplotlib)
import folium
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def route_map(locations, path):
    """En kisa rotayi folium haritasi uzerine cizer."""
    merkez = [sum(l["lat"] for l in locations) / len(locations),
              sum(l["lng"] for l in locations) / len(locations)]
    m = folium.Map(location=merkez, zoom_start=13, tiles="OpenStreetMap")

    # noktalar
    for sira, idx in enumerate(path[:-1]):
        loc = locations[idx]
        if idx == 0:
            folium.Marker([loc["lat"], loc["lng"]], tooltip=loc["isim"],
                          popup=loc.get("google_adres", loc["adres"]),
                          icon=folium.Icon(color="red", icon="home")).add_to(m)
        else:
            folium.Marker(
                [loc["lat"], loc["lng"]],
                tooltip=f"{sira}. durak: {loc['isim']}",
                popup=loc.get("google_adres", loc["adres"]),
                icon=folium.DivIcon(html=f"""<div style="background:#1f77b4;color:white;border-radius:50%;
                    width:24px;height:24px;text-align:center;line-height:24px;font-weight:bold;
                    font-size:12px;border:2px solid white;">{sira}</div>"""),
            ).add_to(m)

    # rota cizgisi
    cizgi = [[locations[i]["lat"], locations[i]["lng"]] for i in path]
    folium.PolyLine(cizgi, color="#d62728", weight=4, opacity=0.8).add_to(m)
    return m


def convergence_plot(history, iter_best=None, save_path=None):
    """Iterasyonlara gore en kisa mesafe grafigi."""
    fig, ax = plt.subplots(figsize=(8, 4))
    if iter_best is not None:
        ax.plot(range(1, len(iter_best) + 1), iter_best, color="#aaaaaa", linewidth=1,
                label="İterasyondaki en iyi")
    ax.plot(range(1, len(history) + 1), history, color="#d62728", linewidth=2,
            label="Şimdiye kadarki en iyi")
    ax.set_xlabel("İterasyon")
    ax.set_ylabel("Toplam mesafe (km)")
    ax.set_title("ACO Yakınsama Grafiği")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150)
    return fig


def route_plot(locations, path, save_path=None):
    """Harita olmadan, koordinat duzleminde rota (notebook / figure klasoru icin)."""
    fig, ax = plt.subplots(figsize=(7, 6))
    xs = [locations[i]["lng"] for i in path]
    ys = [locations[i]["lat"] for i in path]
    ax.plot(xs, ys, "-o", color="#1f77b4", markersize=5)
    ax.scatter(locations[0]["lng"], locations[0]["lat"], c="red", s=120, zorder=5, label="Depo")
    for sira, idx in enumerate(path[:-1]):
        if idx != 0:
            ax.annotate(str(sira), (locations[idx]["lng"], locations[idx]["lat"]),
                        textcoords="offset points", xytext=(4, 4), fontsize=8)
    ax.set_xlabel("Boylam")
    ax.set_ylabel("Enlem")
    ax.set_title("En Kısa Rota (Muratpaşa)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150)
    return fig
