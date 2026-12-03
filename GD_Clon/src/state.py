"""
state.py - Discretización del estado del entorno.

Convierte el estado en bruto [dx, w, h, y, vy] 
en una clave que el agente usa como índice de su tabla Q.

Dos modos intercambiables:
  - "bins":   intervalos simples.
  - "kmeans": clustering (k-means) sobre estados recogidos en partidas.

Uso:
    disc = Discretizer(mode="bins")
    clave = disc(estado_en_bruto)    # tupla de 5 enteros

    disc = Discretizer(mode="kmeans")
    disc.fit(datos, k=16)            # datos: array (N, 5)
    clave = disc(estado_en_bruto)    # entero entre 0 y k-1
"""
import os
import pickle

import numpy as np

# Construye ruta hacia la carpeta de resultados
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")

# Rangos reales del estado en bruto (LOG.md, sección 7)
DX_MAX = 800                # distancia horizontal máxima (FOV)
SIZE_RANGE = (20, 80)       # ancho y alto de los obstáculos
Y_MAX = 153                 # altura máxima de un salto
VY_RANGE = (-18, 18)        # rango de velocidad vertical


class Discretizer:
    def __init__(self, mode="bins", dx_bin=40, y_bin=20, vy_bin=6, scale=None):
        """
        mode:   "bins" o "kmeans".
        dx_bin, y_bin, vy_bin: tamaño de los "cajones" del modo "bins". 
        scale:  vector de 5 números por el que se divide cada variable antes de
                agrupar (modo "kmeans"). Por defecto no se reescala.
        """
        self.mode = mode
        self.dx_bin, self.y_bin, self.vy_bin = dx_bin, y_bin, vy_bin
        self.scale = None if scale is None else np.asarray(scale, dtype=float)
        # Centros de los clusters, comienza vacío
        self.centroids = None

    # ------------------------------------------------------------------ uso

    # Para usar el objeto como una función y redirigir al modo activo
    def __call__(self, raw):
        raw = np.asarray(raw, dtype=float)
        if self.mode == "bins":
            return self._bins(raw)
        if self.mode == "kmeans":
            return self._nearest(raw)
        # Error si se utiliza un modo inventado
        raise ValueError(f"Modo desconocido: {self.mode}")

    # Convierte los 5 valores continuos en una tupla de 5 enteros
    def _bins(self, raw):
        dx, w, h, y, vy = raw
        return (
            int(dx // self.dx_bin),
            int(round(w / 10)),
            int(round(h / 10)),
            int(y // self.y_bin),
            int(vy // self.vy_bin),
        )

    # Divide las variables entre el vector de escala si existe
    def _scaled(self, x):
        return x if self.scale is None else x / self.scale

    # Busca el centroide más cercano al estado actual y devuelve su índice 
    def _nearest(self, raw):
        # Si no se ha guardado ningún grupo todavía 
        if self.centroids is None:
            raise RuntimeError("Modo kmeans sin ajustar: llama antes a fit() o load().")
        d = np.linalg.norm(self.centroids - self._scaled(raw), axis=1)
        # Devuelve el índice del centroide más cercano al estado actual 
        return int(np.argmin(d))

    # -------------------------------------------------------------- k-means

    # Entrena k-means con una tabla de N filas y 5 columnas, buscando k grupos. devuelve las etiquetas
    def fit(self, data, k, seed=0, n_iter=100):
        x = self._scaled(np.asarray(data, dtype=float))
        rng = np.random.default_rng(seed)
        # Elige k filas al azar de los datos como centroides iniciales
        centroids = x[rng.choice(len(x), size=k, replace=False)].copy()
        # Array para ir apuntando las etiquetas
        labels = np.full(len(x), -1)
        for _ in range(n_iter):
            # Bucle iterativo de k-means 
            dist = np.linalg.norm(x[:, None, :] - centroids[None, :, :], axis=2)
            new_labels = dist.argmin(axis=1)
            if np.array_equal(new_labels, labels):
                break
            labels = new_labels
            for c in range(k):
                members = x[labels == c]
                # Nuevo centroide es el promedio. si un grupo se queda vacío, asigna un punto aleatorio
                centroids[c] = members.mean(axis=0) if len(members) else x[rng.integers(len(x))]
        self.centroids = centroids
        return labels

    # Calcula las trazas SW y SB para saber si el clustering es bueno
    def quality(self, data, labels):
        x = self._scaled(np.asarray(data, dtype=float))
        m = x.mean(axis=0)
        tr_sw = tr_sb = 0.0
        for c in np.unique(labels):
            members = x[labels == c]
            mc = members.mean(axis=0)
            tr_sw += ((members - mc) ** 2).sum()
            tr_sb += len(members) * ((mc - m) ** 2).sum()
        return tr_sw, tr_sb

    # ------------------------------------------------------- guardar/cargar

    # Crea la carpeta results si no existe y vuelca la memoria interna del objeto
    def save(self, name): 
        os.makedirs(RESULTS_DIR, exist_ok=True)
        with open(os.path.join(RESULTS_DIR, name), "wb") as f:
            pickle.dump(self.__dict__, f)

    # Carga un discretizador previamente guardado y restaura su estado interno
    def load(self, name):
        with open(os.path.join(RESULTS_DIR, name), "rb") as f:
            self.__dict__.update(pickle.load(f))
        return self


# ------------------------------------------------------------- recogida de datos

# Ejecuta partidas de forma aleatoria en el entorno para recolectar estados reales
def collect_states(env, n_episodes, jump_prob=0.03, seed=0):
    rng = np.random.default_rng(seed)
    states = []
    for _ in range(n_episodes):
        # Juega n_episodes partidas completas
        raw = env.reset()
        states.append(raw)
        done = False
        while not done:
            # Probabilidad de salto 3 % porque cada salto dura 35 frames (~50% aire - 50% suelo)
            action = 1 if rng.random() < jump_prob else 0
            raw, _, done, _ = env.step(action)
            # Guarda el estado en states
            states.append(raw)
    return np.array(states, dtype=float)

# Genera estados inventados para hacer pruebas 
def synthetic_states(n, seed=0):
    rng = np.random.default_rng(seed)
    return np.column_stack([
        rng.uniform(0, DX_MAX, n),
        rng.choice([20, 40, 60, 80], n),
        rng.choice([20, 40, 60, 80], n),
        rng.uniform(0, Y_MAX, n),
        rng.uniform(*VY_RANGE, n),
    ])

# Bloque de prueba ejecutado solo al lanzar state.py directamente
if __name__ == "__main__":

    # Genera 2000 estados falsos 
    datos = synthetic_states(2000)
    print("Ejemplo de estado en bruto:", datos[0].round(1))

    # Prueba el modo "bins"
    bins = Discretizer("bins")
    print("Modo bins ->", bins(datos[0]))

    # Prueba el modo k-means
    km = Discretizer("kmeans")
    print("Calidad del agrupamiento (trazas de SW y SB) según k:")
    for k in (2, 4, 8, 16):
        labels = km.fit(datos, k)
        sw, sb = km.quality(datos, labels)
        print(f"  k={k:2d}  traza SW={sw:12.0f}  traza SB={sb:12.0f}")

