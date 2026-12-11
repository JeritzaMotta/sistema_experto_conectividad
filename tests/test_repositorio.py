import tempfile
import unittest
from pathlib import Path

from sistema_experto.base_conocimiento import REGLAS, Regla
from sistema_experto.motor_inferencia import MotorInferencia
from sistema_experto.repositorio import cargar_reglas, guardar_reglas, hechos_conocidos


class TestRepositorio(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.ruta = Path(self.dir.name) / "reglas.json"

    def tearDown(self):
        self.dir.cleanup()

    def test_primera_carga_crea_archivo_con_predeterminadas(self):
        reglas = cargar_reglas(self.ruta)
        self.assertTrue(self.ruta.exists())
        self.assertEqual([r.id for r in reglas], [r.id for r in REGLAS])

    def test_regla_nueva_se_guarda_y_se_dispara(self):
        nueva = Regla("R99", "Prueba", {"nivel_falla": "equipo", "led_red": "apagado"},
                      diagnostico="Diagnóstico de prueba", solucion=("Paso 1",), prioridad=500)
        guardar_reglas(list(REGLAS) + [nueva], self.ruta)
        reglas = cargar_reglas(self.ruta)
        self.assertEqual(reglas[-1], nueva)
        res = MotorInferencia(reglas).inferir({"alcance": "uno", "led_red": "apagado"})
        self.assertEqual(res.diagnosticos[0].id, "R99")

    def test_archivo_danado_vuelve_a_predeterminadas(self):
        self.ruta.write_text("{esto no es json", encoding="utf-8")
        self.assertEqual(len(cargar_reglas(self.ruta)), len(REGLAS))

    def test_base_antigua_se_actualiza(self):
        self.ruta.write_text('{"version": 1, "reglas": []}', encoding="utf-8")
        self.assertEqual(len(cargar_reglas(self.ruta)), len(REGLAS))
        self.assertTrue((self.ruta.parent / "reglas.v1.json").exists())

    def test_hechos_conocidos_incluye_preguntas_y_deducidos(self):
        h = hechos_conocidos(REGLAS)
        self.assertIn("apipa", h["ip_equipo"])
        self.assertIn("falla_switch", h["capa_fisica"])


if __name__ == "__main__":
    unittest.main()
