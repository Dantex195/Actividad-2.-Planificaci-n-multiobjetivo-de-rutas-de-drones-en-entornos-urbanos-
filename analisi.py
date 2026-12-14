import glob
import json
import math
import os
import statistics
import time
import tracemalloc
from typing import Callable, Dict, List, Tuple

from exact_bb.exact_bb import resolver_exact_bb
from geo_heuristic.geo_heuristic import resolver_geo_heuristica
from metaheuristic.metaheuristic import resolver_metaheuristica

NUM_REPLICAS = 5


def _normalizar_puntos(
    frentes_por_alg: Dict[str, List[Dict[str, float]]],
) -> Tuple[Dict[str, List[Tuple[float, float]]], Tuple[float, float]]:
    """
    Normaliza los pares (distancia, riesgo) de cada frente al rango [0, 1] observado
    en la instancia y devuelve el punto de referencia (1.1, 1.1) para minimización.
    """
    todos = [
        (float(p["distancia"]), float(p["riesgo"]))
        for puntos in frentes_por_alg.values()
        for p in puntos
    ]
    if not todos:
        return {k: [] for k in frentes_por_alg}, (1.1, 1.1)

    min_d = min(x[0] for x in todos)
    max_d = max(x[0] for x in todos)
    min_r = min(x[1] for x in todos)
    max_r = max(x[1] for x in todos)

    span_d = (max_d - min_d) if (max_d - min_d) > 1e-9 else 1.0
    span_r = (max_r - min_r) if (max_r - min_r) > 1e-9 else 1.0

    norm_map: Dict[str, List[Tuple[float, float]]] = {}
    for alg, puntos in frentes_por_alg.items():
        norm_pts = [
            ((float(p["distancia"]) - min_d) / span_d, (float(p["riesgo"]) - min_r) / span_r)
            for p in puntos
        ]
        norm_pts.sort(key=lambda t: t[0])
        norm_map[alg] = norm_pts

    return norm_map, (1.1, 1.1)


def hipervolumen_2d(
    puntos_norm: List[Tuple[float, float]],
    ref: Tuple[float, float] = (1.1, 1.1),
) -> float:
    """Calcula el hipervolumen dominado en 2D respecto al punto de referencia `ref`."""
    validos = [(x, y) for (x, y) in puntos_norm if x < ref[0] and y < ref[1]]
    if not validos:
        return 0.0

    validos.sort(key=lambda t: t[0])
    hv = 0.0
    mejor_y = ref[1]

    i = 0
    n = len(validos)
    while i < n:
        x_actual = validos[i][0]
        j = i
        while j < n and abs(validos[j][0] - x_actual) <= 1e-12:
            if validos[j][1] < mejor_y:
                mejor_y = validos[j][1]
            j += 1

        x_sig = validos[j][0] if j < n else ref[0]
        ancho = max(0.0, x_sig - x_actual)
        alto = max(0.0, ref[1] - mejor_y)
        hv += ancho * alto
        i = j

    return round(hv, 6)


def diversidad_frontera(puntos_norm: List[Tuple[float, float]]) -> float:
    """Calcula la distancia euclídea media entre todos los pares de soluciones de la frontera."""
    m = len(puntos_norm)
    if m < 2:
        return 0.0
    distancias: List[float] = []
    for i in range(m):
        for j in range(i + 1, m):
            dx = puntos_norm[i][0] - puntos_norm[j][0]
            dy = puntos_norm[i][1] - puntos_norm[j][1]
            distancias.append(math.hypot(dx, dy))
    return round(statistics.mean(distancias), 6) if distancias else 0.0


def medir_algoritmo(fn: Callable[[dict, int], List[Dict[str, float]]], instancia: dict) -> dict:
    """
    Mide el tiempo medio en NUM_REPLICAS ejecuciones sin tracemalloc activo
    y registra el pico de memoria en el heap en una ejecución separada.
    """
    tiempos: List[float] = []
    ultimo_frente: List[Dict[str, float]] = []

    for r in range(NUM_REPLICAS):
        t0 = time.perf_counter()
        frente = fn(instancia, 1000 + r)
        dt = time.perf_counter() - t0
        tiempos.append(dt)
        ultimo_frente = frente

    tracemalloc.start()
    _ = fn(instancia, 2026)
    _, pico_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    recargas_medias = (
        statistics.mean(float(p.get("recargas", 0.0)) for p in ultimo_frente)
        if ultimo_frente
        else 0.0
    )

    return {
        "tiempo_medio_s": round(statistics.mean(tiempos), 6),
        "tiempo_std_s": round(statistics.stdev(tiempos), 6) if len(tiempos) > 1 else 0.0,
        "memoria_pico_mb": round(pico_bytes / (1024 * 1024), 6),
        "n_soluciones_pareto": len(ultimo_frente),
        "recargas_medias": round(recargas_medias, 3),
        "frente": ultimo_frente,
    }


def main() -> None:
    os.makedirs("resultados", exist_ok=True)
    archivos = sorted(
        glob.glob("instancias/*.json"),
        key=lambda p: json.load(open(p, encoding="utf-8")).get("n_destinos", 0),
    )
    if not archivos:
        raise FileNotFoundError("No hay archivos .json en instancias/. Ejecuta primero instancia.py.")

    wrappers: Dict[str, Callable[[dict, int], List[Dict[str, float]]]] = {
        "exact_bb": lambda inst, _seed: resolver_exact_bb(inst),
        "geo_heuristic": lambda inst, _seed: resolver_geo_heuristica(inst),
        "metaheuristic": lambda inst, seed: resolver_metaheuristica(inst, seed=seed),
    }

    registros: List[dict] = []

    for ruta in archivos:
        with open(ruta, encoding="utf-8") as f:
            inst = json.load(f)
        n_dest = int(inst["n_destinos"])
        print(f"\n=== Instancia N={n_dest} ({os.path.basename(ruta)}) ===")

        med_alg: Dict[str, dict] = {}
        frentes_crudos: Dict[str, List[Dict[str, float]]] = {}

        for alg, fn in wrappers.items():
            datos = medir_algoritmo(fn, inst)
            med_alg[alg] = datos
            frentes_crudos[alg] = datos["frente"]

        norm_map, ref = _normalizar_puntos(frentes_crudos)
        for alg in wrappers:
            hv = hipervolumen_2d(norm_map[alg], ref=ref)
            div = diversidad_frontera(norm_map[alg])
            med_alg[alg]["hipervolumen"] = hv
            med_alg[alg]["diversidad"] = div
            print(
                f"  {alg:14s} | t_med={med_alg[alg]['tiempo_medio_s']:.6f}s "
                f"| ram_pico={med_alg[alg]['memoria_pico_mb']:.4f}MB "
                f"| pareto={med_alg[alg]['n_soluciones_pareto']} "
                f"| hv={hv:.4f} | div={div:.4f}"
            )

        registros.append({
            "archivo": ruta,
            "n_destinos": n_dest,
            "algoritmos": med_alg,
        })

    salida_json = os.path.join("resultados", "resumen.json")
    with open(salida_json, "w", encoding="utf-8") as f:
        json.dump(registros, f, indent=2)

    print(f"\nResumen guardado en {salida_json}")


if __name__ == "__main__":
    main()
