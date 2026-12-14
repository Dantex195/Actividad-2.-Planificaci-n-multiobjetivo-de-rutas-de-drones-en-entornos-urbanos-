import math
from typing import Dict, List, Tuple

Punto = Tuple[float, float]


def orientacion(p: Punto, q: Punto, r: Punto, eps: float = 1e-9) -> int:
    """Devuelve 1 (antihorario), -1 (horario) o 0 (colineales) mediante producto cruzado 2D."""
    val = (q[1] - p[1]) * (r[0] - q[0]) - (q[0] - p[0]) * (r[1] - q[1])
    if abs(val) <= eps:
        return 0
    return 1 if val > 0 else -1


def en_segmento(p: Punto, q: Punto, r: Punto, eps: float = 1e-9) -> bool:
    """Comprueba si el punto colineal q se encuentra dentro del segmento pr."""
    return (
        min(p[0], r[0]) - eps <= q[0] <= max(p[0], r[0]) + eps
        and min(p[1], r[1]) - eps <= q[1] <= max(p[1], r[1]) + eps
    )


def segmentos_intersectan(p1: Punto, q1: Punto, p2: Punto, q2: Punto) -> bool:
    """Determina si dos segmentos 2D p1q1 y p2q2 se cruzan (incluyendo colineales)."""
    o1 = orientacion(p1, q1, p2)
    o2 = orientacion(p1, q1, q2)
    o3 = orientacion(p2, q2, p1)
    o4 = orientacion(p2, q2, q1)

    if o1 != o2 and o3 != o4:
        return True
    if o1 == 0 and en_segmento(p1, p2, q1):
        return True
    if o2 == 0 and en_segmento(p1, q2, q1):
        return True
    if o3 == 0 and en_segmento(p2, p1, q2):
        return True
    if o4 == 0 and en_segmento(p2, q1, q2):
        return True
    return False


def punto_en_poligono(pt: Punto, poligono: List[Punto]) -> bool:
    """Comprueba si pt está dentro o en un borde del polígono (ray-casting + borde)."""
    x, y = pt
    n = len(poligono)
    dentro = False
    for i in range(n):
        a = poligono[i]
        b = poligono[(i + 1) % n]
        if orientacion(a, b, pt) == 0 and en_segmento(a, pt, b):
            return True
        if (a[1] > y) != (b[1] > y):
            x_cruce = a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x < x_cruce:
                dentro = not dentro
    return dentro


def tramo_cruza_nofly(p1: Punto, p2: Punto, poligonos: List[List[Punto]]) -> bool:
    """Indica si el segmento p1->p2 intersecta algún lado o atraviesa una zona no-fly."""
    pm: Punto = ((p1[0] + p2[0]) / 2.0, (p1[1] + p2[1]) / 2.0)
    for poly in poligonos:
        m = len(poly)
        for i in range(m):
            a = poly[i]
            b = poly[(i + 1) % m]
            if segmentos_intersectan(p1, p2, a, b):
                return True
        if punto_en_poligono(pm, poly):
            return True
    return False


def evaluar_ruta(ruta: List[int], instancia: dict) -> Dict[str, float]:
    """Evalúa distancia total, riesgo acumulado, número de recargas e infracciones no-fly."""
    nodos_map = {n["id"]: n for n in instancia["nodos"]}
    recargas_ids = {n["id"] for n in instancia["nodos"] if n["tipo"] == "recarga"}
    poligonos = [[tuple(pt) for pt in poly] for poly in instancia["poligonos_nofly"]]
    pesos = instancia["pesos"]
    bat_max = float(instancia["battery_max"])
    bateria = bat_max

    dist_total = 0.0
    riesgo_total = 0.0
    paradas_recarga = 0
    infracciones_nofly = 0

    for i in range(len(ruta) - 1):
        u_id, v_id = ruta[i], ruta[i + 1]
        u, v = nodos_map[u_id], nodos_map[v_id]
        w = pesos[f"{u_id}->{v_id}"]
        consumo = float(w["bateria"])

        if consumo > bateria:
            paradas_recarga += 1
            if u_id not in recargas_ids:
                riesgo_total += 25.0
            bateria = bat_max

        bateria -= consumo
        dist_total += float(w["distancia"])
        riesgo_est = float(w["riesgo"])

        if tramo_cruza_nofly((u["x"], u["y"]), (v["x"], v["y"]), poligonos):
            infracciones_nofly += 1
            riesgo_est += 100.0

        riesgo_total += riesgo_est

        if v_id in recargas_ids and i < len(ruta) - 2:
            bateria = bat_max
            paradas_recarga += 1

    return {
        "distancia": round(dist_total, 3),
        "riesgo": round(riesgo_total, 3),
        "recargas": float(paradas_recarga),
        "infracciones_nofly": float(infracciones_nofly),
    }


def domina(a: Dict[str, float], b: Dict[str, float]) -> bool:
    """En minimización, a domina a b si es <= en todos los objetivos y < en al menos uno."""
    claves = ("distancia", "riesgo", "recargas")
    return all(a[k] <= b[k] for k in claves) and any(a[k] < b[k] for k in claves)


def frente_pareto(soluciones: List[Dict[str, float]]) -> List[Dict[str, float]]:
    """Filtra y devuelve solo las soluciones no dominadas."""
    no_dominadas: List[Dict[str, float]] = []
    for i, sol in enumerate(soluciones):
        if not any(i != j and domina(otra, sol) for j, otra in enumerate(soluciones)):
            no_dominadas.append(sol)
    return no_dominadas


def distancia_euclidea(p1: Punto, p2: Punto) -> float:
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])
