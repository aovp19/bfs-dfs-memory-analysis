"""
Generación de datos: Consumo de memoria de BFS vs DFS
ICC-Metodología de la Investigación - Práctica II
PUCMM - Período 3-2025-2026

Diseño experimental:
  - 3 tamaños de grafo: 500, 2500, 5000 nodos
  - 3 niveles de densidad: disperso, medio, denso
  - 15 repeticiones por combinación (semillas distintas)
  - Total: 3 x 3 x 15 = 135 grafos -> 270 mediciones (BFS + DFS por grafo)

Variable dependiente medida en DOS granularidades:
  1) Cantidad máxima de nodos almacenados simultáneamente en la
     estructura de datos (deque para BFS, lista para DFS).
  2) Bytes de memoria reales en el punto de máximo tamaño, medidos con
     tracemalloc (snapshot tomado exactamente cuando la estructura
     alcanza su tamaño pico).

Estructuras de datos (variable de control):
  - BFS usa collections.deque (cola FIFO)
  - DFS usa list de Python como pila (LIFO)
  Ambas son estructuras nativas de Python, completamente rastreables por
  tracemalloc (ver justificación de validez en Práctica II, punto 4).
"""

import csv
import gc
import random
import time
import tracemalloc
from collections import deque
from pathlib import Path

import networkx as nx

# ---------------------------------------------------------------------------
# PARÁMETROS DEL EXPERIMENTO (ajustar aquí si es necesario)
# ---------------------------------------------------------------------------

TAMANOS_GRAFO = [500, 2500, 5000]  # número de nodos |V|

# Valores de 'p' (probabilidad de arista) para el modelo Erdős–Rényi G(n, p).
# "disperso" usa grado promedio constante (~4 vecinos por nodo) en vez de un
# p fijo, para que el grafo siga pareciendo "ralo" a cualquier tamaño n.
# "medio" y "denso" usan p fijo.
DENSIDADES = {
    "disperso": {"modo": "grado_promedio", "valor": 4},
    "medio": {"modo": "p_fijo", "valor": 0.05},
    "denso": {"modo": "p_fijo", "valor": 0.30},
}

REPETICIONES = 15  # repeticiones por combinación tamaño x densidad
SEMILLA_BASE = 1000  # semilla inicial; cada repetición usa SEMILLA_BASE + i

NODO_INICIO_RELATIVO = 0  # variable de control: siempre el nodo 0 del grafo

ARCHIVO_SALIDA = Path(__file__).parent / "resultados_memoria_bfs_dfs.csv"

COLUMNAS_CSV = [
    "id_grafo",
    "tamano_grafo",       # |V| nominal (500, 2500, 5000)
    "nivel_densidad",     # disperso / medio / denso
    "repeticion",         # 1..15
    "semilla",
    "num_nodos",          # |V| real
    "num_aristas",        # |E| real
    "densidad_real",      # D = 2|E| / (|V|(|V|-1))
    "algoritmo",          # BFS / DFS
    "nodos_visitados",
    "max_nodos_estructura",   # tamaño máximo de la cola/pila, en nodos
    "max_memoria_bytes",      # tamaño máximo de la cola/pila, en bytes (tracemalloc)
    "tiempo_ejecucion_seg",   # informativo, no es la variable dependiente
]


# ---------------------------------------------------------------------------
# GENERACIÓN DE GRAFOS
# ---------------------------------------------------------------------------

def generar_grafo(n: int, nivel: str, semilla: int) -> nx.Graph:
    """Genera un grafo Erdős–Rényi G(n, p) según el nivel de densidad."""
    config = DENSIDADES[nivel]
    if config["modo"] == "grado_promedio":
        # p tal que el grado promedio esperado sea 'valor': k = p * (n - 1)
        p = config["valor"] / (n - 1)
    else:
        p = config["valor"]

    grafo = nx.erdos_renyi_graph(n, p, seed=semilla)
    return grafo


def densidad_real(grafo: nx.Graph) -> float:
    n = grafo.number_of_nodes()
    e = grafo.number_of_edges()
    if n < 2:
        return 0.0
    return (2 * e) / (n * (n - 1))


# ---------------------------------------------------------------------------
# BFS instrumentado (cola FIFO -> collections.deque)
# ---------------------------------------------------------------------------

def bfs_medido(grafo: nx.Graph, nodo_inicio):
    """
    Ejecuta BFS llevando registro del tamaño máximo de la cola, tanto en
    número de nodos como en bytes (tracemalloc), tomando el snapshot de
    bytes exactamente en el instante de tamaño máximo.
    """
    visitados = {nodo_inicio}
    cola = deque([nodo_inicio])

    max_nodos_cola = 1
    max_bytes_cola = 0
    nodos_visitados_total = 1

    tracemalloc.start()
    inicio_tiempo = time.perf_counter()

    try:
        while cola:
            tamano_actual = len(cola)
            if tamano_actual > max_nodos_cola:
                max_nodos_cola = tamano_actual
                # Snapshot de bytes justo cuando la cola alcanza un nuevo máximo
                actual_bytes = tracemalloc.get_traced_memory()[0]
                if actual_bytes > max_bytes_cola:
                    max_bytes_cola = actual_bytes

            nodo = cola.popleft()
            for vecino in grafo.neighbors(nodo):
                if vecino not in visitados:
                    visitados.add(vecino)
                    cola.append(vecino)
                    nodos_visitados_total += 1
    finally:
        tiempo_total = time.perf_counter() - inicio_tiempo
        # Aseguramos un snapshot final también, por si el máximo ocurrió
        # en la última iteración sin alcanzar el bloque de arriba.
        bytes_final = tracemalloc.get_traced_memory()[0]
        max_bytes_cola = max(max_bytes_cola, bytes_final)
        tracemalloc.stop()

    return {
        "nodos_visitados": nodos_visitados_total,
        "max_nodos_estructura": max_nodos_cola,
        "max_memoria_bytes": max_bytes_cola,
        "tiempo_ejecucion_seg": tiempo_total,
    }


