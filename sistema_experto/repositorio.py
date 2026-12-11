"""
REPOSITORIO DE REGLAS
=====================
Guarda la base de reglas en  datos/reglas.json  para que las reglas que se
añaden o modifican desde la interfaz se conserven al cerrar el programa.

La primera vez que se ejecuta, el archivo se crea con las reglas
predeterminadas de base_conocimiento.py.
"""
import json
import os
from pathlib import Path
from typing import Dict, List

from .base_conocimiento import PREGUNTAS, REGLAS as REGLAS_PREDETERMINADAS, VERSION_BASE, Regla

RUTA_REGLAS = Path(__file__).resolve().parent.parent / "datos" / "reglas.json"


def regla_a_dict(r: Regla) -> dict:
    return {"id": r.id, "nombre": r.nombre, "prioridad": r.prioridad,
            "si": dict(r.si), "entonces": dict(r.entonces),
            "diagnostico": r.diagnostico, "solucion": list(r.solucion), "frecuencia": r.frecuencia}


def dict_a_regla(d: dict) -> Regla:
    return Regla(id=d["id"], nombre=d["nombre"], si=dict(d["si"]),
                 entonces=dict(d.get("entonces") or {}), diagnostico=d.get("diagnostico"),
                 solucion=tuple(d.get("solucion") or ()), prioridad=int(d.get("prioridad", 0)),
                 frecuencia=d.get("frecuencia") or None)


def guardar_reglas(reglas, ruta: Path = RUTA_REGLAS) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    datos = {"version": VERSION_BASE, "reglas": [regla_a_dict(r) for r in reglas]}
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporal, ruta)  # escritura atómica: no deja el archivo a medias


def cargar_reglas(ruta: Path = RUTA_REGLAS) -> List[Regla]:
    if not ruta.exists():
        guardar_reglas(REGLAS_PREDETERMINADAS, ruta)
        return list(REGLAS_PREDETERMINADAS)
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if datos.get("version", 1) < VERSION_BASE:
            # Base de una versión anterior (sin subpreguntas): se respalda y se actualiza
            os.replace(ruta, ruta.with_name(f"reglas.v{datos.get('version', 1)}.json"))
            guardar_reglas(REGLAS_PREDETERMINADAS, ruta)
            return list(REGLAS_PREDETERMINADAS)
        reglas = [dict_a_regla(d) for d in datos["reglas"]]
        if len({r.id for r in reglas}) != len(reglas):
            raise ValueError("códigos de regla repetidos")
        return reglas
    except (ValueError, KeyError, TypeError):
        # Archivo dañado: se respalda y se vuelve a las reglas predeterminadas
        os.replace(ruta, ruta.with_suffix(".danado.json"))
        guardar_reglas(REGLAS_PREDETERMINADAS, ruta)
        return list(REGLAS_PREDETERMINADAS)


def restaurar_predeterminadas(ruta: Path = RUTA_REGLAS) -> List[Regla]:
    guardar_reglas(REGLAS_PREDETERMINADAS, ruta)
    return list(REGLAS_PREDETERMINADAS)


def hechos_conocidos(reglas) -> Dict[str, List[str]]:
    """Hechos que el sistema puede llegar a conocer y sus valores posibles:
    los que se preguntan al usuario y los que deducen las reglas."""
    hechos: Dict[str, List[str]] = {}

    def agregar(h, v):
        hechos.setdefault(h, [])
        if v not in hechos[h]:
            hechos[h].append(v)

    for p in PREGUNTAS:
        for valor, _ in p.opciones:
            agregar(p.hecho, valor)
    for r in reglas:
        for h, v in r.entonces.items():
            agregar(h, v)
    return hechos
