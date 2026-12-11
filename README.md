# Sistema experto – Fallas de conectividad en laboratorios USAT

**Título:** Sistema experto basado en reglas para el diagnóstico de fallas de conectividad a internet en los laboratorios de cómputo de la USAT.
**Tipo:** basado en reglas de producción SI-ENTONCES con encadenamiento hacia adelante.

Proyecto del curso **Inteligencia Artificial** – Ingeniería de Sistemas y Computación, USAT (2026). Hecho en **Python** con interfaz en **Tkinter**, sin librerías externas.

![Diagnóstico](capturas/02_diagnostico.png)

## Características principales
- **61 reglas** y un árbol de **37 preguntas** (12 principales y 25 subpreguntas) que llevan a **48 diagnósticos** posibles, cada uno con su solución.
- **Motor de inferencia** propio con encadenamiento hacia adelante, conjunto conflicto y resolución por prioridad, especificidad y orden.
- **Módulo de explicación:** por qué se hace cada pregunta y cómo se llegó al diagnóstico (traza completa).
- **Editor de reglas** en la interfaz: añadir, modificar y eliminar reglas, guardadas en JSON.
- Conocimiento obtenido en una **entrevista con personal de TI** (ver `CONOCIMIENTO_EXPERTO.md`).
- **Pruebas unitarias** que recorren las 273 combinaciones de respuestas posibles.

## Cómo ejecutarlo en Visual Studio Code
1. Descomprime el zip y abre la carpeta en VS Code (`Archivo → Abrir carpeta`).
2. Ten instalada la extensión **Python** de Microsoft y Python 3.8 o superior. No requiere librerías externas.
3. Ejecuta con **F5** (configuración "Sistema experto (interfaz gráfica)") o en la terminal:
   ```
   python main.py        # interfaz gráfica
   python consola.py     # versión de consola
   ```
   La interfaz usa tkinter, que viene incluido con Python en Windows.
4. Pruebas unitarias: `python -m unittest -v` (o desde la pestaña *Testing* de VS Code).

## Estructura (componentes de un sistema experto)
| Archivo | Componente |
|---|---|
| `sistema_experto/base_conocimiento.py` | Base de conocimiento: árbol de 37 preguntas (12 principales y 25 subpreguntas) y 61 reglas |
| `sistema_experto/repositorio.py` | Guarda y carga las reglas desde `datos/reglas.json` |
| `datos/reglas.json` | Base de reglas actual (incluye las reglas añadidas o modificadas) |
| `sistema_experto/motor_inferencia.py` | Motor de inferencia (encadenamiento hacia adelante) y módulo de explicación |
| `main.py` / `gui.py` | Interfaz gráfica (tkinter): diagrama del recorrido de red, preguntas, memoria de trabajo, traza y explicación |
| `consola.py` | Interfaz alternativa por consola |
| `sistema_experto/casos_prueba.py` | Casos de demostración |
| `tests/test_motor.py` | Pruebas unitarias |
| `CONOCIMIENTO_EXPERTO.md` | Lo que aportó el personal de TI de la USAT y dónde se incorporó |
| `REGLAS.md` | Documentación de todas las reglas |

## Árbol de preguntas
Las 12 preguntas principales son generales (alcance, LED de red, adaptador, switch, IP, gateway, internet, DNS, navegador y lentitud).
Según lo que se responde, el sistema abre **subpreguntas** sobre esa respuesta, y estas pueden tener sus propias subpreguntas. Ejemplo:

```
2        ¿Cómo está el LED de red?                         → apagado
2.1        ¿El cable estaba suelto?                          → no
2.1.1        ¿Con otro cable se enciende el LED?             → no
2.1.1.1        ¿En otro punto de red se enciende el LED?     → sí   ⇒ R18: punto de red dañado
```

La interfaz muestra el número de cada pregunta, la rama de respuestas que llevó a la subpregunta y las respuestas en forma de árbol en la memoria de trabajo. Las pruebas recorren las 273 combinaciones posibles de respuestas y verifican que todas terminen en un diagnóstico.

## Funcionamiento
1. El técnico responde las preguntas principales y las subpreguntas que se van abriendo.
2. Las respuestas forman la **memoria de trabajo** (hechos iniciales).
3. En cada ciclo, el motor arma el **conjunto conflicto** (reglas cuyo SI se cumple), elige una por prioridad → especificidad → orden, la dispara y agrega sus conclusiones.
4. Se repite hasta que ninguna regla nueva se cumpla. Se muestran la traza, el diagnóstico y la solución.
5. **Explicación:** `[p]` durante una pregunta explica *por qué* se pregunta; al final se explica *cómo* se llegó al diagnóstico.

## Ejemplo de encadenamiento
`alcance = uno` → **R1** → `nivel_falla = equipo`
`nivel_falla = equipo` y `led_red = apagado` → **R4** → `capa_fisica = falla_enlace_equipo`
`capa_fisica = falla_enlace_equipo` → **R14** → *Cable de red desconectado o dañado*

## Añadir y modificar reglas
En la pestaña **Reglas**:
- **Añadir regla**: abre un formulario vacío con el siguiente código libre (R35, R36...).
- Seleccionar una regla de la lista la abre para **modificarla**; luego **Guardar regla**.
- **Eliminar regla** avisa si otras reglas dependen de un hecho que solo deduce esa regla.
- **Restaurar reglas originales** vuelve a las 61 reglas de `base_conocimiento.py`.

Los cambios se guardan en `datos/reglas.json`, así que se mantienen al cerrar el programa, y el motor de inferencia se recarga al instante.
Las condiciones (SI) pueden usar los síntomas que pregunta el sistema o cualquier hecho que deduzca una regla intermedia. Si una condición nunca podría cumplirse, el editor lo advierte antes de guardar.

## Capturas

| Subpreguntas | Editor de reglas |
|---|---|
| ![Subpreguntas](capturas/05_subpreguntas.png) | ![Editor de reglas](capturas/04_editor_reglas.png) |
| **Casos de prueba** | **Diagnóstico con intranet** |
| ![Casos](capturas/06_casos.png) | ![Intranet](capturas/07_intranet.png) |

## Autores
Proyecto en equipo del curso Inteligencia Artificial – USAT.

- Jeritza Motta Nima – [@JeritzaMotta](https://github.com/JeritzaMotta)
- José Chapoñan Silva
