import os
import sys
from typing import Dict, List, Tuple

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from comun import evaluar_ruta, frente_pareto, tramo_cruza_nofly


def _construir_ruta_voraz(
    instancia: dict,
    peso_riesgo: float,
    usar_recarga: bool,
) -> Tuple[List[int], Dict[str, float]]:
    """Construye un circuito Hamiltoniano desde el hub penalizando cruces no-fly."""
    hub_id = instancia["hub_id"]
    nodos_map = {n["id"]: n for n in instancia["nodos"]}
    destinos = [n["id"] for n in instancia["nodos"] if n["tipo"] == "destino"]
    recargas = [n["id"] for n in instancia["nodos"] if n["tipo"] == "recarga"]
    poligonos = [[tuple(pt) for pt in poly] for poly in instancia["poligonos_nofly"]]
    pesos = instancia["pesos"]
    bat_max = float(instancia["battery_max"])

    actual = hub_id
    bateria = bat_max
    pendientes = set(destinos)
    ruta = [actual]

    while pendientes:
        mejor_sig = None
        mejor_coste = float("inf")
        mejor_paso_recarga = None

        for cand in pendientes:
            w = pesos[f"{actual}->{cand}"]
            u, v = nodos_map[actual], nodos_map[cand]
            cruza = tramo_cruza_nofly((u["x"], u["y"]), (v["x"], v["y"]), poligonos)
            penal_cruce = 500.0 if cruza else 0.0
            coste_tramo = float(w["distancia"]) + peso_riesgo * float(w["riesgo"]) + penal_cruce

            if float(w["bateria"]) > bateria and usar_recarga and recargas:
                for est in recargas:
                    w1 = pesos[f"{actual}->{est}"]
                    w2 = pesos[f"{est}->{cand}"]
                    n1, n2 = nodos_map[actual], nodos_map[est]
                    c1 = tramo_cruza_nofly((n1["x"], n1["y"]), (n2["x"], n2["y"]), poligonos)
                    c2 = tramo_cruza_nofly((n2["x"], n2["y"]), (v["x"], v["y"]), poligonos)
                    coste_comb = (
                        float(w1["distancia"])
                        + float(w2["distancia"])
                        + peso_riesgo * (float(w1["riesgo"]) + float(w2["riesgo"]))
                        + (500.0 if c1 else 0.0)
                        + (500.0 if c2 else 0.0)
                        + 15.0
                    )
                    if coste_comb < mejor_coste:
                        mejor_coste = coste_comb
                        mejor_sig = cand
                        mejor_paso_recarga = est
            else:
                if float(w["bateria"]) > bateria:
                    coste_tramo += 80.0
                if coste_tramo < mejor_coste:
                    mejor_coste = coste_tramo
                    mejor_sig = cand
                    mejor_paso_recarga = None

        if mejor_sig is None:
            mejor_sig = pendientes.pop()
            ruta.append(mejor_sig)
            continue

        if mejor_paso_recarga is not None:
            ruta.append(mejor_paso_recarga)
            bateria = bat_max

        w_final = pesos[f"{actual}->{mejor_sig}"]
        bateria = max(0.0, bateria - float(w_final["bateria"]))
        actual = mejor_sig
        pendientes.remove(actual)
        ruta.append(actual)

    ruta.append(hub_id)
    metricas = evaluar_ruta(ruta, instancia)
    metricas["ruta"] = ruta
    return ruta, metricas


def resolver_geo_heuristica(instancia: dict) -> List[Dict[str, float]]:
    """Genera soluciones variando riesgo y recargas y devuelve la frontera de Pareto."""
    configuraciones = [
        (0.2, False),
        (0.2, True),
        (1.0, False),
        (1.0, True),
        (3.0, True),
    ]
    candidatas: List[Dict[str, float]] = []
    for p_riesgo, usar_rec in configuraciones:
        _, metricas = _construir_ruta_voraz(instancia, p_riesgo, usar_rec)
        candidatas.append(metricas)
    return frente_pareto(candidatas)