# ---------------------------------------------------------------------------
# DFS instrumentado (pila LIFO -> list de Python)
# ---------------------------------------------------------------------------

def dfs_medido(grafo: nx.Graph, nodo_inicio):
    """
    Ejecuta DFS iterativo (con pila explícita, list de Python) llevando
    registro del tamaño máximo de la pila, en nodos y en bytes.
    """
    visitados = {nodo_inicio}
    pila = [nodo_inicio]

    max_nodos_pila = 1
    max_bytes_pila = 0
    nodos_visitados_total = 1

    tracemalloc.start()
    inicio_tiempo = time.perf_counter()

    try:
        while pila:
            tamano_actual = len(pila)
            if tamano_actual > max_nodos_pila:
                max_nodos_pila = tamano_actual
                actual_bytes = tracemalloc.get_traced_memory()[0]
                if actual_bytes > max_bytes_pila:
                    max_bytes_pila = actual_bytes

            nodo = pila.pop()
            for vecino in grafo.neighbors(nodo):
                if vecino not in visitados:
                    visitados.add(vecino)
                    pila.append(vecino)
                    nodos_visitados_total += 1
    finally:
        tiempo_total = time.perf_counter() - inicio_tiempo
        bytes_final = tracemalloc.get_traced_memory()[0]
        max_bytes_pila = max(max_bytes_pila, bytes_final)
        tracemalloc.stop()

    return {
        "nodos_visitados": nodos_visitados_total,
        "max_nodos_estructura": max_nodos_pila,
        "max_memoria_bytes": max_bytes_pila,
        "tiempo_ejecucion_seg": tiempo_total,
    }


# ---------------------------------------------------------------------------
# ORQUESTACIÓN DEL EXPERIMENTO COMPLETO
# ---------------------------------------------------------------------------

def ejecutar_experimento():
    filas = []
    id_grafo = 0
    total_combinaciones = len(TAMANOS_GRAFO) * len(DENSIDADES) * REPETICIONES
    contador = 0

    for n in TAMANOS_GRAFO:
        for nivel in DENSIDADES:
            for rep in range(1, REPETICIONES + 1):
                id_grafo += 1
                contador += 1
                semilla = SEMILLA_BASE + id_grafo

                print(f"[{contador}/{total_combinaciones}] "
                      f"n={n} densidad={nivel} rep={rep} semilla={semilla}")

                grafo = generar_grafo(n, nivel, semilla)
                d_real = densidad_real(grafo)
                num_aristas = grafo.number_of_edges()

                # Aseguramos que el nodo de inicio exista (siempre es el 0,
                # ya que erdos_renyi_graph etiqueta nodos de 0 a n-1)
                nodo_inicio = NODO_INICIO_RELATIVO

                # Forzamos garbage collection antes de cada medición para
                # reducir ruido de memoria entre ejecuciones consecutivas.
                gc.collect()
                resultado_bfs = bfs_medido(grafo, nodo_inicio)

                gc.collect()
                resultado_dfs = dfs_medido(grafo, nodo_inicio)

                base = {
                    "id_grafo": id_grafo,
                    "tamano_grafo": n,
                    "nivel_densidad": nivel,
                    "repeticion": rep,
                    "semilla": semilla,
                    "num_nodos": grafo.number_of_nodes(),
                    "num_aristas": num_aristas,
                    "densidad_real": round(d_real, 6),
                }

                fila_bfs = dict(base, algoritmo="BFS", **resultado_bfs)
                fila_dfs = dict(base, algoritmo="DFS", **resultado_dfs)

                filas.append(fila_bfs)
                filas.append(fila_dfs)

    return filas


def guardar_csv(filas, ruta: Path):
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUMNAS_CSV)
        escritor.writeheader()
        for fila in filas:
            escritor.writerow(fila)


if __name__ == "__main__":
    random.seed(SEMILLA_BASE)
    print("Iniciando experimento: BFS vs DFS - consumo de memoria")
    print(f"Tamaños de grafo: {TAMANOS_GRAFO}")
    print(f"Niveles de densidad: {list(DENSIDADES.keys())}")
    print(f"Repeticiones por combinación: {REPETICIONES}")
    print(f"Total de grafos: {len(TAMANOS_GRAFO) * len(DENSIDADES) * REPETICIONES}")
    print(f"Total de mediciones (BFS+DFS): "
          f"{len(TAMANOS_GRAFO) * len(DENSIDADES) * REPETICIONES * 2}")
    print("-" * 60)

    filas = ejecutar_experimento()
    guardar_csv(filas, ARCHIVO_SALIDA)

    print("-" * 60)
    print(f"Listo. {len(filas)} mediciones guardadas en: {ARCHIVO_SALIDA}")
