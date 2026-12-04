# run_aco.py
# Arayuz olmadan terminalden hizlica denemek icin: python run_aco.py
# figure/ klasorune rota.png ve convergence.png kaydeder.
import os

import config
from core.ant_algorithm import AntColony
from core.matrix_utils import build_distance_matrix, geocode_locations, get_api_key
from data.coordinates import get_locations
from visual.plotting import convergence_plot, route_plot

if __name__ == "__main__":
    api_key = get_api_key()
    locations = get_locations()
    if api_key:
        locations, _ = geocode_locations(locations, api_key, config.COORD_CACHE)
    dist, dur, kaynak = build_distance_matrix(locations, api_key, config.ROAD_FACTOR, config.DISTANCE_CACHE)
    print("Mesafe kaynagi:", kaynak)

    aco = AntColony(dist, n_ants=config.ANT_COUNT, n_iterations=config.ITERATIONS, alpha=config.ALPHA,
                    beta=config.BETA, evaporation=config.EVAPORATION, q=config.Q)
    path, length = aco.run()

    print(f"En kisa tur: {length:.2f} km")
    for k, i in enumerate(path):
        print(f"{k:2d}. {locations[i]['isim']}")

    os.makedirs("figure", exist_ok=True)
    route_plot(locations, path, "figure/rota.png")
    convergence_plot(aco.history, aco.iter_best, "figure/convergence.png")
    print("Grafikler figure/ klasorune kaydedildi.")
