# Análisis Comparativo del Consumo de Memoria en BFS vs DFS

Repositorio del experimento y análisis desarrollado como parte del curso **ICC-Metodología de la Investigación**, Pontificia Universidad Católica Madre y Maestra (PUCMM).

---

## Descripción

Este proyecto investiga si el consumo de memoria del algoritmo Breadth-First Search (BFS) crece más rápido que el de Depth-First Search (DFS) conforme aumentan el tamaño y la densidad de un grafo. Los datos fueron generados sintéticamente mediante el modelo de grafos aleatorios de Erdős–Rényi y el consumo de memoria fue medido con `tracemalloc`.

---

## Estructura del repositorio

```
├── generar_datos.py                  # Script de generación de datos
├── resultados_memoria_bfs_dfs.csv    # Dataset generado (270 mediciones)
├── analisis.ipynb                    # Notebook de análisis en R (Google Colab)
└── README.md
```

---

## Diseño experimental

| Factor | Niveles |
|:---|:---|
| Tamaño del grafo | 500 / 2,500 / 5,000 nodos |
| Densidad | Disperso / Medio / Denso |
| Repeticiones por combinación | 15 |
| **Total de mediciones** | **270** |

---

## Requisitos

**Para generar los datos (Python):**
```bash
pip install networkx
```

**Para el análisis:** Google Colab con runtime de R.

---

## Autores

- Almy Ventura – 10153712
- María José Cruz – 10154963
