"""
Sistema experto basado en reglas para el diagnóstico de fallas de
conectividad a internet en los laboratorios de cómputo de la USAT.

Versión de consola. Ejecutar:  python consola.py
"""
import os
import sys

from sistema_experto.base_conocimiento import PREGUNTAS
from sistema_experto.casos_prueba import CASOS
from sistema_experto.motor_inferencia import ORIGEN_USUARIO, MotorInferencia
from sistema_experto.repositorio import cargar_reglas

REGLAS = cargar_reglas()  # mismas reglas que edita la interfaz gráfica


class C:  # colores ANSI
    FIN = "\033[0m"
    NEG = "\033[1m"
    VERDE = "\033[92m"
    AMARILLO = "\033[93m"
    CIAN = "\033[96m"
    ROJO = "\033[91m"
    GRIS = "\033[90m"


def preparar_consola():
    if os.name == "nt":
        os.system("")  # habilita colores ANSI en la terminal de Windows
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def titulo(texto):
    print(f"\n{C.NEG}{C.CIAN}{'=' * 74}\n {texto}\n{'=' * 74}{C.FIN}")


# ---------------------------------------------------------------------------
# Adquisición de síntomas
# ---------------------------------------------------------------------------
def numerar(orden):
    """Numera las preguntas como árbol: 1, 1.1, 2, 2.1, 2.1.1 ..."""
    por_hecho = {p.hecho: p for p in PREGUNTAS}
    numeros, principales, hijos = {}, 0, {}
    for h in orden:
        p = por_hecho[h]
        if p.padre is None or p.padre not in numeros:
            principales += 1
            numeros[h] = str(principales)
        else:
            hijos[p.padre] = hijos.get(p.padre, 0) + 1
            numeros[h] = f"{numeros[p.padre]}.{hijos[p.padre]}"
    return numeros


def preguntar(pregunta, motor, numero="", hechos=None):
    sangria = "    " * numero.count(".")
    tipo = "Subpregunta" if "." in numero else "Pregunta"
    print(f"\n{sangria}{C.CIAN}{tipo} {numero}{C.FIN}")
    if pregunta.padre and hechos:
        padre = next(p for p in PREGUNTAS if p.hecho == pregunta.padre)
        respuesta = dict(padre.opciones)[hechos[pregunta.padre]]
        print(f"{sangria}{C.GRIS}(porque en la anterior respondió: {respuesta}){C.FIN}")
    print(f"{sangria}{C.NEG}{pregunta.texto}{C.FIN}")
    for i, (_, etiqueta) in enumerate(pregunta.opciones, 1):
        print(f"{sangria}  {i}) {etiqueta}")
    print(f"{C.GRIS}{sangria}  [?] ayuda   [p] ¿por qué se pregunta esto?{C.FIN}")
    while True:
        r = input("> ").strip().lower()
        if r == "?":
            print(C.AMARILLO + (pregunta.ayuda or "Sin ayuda adicional para esta pregunta.") + C.FIN)
        elif r == "p":
            reglas = motor.reglas_que_usan(pregunta.hecho)
            print(f"{C.AMARILLO}El dato '{pregunta.hecho}' se necesita para evaluar estas reglas:{C.FIN}")
            for rg in reglas:
                print(f"{C.GRIS}   {rg.como_texto()}{C.FIN}")
        elif r.isdigit() and 1 <= int(r) <= len(pregunta.opciones):
            return pregunta.opciones[int(r) - 1][0]
        else:
            print(f"{C.ROJO}Opción no válida. Escriba el número de la opción.{C.FIN}")


def consultar(motor):
    titulo("CONSULTA DE DIAGNÓSTICO")
    print("Responda según lo que observa en el laboratorio.")
    lab = input("Laboratorio (opcional): ").strip()
    equipo = input("Equipo, nombre o N.º 1-54 (opcional): ").strip()
    if lab or equipo:
        print(f"{C.GRIS}Incidente: {lab or '-'} / {equipo or '-'}{C.FIN}")
    hechos, orden = {}, []
    for p in PREGUNTAS:
        if p.mostrar_si(hechos):
            numero = numerar(orden + [p.hecho])[p.hecho]
            hechos[p.hecho] = preguntar(p, motor, numero, hechos)
            orden.append(p.hecho)
    mostrar_resultado(motor, motor.inferir(hechos))


