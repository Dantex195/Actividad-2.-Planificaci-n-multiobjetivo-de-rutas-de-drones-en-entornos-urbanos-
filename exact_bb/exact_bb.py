import os
import sys
import time
from typing import Dict, List, Set, Tuple

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from comun import evaluar_ruta, frente_pareto


def _cota_inferior_restante(
    actual: int,
    restantes: Set[int],
    hub_id: int,
    pesos: Dict[str, dict],
    peso_riesgo: float,
    min_arista: float,
) -> float:
    """
    Cota inferior heurística admisible (nunca sobreestima):
    al menos (len(restantes) + 1) tramos restantes hasta volver al hub,
    cada uno al menos con coste `min_arista` (o coste directo mínimo disponible).
    """
    if not restantes:
        w = pesos.get(f"{actual}->{hub_id}")
        if not w:
            return 0.0
        return float(w["distancia"]) + peso_riesgo * float(w["riesgo"])
    return (len(restantes) + 1) * min_arista


def _resolver_escalar_bb(
    instancia: dict,
    peso_riesgo: float,
    max_nodos: int = 120000,
    max_segundos: float = 1.5,
) -> Dict[str, float]:
    """
    Ejecuta Branch-and-Bound para un peso escalar dado (distancia + peso_riesgo * riesgo)
    con poda por cota inferior heurística.
    """
    hub_id = instancia["hub_id"]
    destinos = [n["id"] for n in instancia["nodos"] if n["tipo"] == "destino"]
    pesos = instancia["pesos"]

    costes_arista = [
        float(w["distancia"]) + peso_riesgo * float(w["riesgo"])
        for w in pesos.values()
    ]
    min_arista = min(costes_arista) if costes_arista else 0.0

    mejor_coste = float("inf")
    mejor_ruta: List[int] = []
    nodos_explorados = 0
    t_inicio = time.perf_counter()
    cortado = False

    def dfs(actual: int, restantes: Set[int], coste_acum: float, camino: List[int]) -> None:
        nonlocal mejor_coste, mejor_ruta, nodos_explorados, cortado

        if cortado:
            return
        nodos_explorados += 1
        if nodos_explorados >= max_nodos or (time.perf_counter() - t_inicio) >= max_segundos:
            cortado = True
            return

        cota = coste_acum + _cota_inferior_restante(
            actual, restantes, hub_id, pesos, peso_riesgo, min_arista
        )
        # Poda: si la cota inferior ya no mejora la mejor cota conocida, descartamos la rama
        if cota >= mejor_coste:
            return

        if not restantes:
            w_vuelta = pesos.get(f"{actual}->{hub_id}")
            if not w_vuelta:
                return
            coste_total = coste_acum + float(w_vuelta["distancia"]) + peso_riesgo * float(w_vuelta["riesgo"])
            if coste_total < mejor_coste:
                mejor_coste = coste_total
                mejor_ruta = camino + [hub_id]
            return

        # Ordenar candidatos por coste directo ascendente para encontrar buenas cotas pronto
        ordenados = sorted(
            restantes,
            key=lambda v: float(pesos[f"{actual}->{v}"]["distancia"])
            + peso_riesgo * float(pesos[f"{actual}->{v}"]["riesgo"]),
        )

        for sig in ordenados:
            w = pesos[f"{actual}->{sig}"]
            paso = float(w["distancia"]) + peso_riesgo * float(w["riesgo"])
            nuevo_coste = coste_acum + paso
            if nuevo_coste < mejor_coste:
                restantes.remove(sig)
                camino.append(sig)
                dfs(sig, restantes, nuevo_coste, camino)
                camino.pop()
                restantes.add(sig)

    dfs(hub_id, set(destinos), 0.0, [hub_id])

    if not mejor_ruta:
        # Respaldo factible si el presupuesto de poda/tiempo cortó antes de completar hoja
        mejor_ruta = [hub_id] + destinos + [hub_id]

    metricas = evaluar_ruta(mejor_ruta, instancia)
    metricas["ruta"] = mejor_ruta
    metricas["nodos_explorados"] = float(nodos_explorados)
    metricas["podado_por_limite"] = 1.0 if cortado else 0.0
    return metricas


def resolver_exact_bb(instancia: dict) -> List[Dict[str, float]]:
    """
    Aplica Branch-and-Bound con distintos pesos entre distancia y riesgo para
    aproximar la frontera de Pareto y devuelve las soluciones no dominadas.
    """
    pesos_riesgo = [0.1, 0.5, 1.0, 2.5]
    candidatas: List[Dict[str, float]] = []
    for pr in pesos_riesgo:
        candidatas.append(_resolver_escalar_bb(instancia, peso_riesgo=pr))
    return frente_pareto(candidatas)
