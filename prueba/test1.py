import os
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from comun import domina, frente_pareto, segmentos_intersectan, tramo_cruza_nofly
from exact_bb.exact_bb import resolver_exact_bb
from geo_heuristic.geo_heuristic import resolver_geo_heuristica
from instancia import generar_instancia
from metaheuristic.metaheuristic import resolver_metaheuristica


class TestRutasDrones(unittest.TestCase):
    def setUp(self) -> None:
        self.inst = generar_instancia(n_destinos=6, seed=777, n_nofly=3)

    def test_interseccion_segmentos(self) -> None:
        self.assertTrue(segmentos_intersectan((0.0, 0.0), (4.0, 4.0), (0.0, 4.0), (4.0, 0.0)))
        self.assertFalse(segmentos_intersectan((0.0, 0.0), (1.0, 0.0), (0.0, 5.0), (1.0, 5.0)))

    def test_cruce_nofly(self) -> None:
        cuadrado = [(10.0, 10.0), (20.0, 10.0), (20.0, 20.0), (10.0, 20.0)]
        self.assertTrue(tramo_cruza_nofly((5.0, 15.0), (25.0, 15.0), [cuadrado]))
        self.assertFalse(tramo_cruza_nofly((0.0, 0.0), (5.0, 0.0), [cuadrado]))

    def test_dominancia_y_pareto(self) -> None:
        s1 = {"distancia": 10.0, "riesgo": 5.0, "recargas": 1.0}
        s2 = {"distancia": 15.0, "riesgo": 8.0, "recargas": 2.0}
        self.assertTrue(domina(s1, s2))
        self.assertEqual(len(frente_pareto([s1, s2])), 1)

    def test_resolucion_tres_algoritmos(self) -> None:
        f_bb = resolver_exact_bb(self.inst)
        f_geo = resolver_geo_heuristica(self.inst)
        f_sa = resolver_metaheuristica(self.inst, seed=123)
        self.assertGreater(len(f_bb), 0)
        self.assertGreater(len(f_geo), 0)
        self.assertGreater(len(f_sa), 0)


if __name__ == "__main__":
    unittest.main()
