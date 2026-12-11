# Conocimiento aportado por el experto (personal de TI de la USAT)

Esta es la etapa de **adquisición del conocimiento** del sistema experto: la información
obtenida en la entrevista con un empleado del área de TI se tradujo en preguntas y reglas.

| N.º | Lo que indicó el experto | Cómo se incorporó al sistema |
|---|---|---|
| 1 | Cada laboratorio tiene su propio nombre y su propia subred (10.10.10.x, 10.10.11.x...). Cada máquina tiene nombre e IP del 1 al 54. | Campos **Laboratorio** y **Equipo** en los datos del incidente. La pregunta de IP pide verificar una dirección 10.10.x.1 a 10.10.x.54. |
| 2 | Hay un switch administrable en cada laboratorio. | Las soluciones indican ingresar al switch administrable para revisar VLAN, uplink y puertos. |
| 3 | Las causas más frecuentes son: 1) cable desconectado y 2) problemas del switch (desconfiguración, a nivel de laboratorio). Antes de culpar al switch se revisa el conflicto de IP. | Nuevo atributo **frecuencia** en las reglas de diagnóstico: alta para cable suelto (R16) y switch desconfigurado (R35, R59); media para conflicto de IP (R30, R31). El orden de preguntas revisa cable → IP (conflicto) → switch. |
| 4 | Fallas de puerto: "no les ha pasado". | Las reglas de puerto (R26, R33, R58) se marcan con frecuencia **baja**. |
| 5 | Si cae toda la universidad, es el proveedor de internet (Claro / Movistar). | R41 y R56 nombran a los proveedores Claro / Movistar. |
| 6 | Si falla todo un laboratorio: infraestructura de red, switch o equipos quemados. | Nueva subpregunta **descarga** (¿hubo apagón o descarga eléctrica?) y nueva regla **R61**: switch y equipos quemados. |
| 7 | En el 2.º piso está toda la red: el cuarto de comunicaciones. | Las soluciones de uplink, núcleo, DHCP central y salida a internet indican revisar el cuarto de comunicaciones del 2.º piso (R28, R29, R34, R36, R42, R59, R60). |
| 8 | La universidad tiene intranet propia. Si se ve dentro pero no fuera, el problema está en la salida; si no hay en ninguno de los dos, es problema de switch. | Nueva subpregunta **intranet** (¿abre la intranet?) después del ping a 8.8.8.8, y nuevas reglas: **R58** (equipo), **R59** (laboratorio) y **R60** (campus). Las reglas de salida a internet (R37 a R42) ahora requieren que la intranet sí funcione. |

## Puntos por confirmar con el experto
- Si la universidad trabaja con ambos proveedores (Claro y Movistar) al mismo tiempo o con uno de respaldo.
- La lista de laboratorios con su subred, para que el sistema pueda verificar si la IP corresponde al laboratorio.
