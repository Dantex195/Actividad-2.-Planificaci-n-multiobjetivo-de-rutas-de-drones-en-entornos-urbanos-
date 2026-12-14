import json
import math
import os
import random


def generar_instancia(n_destinos: int, seed: int, n_nofly: int = 4) -> dict:
    """Genera una instancia de rutas de drones con hub (0), N destinos, estaciones de recarga y zonas no-fly."""
    rng = random.Random(seed)
    area = 100.0

    nodos = [{"id": 0, "tipo": "hub", "x": 50.0, "y": 50.0}]

    for i in range(1, n_destinos + 1):
        nodos.append({
            "id": i,
            "tipo": "destino",
            "x": round(rng.uniform(5.0, area - 5.0), 2),
            "y": round(rng.uniform(5.0, area - 5.0), 2),
        })

    for j in range(2):
        nodos.append({
            "id": n_destinos + 1 + j,
            "tipo": "recarga",
            "x": round(rng.uniform(15.0, area - 15.0), 2),
            "y": round(rng.uniform(15.0, area - 15.0), 2),
        })

    poligonos = []
    for _ in range(max(3, n_nofly)):
        cx = rng.uniform(20.0, 80.0)
        cy = rng.uniform(20.0, 80.0)
        w = rng.uniform(8.0, 14.0)
        h = rng.uniform(8.0, 14.0)
        poligonos.append([
            [round(cx - w / 2, 2), round(cy - h / 2, 2)],
            [round(cx + w / 2, 2), round(cy - h / 2, 2)],
            [round(cx + w / 2, 2), round(cy + h / 2, 2)],
            [round(cx - w / 2, 2), round(cy + h / 2, 2)],
        ])

    pesos = {}
    for u in nodos:
        for v in nodos:
            if u["id"] == v["id"]:
                continue
            dist = math.hypot(u["x"] - v["x"], u["y"] - v["y"])
            riesgo_base = round(rng.uniform(0.5, 5.0) + (dist * 0.03), 3)
            consumo = round(dist * 0.65, 3)
            pesos[f"{u['id']}->{v['id']}"] = {
                "distancia": round(dist, 3),
                "riesgo": riesgo_base,
                "bateria": consumo,
            }

    return {
        "n_destinos": n_destinos,
        "seed": seed,
        "battery_max": 120.0,
        "hub_id": 0,
        "nodos": nodos,
        "poligonos_nofly": poligonos,
        "pesos": pesos,
    }


def main() -> None:
    os.makedirs("instancias", exist_ok=True)
    for idx, n in enumerate([10, 15, 20, 25], start=1):
        inst = generar_instancia(n_destinos=n, seed=100 + idx, n_nofly=4)
        ruta = f"instancias/instancia_n{n}.json"
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(inst, f, indent=2)
        print(f"Generada {ruta} (N={n}, no-fly={len(inst['poligonos_nofly'])})")


if __name__ == "__main__":
    main()
