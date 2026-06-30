"""
Generación de datos: Consumo de memoria de BFS vs DFS (v2 - multi-topología)
ICC-Metodología de la Investigación - Práctica II
PUCMM - Período 3-2025-2026

Diseño experimental extendido:
  - 3 topologías de grafo:
      * erdos_renyi   (aleatorio uniforme, sin estructura jerárquica)
      * barabasi_albert (libre de escala, con nodos "hub")
      * jerarquico    (tipo árbol con factor de ramificación controlado)
  - 3 tamaños de grafo: 500, 2500, 5000 nodos
  - 3 niveles de densidad/parámetro por topología: disperso, medio, denso
  - 15 repeticiones por combinación (semillas distintas)
  - Total: 3 topologías x 3 tamaños x 3 niveles x 15 repeticiones
           = 405 grafos -> 810 mediciones (BFS + DFS por grafo)

Motivación del cambio respecto a v1:
  La primera corrida (solo Erdős–Rényi) mostró que max_nodos_estructura
  era casi idéntico entre BFS y DFS. Esto ocurre porque en un grafo
  aleatorio uniforme casi todos los nodos quedan "descubiertos" muy rápido
  sin importar el orden de exploración (FIFO vs LIFO), ya que no hay
  estructura jerárquica que diferencie ambos recorridos. Se añaden
  topologías con distinto "factor de ramificación" (variable señalada por
  Everitt y Hutter, 2018, como determinante del comportamiento de BFS/DFS)
  para poder observar la diferencia de memoria que predice la hipótesis.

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

# Parámetros por topología y nivel. Cada topología define qué significa
# "disperso/medio/denso" en sus propios términos:
#   - erdos_renyi: probabilidad de arista (o grado promedio para "disperso")
#   - barabasi_albert: m = aristas nuevas por nodo agregado
#   - jerarquico: r = factor de ramificación (hijos por nodo padre)
TOPOLOGIAS = {
    "erdos_renyi": {
        "disperso": {"modo": "grado_promedio", "valor": 4},
        "medio": {"modo": "p_fijo", "valor": 0.05},
        "denso": {"modo": "p_fijo", "valor": 0.30},
    },
    "barabasi_albert": {
        "disperso": {"valor": 2},
        "medio": {"valor": 5},
        "denso": {"valor": 10},
    },
    "jerarquico": {
        "disperso": {"valor": 2},   # ramificación baja -> árbol profundo
        "medio": {"valor": 4},
        "denso": {"valor": 10},     # ramificación alta -> árbol ancho/plano
    },
}

REPETICIONES = 15  # repeticiones por combinación topología x tamaño x densidad
SEMILLA_BASE = 1000  # semilla inicial; cada repetición usa SEMILLA_BASE + i

NODO_INICIO_RELATIVO = 0  # variable de control: siempre el nodo 0 del grafo

ARCHIVO_SALIDA = Path(__file__).parent / "resultados_memoria_bfs_dfs_v2.csv"

COLUMNAS_CSV = [
    "id_grafo",
    "topologia",           # erdos_renyi / barabasi_albert / jerarquico
    "tamano_grafo",        # |V| nominal (500, 2500, 5000)
    "nivel_densidad",      # disperso / medio / denso
    "repeticion",          # 1..15
    "semilla",
    "num_nodos",           # |V| real
    "num_aristas",         # |E| real
    "densidad_real",       # D = 2|E| / (|V|(|V|-1))
    "algoritmo",           # BFS / DFS
    "nodos_visitados",
    "max_nodos_estructura",   # tamaño máximo de la cola/pila, en nodos
    "max_memoria_bytes",      # tamaño máximo de la cola/pila, en bytes (tracemalloc)
    "tiempo_ejecucion_seg",   # informativo, no es la variable dependiente
]


# ---------------------------------------------------------------------------
# GENERACIÓN DE GRAFOS POR TOPOLOGÍA
# ---------------------------------------------------------------------------

def generar_erdos_renyi(n: int, nivel: str, semilla: int) -> nx.Graph:
    config = TOPOLOGIAS["erdos_renyi"][nivel]
    if config["modo"] == "grado_promedio":
        p = config["valor"] / (n - 1)
    else:
        p = config["valor"]
    return nx.erdos_renyi_graph(n, p, seed=semilla)


def generar_barabasi_albert(n: int, nivel: str, semilla: int) -> nx.Graph:
    m = TOPOLOGIAS["barabasi_albert"][nivel]["valor"]
    # m debe ser < n; con n=500 como mínimo y m máximo de 10, no hay riesgo
    return nx.barabasi_albert_graph(n, m, seed=semilla)


def generar_jerarquico(n: int, nivel: str, semilla: int) -> nx.Graph:
    """
    Genera un grafo tipo árbol con n nodos exactos, donde cada nodo
    (excepto la raíz) se conecta a un nodo "padre" tomado de una frontera
    en expansión (similar a BFS de construcción), de forma que cada padre
    reciba aproximadamente 'factor_ramificacion' hijos antes de dejar de
    recibir nuevas conexiones. Esto produce una estructura jerárquica con
    profundidad controlada: factor de ramificación bajo -> árbol profundo;
    factor de ramificación alto -> árbol ancho y poco profundo.
    """
    factor_ramificacion = TOPOLOGIAS["jerarquico"][nivel]["valor"]
    rng = random.Random(semilla)

    g = nx.Graph()
    g.add_node(0)
    frontera = deque([0])
    contador_hijos = {0: 0}

    for nodo in range(1, n):
        padre = frontera[0]
        g.add_edge(nodo, padre)
        contador_hijos[padre] = contador_hijos.get(padre, 0) + 1
        contador_hijos[nodo] = 0
        frontera.append(nodo)
        if contador_hijos[padre] >= factor_ramificacion:
            frontera.popleft()

    return g


GENERADORES = {
    "erdos_renyi": generar_erdos_renyi,
    "barabasi_albert": generar_barabasi_albert,
    "jerarquico": generar_jerarquico,
}


def generar_grafo(topologia: str, n: int, nivel: str, semilla: int) -> nx.Graph:
    return GENERADORES[topologia](n, nivel, semilla)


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
    total_combinaciones = (
        len(TOPOLOGIAS) * len(TAMANOS_GRAFO) * 3 * REPETICIONES
    )
    contador = 0

    for topologia in TOPOLOGIAS:
        for n in TAMANOS_GRAFO:
            for nivel in TOPOLOGIAS[topologia]:
                for rep in range(1, REPETICIONES + 1):
                    id_grafo += 1
                    contador += 1
                    semilla = SEMILLA_BASE + id_grafo

                    print(f"[{contador}/{total_combinaciones}] "
                          f"topologia={topologia} n={n} nivel={nivel} "
                          f"rep={rep} semilla={semilla}")

                    grafo = generar_grafo(topologia, n, nivel, semilla)
                    d_real = densidad_real(grafo)
                    num_aristas = grafo.number_of_edges()

                    nodo_inicio = NODO_INICIO_RELATIVO
                    if nodo_inicio not in grafo:
                        nodo_inicio = next(iter(grafo.nodes))

                    gc.collect()
                    resultado_bfs = bfs_medido(grafo, nodo_inicio)

                    gc.collect()
                    resultado_dfs = dfs_medido(grafo, nodo_inicio)

                    base = {
                        "id_grafo": id_grafo,
                        "topologia": topologia,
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
    total_grafos = len(TOPOLOGIAS) * len(TAMANOS_GRAFO) * 3 * REPETICIONES
    print("Iniciando experimento v2: BFS vs DFS - consumo de memoria")
    print(f"Topologías: {list(TOPOLOGIAS.keys())}")
    print(f"Tamaños de grafo: {TAMANOS_GRAFO}")
    print(f"Niveles por topología: disperso / medio / denso")
    print(f"Repeticiones por combinación: {REPETICIONES}")
    print(f"Total de grafos: {total_grafos}")
    print(f"Total de mediciones (BFS+DFS): {total_grafos * 2}")
    print("-" * 60)

    filas = ejecutar_experimento()
    guardar_csv(filas, ARCHIVO_SALIDA)

    print("-" * 60)
    print(f"Listo. {len(filas)} mediciones guardadas en: {ARCHIVO_SALIDA}")