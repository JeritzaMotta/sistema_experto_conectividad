import unittest

from sistema_experto.base_conocimiento import PREGUNTAS, REGLAS
from sistema_experto.casos_prueba import CASOS
from sistema_experto.motor_inferencia import MotorInferencia


class TestMotorInferencia(unittest.TestCase):
    def setUp(self):
        self.motor = MotorInferencia(REGLAS)

    def test_casos_de_prueba(self):
        for nombre, hechos, esperado in CASOS:
            with self.subTest(caso=nombre):
                res = self.motor.inferir(hechos)
                self.assertIn(esperado, [d.id for d in res.diagnosticos])

    def test_encadenamiento_intermedias_antes_que_diagnostico(self):
        res = self.motor.inferir({"alcance": "uno", "led_red": "apagado", "cable_suelto": "si"})
        orden = [p.regla_disparada for p in res.traza]
        self.assertEqual(orden, ["R1", "R4", "R16"])

    def test_refraccion_ninguna_regla_se_dispara_dos_veces(self):
        hechos = CASOS[-1][1]
        orden = [p.regla_disparada for p in self.motor.inferir(hechos).traza]
        self.assertEqual(len(orden), len(set(orden)))

    def test_sin_hechos_no_hay_diagnostico(self):
        self.assertEqual(self.motor.inferir({}).diagnosticos, [])

    def test_explicacion_llega_a_sintomas(self):
        res = self.motor.inferir({"alcance": "uno", "led_red": "apagado", "cable_suelto": "si"})
        texto = "\n".join(self.motor.explicar(res, "R16"))
        self.assertIn("R4", texto)
        self.assertIn("R1", texto)
        self.assertIn("síntoma observado", texto)


class TestArbolDePreguntas(unittest.TestCase):
    """Recorre TODAS las combinaciones de respuestas del árbol de preguntas."""

    def setUp(self):
        self.motor = MotorInferencia(REGLAS)
        self.caminos = []

        def recorrer(hechos):
            p = next((p for p in PREGUNTAS if p.hecho not in hechos and p.mostrar_si(hechos)), None)
            if p is None:
                self.caminos.append(hechos)
                return
            for valor, _ in p.opciones:
                recorrer({**hechos, p.hecho: valor})

        recorrer({})

    def test_todo_camino_termina_en_diagnostico(self):
        for hechos in self.caminos:
            with self.subTest(hechos=hechos):
                self.assertTrue(self.motor.inferir(hechos).diagnosticos)

    def test_toda_regla_de_diagnostico_es_alcanzable(self):
        alcanzadas = {d.id for h in self.caminos for d in self.motor.inferir(h).diagnosticos}
        for r in REGLAS:
            if r.es_diagnostico:
                self.assertIn(r.id, alcanzadas)

    def test_subpreguntas_tienen_padre_valido(self):
        hechos = {p.hecho for p in PREGUNTAS}
        for p in PREGUNTAS:
            if p.padre:
                self.assertIn(p.padre, hechos)


if __name__ == "__main__":
    unittest.main()
