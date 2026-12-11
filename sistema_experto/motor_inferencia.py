"""
MOTOR DE INFERENCIA - Encadenamiento hacia adelante (forward chaining)
=====================================================================
Ciclo reconocer-actuar:
  1. Equiparación: busca las reglas cuyas condiciones (SI) se cumplen
     con los hechos de la memoria de trabajo -> CONJUNTO CONFLICTO.
  2. Resolución de conflictos: elige una regla según
       a) mayor prioridad,
       b) mayor especificidad (más condiciones),
       c) orden en la base de conocimiento.
     Refracción: una regla no se dispara dos veces.
  3. Ejecución: agrega los hechos del ENTONCES a la memoria de trabajo
     (o registra el diagnóstico).
  4. Repite hasta que el conjunto conflicto quede vacío.
"""
from dataclasses import dataclass
from typing import Dict, Iterable, List

from .base_conocimiento import Regla

ORIGEN_USUARIO = "USUARIO"


@dataclass
class PasoTraza:
    ciclo: int
    conjunto_conflicto: List[str]
    regla_disparada: str
    hechos_nuevos: Dict[str, str]


@dataclass
class Resultado:
    hechos: Dict[str, str]          # memoria de trabajo final
    origen: Dict[str, str]          # hecho -> "USUARIO" o id de regla que lo dedujo
    diagnosticos: List[Regla]
    traza: List[PasoTraza]


class MotorInferencia:
    def __init__(self, reglas: Iterable[Regla]):
        self.reglas = list(reglas)
        ids = [r.id for r in self.reglas]
        if len(ids) != len(set(ids)):
            raise ValueError("Hay reglas con id repetido en la base de conocimiento")
        self._por_id = {r.id: r for r in self.reglas}
        self._orden = {r.id: i for i, r in enumerate(self.reglas)}

    # ------------------------------------------------------------------
    @staticmethod
    def cumple(regla: Regla, hechos: Dict[str, str]) -> bool:
        return all(hechos.get(h) == v for h, v in regla.si.items())

    def _criterio(self, regla: Regla):
        return (regla.prioridad, len(regla.si), -self._orden[regla.id])

    # ------------------------------------------------------------------
    def inferir(self, hechos_iniciales: Dict[str, str]) -> Resultado:
        hechos = dict(hechos_iniciales)
        origen = {h: ORIGEN_USUARIO for h in hechos}
        disparadas = set()
        diagnosticos: List[Regla] = []
        traza: List[PasoTraza] = []
        ciclo = 0

        while True:
            # 1. Equiparación
            conjunto_conflicto = [r for r in self.reglas
                                  if r.id not in disparadas and self.cumple(r, hechos)]
            if not conjunto_conflicto:
                break
            ciclo += 1

            # 2. Resolución de conflictos
            elegida = max(conjunto_conflicto, key=self._criterio)
            disparadas.add(elegida.id)

            # 3. Ejecución
            nuevos = {}
            for h, v in elegida.entonces.items():
                if h not in hechos:
                    hechos[h] = v
                    origen[h] = elegida.id
                    nuevos[h] = v
            if elegida.es_diagnostico:
                diagnosticos.append(elegida)

            traza.append(PasoTraza(ciclo, [r.id for r in conjunto_conflicto],
                                   elegida.id, nuevos))

        return Resultado(hechos, origen, diagnosticos, traza)

    # ------------------------------------------------------------------
    # Módulo de explicación
    # ------------------------------------------------------------------
    def explicar(self, resultado: Resultado, regla_id: str, sangria: int = 0) -> List[str]:
        """¿CÓMO se llegó a esta conclusión? Reconstruye la cadena de reglas."""
        regla = self._por_id[regla_id]
        esp = " " * sangria
        lineas = [f"{esp}{regla.id} ({regla.nombre}) se disparó porque:"]
        for h, v in regla.si.items():
            fuente = resultado.origen.get(h)
            if fuente == ORIGEN_USUARIO:
                lineas.append(f"{esp}  - {h} = {v}   (síntoma observado)")
            else:
                lineas.append(f"{esp}  - {h} = {v}   (deducido por {fuente})")
                lineas.extend(self.explicar(resultado, fuente, sangria + 6))
        return lineas

    def reglas_que_usan(self, hecho: str) -> List[Regla]:
        """¿POR QUÉ se pregunta este dato? Reglas que lo tienen en su antecedente."""
        return [r for r in self.reglas if hecho in r.si]

    def regla(self, regla_id: str) -> Regla:
        return self._por_id[regla_id]
