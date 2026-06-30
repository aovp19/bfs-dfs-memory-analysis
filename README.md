# Análisis Comparativo del Consumo de Memoria en BFS vs DFS

Repositorio del experimento y análisis desarrollado como parte del curso **ICC-Metodología de la Investigación**, Pontificia Universidad Católica Madre y Maestra (PUCMM).

---

## Descripción

Este proyecto investiga si el consumo de memoria del algoritmo Breadth-First Search (BFS) crece más rápido que el de Depth-First Search (DFS) conforme aumentan el tamaño y la densidad de un grafo. Los datos fueron generados sintéticamente bajo tres topologías distintas (Erdős–Rényi, Barabási–Albert y jerárquica con factor de ramificación controlado), y el consumo de memoria fue medido con `tracemalloc`.

La inclusión de múltiples topologías responde a un hallazgo del experimento inicial: en grafos aleatorios uniformes (Erdős–Rényi) la diferencia de memoria entre BFS y DFS resultó mínima, lo cual llevó a extender el diseño para evaluar si la estructura jerárquica del grafo —específicamente el factor de ramificación, señalado por Everitt y Hutter (2018) como determinante del comportamiento de ambos algoritmos— es una variable moderadora relevante.

---

## Estructura del repositorio

```
├── generar_datos.py                      # Script de generación v1 (solo Erdős–Rényi)
├── generar_datos_v2.py                   # Script de generación v2 (3 topologías)
├── resultados_memoria_bfs_dfs.csv        # Dataset v1 (270 mediciones)
├── resultados_memoria_bfs_dfs_v2.csv     # Dataset v2 (810 mediciones)
├── analisis.ipynb                        # Notebook de análisis en R (Google Colab)
└── README.md
```

---

## Diseño experimental

### Versión 1 (exploratoria)

| Factor | Niveles |
|:---|:---|
| Topología | Erdős–Rényi |
| Tamaño del grafo | 500 / 2,500 / 5,000 nodos |
| Densidad | Disperso / Medio / Denso |
| Repeticiones por combinación | 15 |
| **Total de mediciones** | **270** |

### Versión 2 (experimento final)

| Factor | Niveles |
|:---|:---|
| Topología | Erdős–Rényi / Barabási–Albert / Jerárquica |
| Tamaño del grafo | 500 / 2,500 / 5,000 nodos |
| Densidad / parámetro | Disperso / Medio / Denso (definido según topología) |
| Repeticiones por combinación | 15 |
| **Total de mediciones** | **810** |

**Definición del nivel disperso/medio/denso por topología:**

- **Erdős–Rényi:** probabilidad de arista `p` (disperso = grado promedio constante de 4; medio = p=0.05; denso = p=0.30)
- **Barabási–Albert:** `m` = aristas nuevas por nodo agregado (disperso=2, medio=5, denso=10)
- **Jerárquica:** `r` = factor de ramificación / hijos por nodo padre (disperso=2 → árbol profundo; denso=10 → árbol ancho y poco profundo)

---

## Variables

**Variable dependiente:** consumo de memoria durante la ejecución del recorrido, medido en bytes (`max_memoria_bytes`) y en cantidad máxima de nodos almacenados simultáneamente en la estructura de datos (`max_nodos_estructura`).

**Variables independientes:** topología del grafo, tamaño del grafo, nivel de densidad/parámetro, número de aristas.

**Variables de control:** lenguaje de programación (Python), hardware, implementación de los algoritmos, estructuras de datos utilizadas (`deque` para BFS, `list` para DFS), entorno de ejecución (script standalone) y nodo de inicio del recorrido (nodo 0).

---

## Hallazgo principal

El consumo de memoria de BFS respecto a DFS depende fuertemente de la topología del grafo:

- **Erdős–Rényi:** sin diferencia relevante entre BFS y DFS, debido a la ausencia de estructura jerárquica en grafos aleatorios uniformes.
- **Barabási–Albert:** diferencia moderada y consistente, con BFS siempre por encima de DFS.
- **Jerárquica:** diferencia extrema, con el ratio BFS/DFS aumentando de ~21–31x con 500 nodos hasta ~150–208x con 5,000 nodos, confirmando que la brecha de memoria entre ambos algoritmos crece conforme aumenta el tamaño del grafo.

---

## Requisitos

**Para generar los datos (Python):**
\```bash
pip install networkx
\```

**Para el análisis:** Google Colab con runtime de R.

---

## Autores

- Almy Ventura – 10153712
- María José Cruz – 10154963