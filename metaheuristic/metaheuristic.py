import math
import os
import random
import sys
from typing import Dict, List

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from comun import evaluar_ruta, frente_pareto


def _coste_escalar(metricas: Dict[str, float], peso_riesgo: float) -> float:
    """Función escalar auxiliar de guía para la búsqueda local estocástica."""
    return (
        float(metricas["distancia"])
        + peso_riesgo * float(metricas["riesgo"])
        + 10.0 * float(metricas["recargas"])
    )


def _vecino(ruta: List[int], rng: random.Random) -> List[int]:
    """Genera una ruta vecina intercambiando dos destinos intermedios (sin tocar el hub inicial/final)."""
    if len(ruta) <= 4:
        return list(ruta)
    nueva = list(ruta)
    # Índices válidos entre 1 y len(ruta) - 2
    i, j = rng.sample(range(1, len(nueva) - 1), 2)
    if i > j:
        i, j = j, i
    # Inversión de subsegmento (tipo 2-opt) para mejorar estructura de ruta
    nueva[i : j + 1] = reversed(nueva[i : j + 1])
    return nueva


def _simulated_annealing_single(
    instancia: dict,
    peso_riesgo: float,
    rng: random.Random,
    iteraciones: int = 400,
    temp_inicial: float = 50.0,
    temp_minima: float = 0.05,
    alpha: float = 0.985,
) -> Dict[str, float]:
    """Ejecuta una trayectoria de Simulated Annealing y devuelve la mejor solución hallada."""
    hub_id = instancia["hub_id"]
    destinos = [n["id"] for n in instancia["nodos"] if n["tipo"] == "destino"]

    orden = list(destinos)
    rng.shuffle(orden)
    actual_ruta = [hub_id] + orden + [hub_id]
    actual_met = evaluar_ruta(actual_ruta, instancia)
    actual_coste = _coste_escalar(actual_met, peso_riesgo)

    mejor_ruta = list(actual_ruta)
    mejor_met = dict(actual_met)
    mejor_coste = actual_coste

    temp = temp_inicial
    for _ in range(iteraciones):
        if temp <= temp_minima:
            break
        cand_ruta = _vecino(actual_ruta, rng)
        cand_met = evaluar_ruta(cand_ruta, instancia)
        cand_coste = _coste_escalar(cand_met, peso_riesgo)
        delta = cand_coste - actual_coste

        # Acepta mejoras siempre; acepta empeoramientos con probabilidad exp(-delta / T)
        if delta <= 0.0 or rng.random() < math.exp(-delta / max(temp, 1e-9)):
            actual_ruta = cand_ruta
            actual_met = cand_met
            actual_coste = cand_coste

            if cand_coste < mejor_coste:
                mejor_coste = cand_coste
                mejor_ruta = list(cand_ruta)
                mejor_met = dict(cand_met)

        temp *= alpha

    mejor_met["ruta"] = mejor_ruta
    return mejor_met


def resolver_metaheuristica(instancia: dict, seed: int = 42) -> List[Dict[str, float]]:
    """
    Ejecuta Simulated Annealing con varios pesos de riesgo para construir una
    aproximación de la frontera de Pareto en una réplica dada.
    """
    rng = random.Random(seed)
    candidatas: List[Dict[str, float]] = []
    for pr in (0.2, 1.0, 2.5):
        candidatas.append(_simulated_annealing_single(instancia, peso_riesgo=pr, rng=rng))
    return frente_pareto(candidatas)