# ---------------------------------------------------------------------------
# Presentación de resultados
# ---------------------------------------------------------------------------
def mostrar_resultado(motor, res, preguntar_explicacion=True):
    titulo("PROCESO DE INFERENCIA (encadenamiento hacia adelante)")
    print(f"{C.NEG}Hechos iniciales en la memoria de trabajo:{C.FIN}")
    for h, v in res.hechos.items():
        if res.origen[h] == ORIGEN_USUARIO:
            print(f"  • {h} = {v}")

    print(f"\n{C.NEG}Ciclos reconocer-actuar:{C.FIN}")
    for paso in res.traza:
        regla = motor.regla(paso.regla_disparada)
        if regla.es_diagnostico:
            efecto = f"{C.VERDE}DIAGNÓSTICO{C.FIN}"
        else:
            efecto = ", ".join(f"{h}={v}" for h, v in paso.hechos_nuevos.items()) or "—"
        print(f"  Ciclo {paso.ciclo:>2} | conjunto conflicto: {{{', '.join(paso.conjunto_conflicto)}}}")
        print(f"           | dispara {C.VERDE}{paso.regla_disparada}{C.FIN} → {efecto}")

    titulo("DIAGNÓSTICO Y SOLUCIÓN RECOMENDADA")
    if not res.diagnosticos:
        print(f"{C.AMARILLO}No se pudo determinar la falla con la base de conocimiento actual.")
        print(f"Registre los síntomas y escale el caso a la Dirección de TI.{C.FIN}")
        return

    for i, d in enumerate(res.diagnosticos, 1):
        print(f"\n{C.NEG}{C.VERDE}{i}. {d.diagnostico}{C.FIN} {C.GRIS}({d.id}){C.FIN}")
        frec = {"alta": "Causa frecuente", "media": "Causa ocasional",
                "baja": "Causa poco frecuente"}.get(d.frecuencia)
        if frec:
            print(f"   {C.AMARILLO}{frec} según el área de TI{C.FIN}")
        print("   Pasos para solucionarlo:")
        for j, s in enumerate(d.solucion, 1):
            print(f"     {j}. {s}")

    ver = True
    if preguntar_explicacion:
        ver = input("\n¿Ver la explicación de CÓMO se llegó al diagnóstico? (s/n): ").strip().lower().startswith("s")
    if ver:
        titulo("EXPLICACIÓN")
        for d in res.diagnosticos:
            for linea in motor.explicar(res, d.id):
                print(linea)
            print()


def ver_base_conocimiento():
    titulo("BASE DE CONOCIMIENTO")
    print(f"{C.NEG}Reglas intermedias (deducen hechos):{C.FIN}")
    for r in REGLAS:
        if not r.es_diagnostico:
            print("  " + r.como_texto())
    print(f"\n{C.NEG}Reglas de diagnóstico:{C.FIN}")
    for r in REGLAS:
        if r.es_diagnostico:
            print("  " + r.como_texto())
    print(f"\nTotal: {len(REGLAS)} reglas.")


def casos_demostracion(motor):
    titulo("CASOS DE DEMOSTRACIÓN")
    for i, (nombre, _, _) in enumerate(CASOS, 1):
        print(f"  {i:>2}) {nombre}")
    r = input("Elija un caso: ").strip()
    if r.isdigit() and 1 <= int(r) <= len(CASOS):
        nombre, hechos, _ = CASOS[int(r) - 1]
        print(f"\n{C.NEG}Caso: {nombre}{C.FIN}")
        mostrar_resultado(motor, motor.inferir(hechos), preguntar_explicacion=False)
    else:
        print(f"{C.ROJO}Opción no válida.{C.FIN}")


def main():
    preparar_consola()
    motor = MotorInferencia(REGLAS)
    titulo("SISTEMA EXPERTO - FALLAS DE CONECTIVIDAD EN LABORATORIOS USAT")
    while True:
        print(f"\n{C.NEG}MENÚ PRINCIPAL{C.FIN}")
        print("  1) Iniciar diagnóstico")
        print("  2) Ver base de conocimiento (reglas)")
        print("  3) Casos de demostración")
        print("  4) Salir")
        op = input("> ").strip()
        if op == "1":
            consultar(motor)
        elif op == "2":
            ver_base_conocimiento()
        elif op == "3":
            casos_demostracion(motor)
        elif op == "4":
            print("Hasta luego.")
            break
        else:
            print(f"{C.ROJO}Opción no válida.{C.FIN}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma finalizado.")
