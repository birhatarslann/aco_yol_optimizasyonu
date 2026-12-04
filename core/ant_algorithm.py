# core/ant_algorithm.py
# Karinca Kolonisi Algoritmasi (ACO) ile TSP cozumu.
# Depo (0. dugum) baslangic, tum magazalar gezilip tekrar depoya donuluyor.
import numpy as np


class AntColony:
    def __init__(self, dist_matrix, n_ants=30, n_iterations=150, alpha=1.0, beta=3.0,
                 evaporation=0.4, q=100.0, initial_pheromone=1.0, start=0, seed=None):
        self.dist = np.array(dist_matrix, dtype=float)
        self.n = len(self.dist)
        self.n_ants = n_ants
        self.n_iterations = n_iterations
        self.alpha = alpha
        self.beta = beta
        self.rho = evaporation
        self.q = q
        self.start = start
        self.rng = np.random.default_rng(seed)

        # feromon matrisi, baslangicta her yol esit
        self.pheromone = np.full((self.n, self.n), initial_pheromone)

        # sezgisel bilgi eta = 1/mesafe (kosegende 0'a bolme olmasin diye)
        with np.errstate(divide="ignore"):
            self.eta = 1.0 / self.dist
        self.eta[~np.isfinite(self.eta)] = 0.0

        self.best_path = None
        self.best_length = np.inf
        self.history = []        # her iterasyondaki en iyi (global) mesafe
        self.iter_best = []      # o iterasyonda bulunan en iyi mesafe

    def tour_length(self, path):
        return sum(self.dist[path[i]][path[i + 1]] for i in range(len(path) - 1))

    def _next_node(self, current, visited):
        # olasilik = feromon^alfa * eta^beta (gidilmemis sehirler icin)
        tau = self.pheromone[current] ** self.alpha
        eta = self.eta[current] ** self.beta
        prob = tau * eta
        prob[list(visited)] = 0.0

        toplam = prob.sum()
        if toplam == 0:  # hepsi 0 olursa rastgele sec
            kalan = [i for i in range(self.n) if i not in visited]
            return self.rng.choice(kalan)
        prob = prob / toplam
        return self.rng.choice(self.n, p=prob)  # rulet tekerlegi secimi

    def _build_tour(self):
        path = [self.start]
        visited = {self.start}
        while len(visited) < self.n:
            nxt = self._next_node(path[-1], visited)
            path.append(int(nxt))
            visited.add(int(nxt))
        path.append(self.start)  # depoya geri don
        return path

    def _update_pheromone(self, paths, lengths):
        # 1) buharlasma
        self.pheromone *= (1 - self.rho)
        # 2) her karinca gectigi yola Q/L kadar feromon birakir
        for path, L in zip(paths, lengths):
            delta = self.q / L
            for i in range(len(path) - 1):
                a, b = path[i], path[i + 1]
                # google mesafeleri tek yonlu (A->B ile B->A farkli olabilir)
                # o yuzden sadece gidilen yone feromon birakiyorum
                self.pheromone[a][b] += delta

    def run(self, callback=None):
        for it in range(self.n_iterations):
            paths = [self._build_tour() for _ in range(self.n_ants)]
            lengths = [self.tour_length(p) for p in paths]

            idx = int(np.argmin(lengths))
            if lengths[idx] < self.best_length:
                self.best_length = lengths[idx]
                self.best_path = paths[idx]

            self._update_pheromone(paths, lengths)
            self.iter_best.append(lengths[idx])
            self.history.append(self.best_length)

            if callback:  # streamlit progress bar icin
                callback(it + 1, self.n_iterations, self.best_length)

        return self.best_path, self.best_length
