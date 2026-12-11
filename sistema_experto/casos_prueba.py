"""Casos de demostración: (nombre, síntomas observados, regla de diagnóstico esperada)."""

_PC = {"alcance": "uno", "led_red": "encendido", "adaptador": "si"}
_LAB = {"alcance": "laboratorio", "parte_lab": "todos", "switch_luces": "encendidas"}
_NAV_OK = {"ip_equipo": "valida", "ping_gateway": "si", "ping_externo": "si", "resuelve_dns": "si"}

CASOS = [
    ("PC con patch cord dañado",
     {"alcance": "uno", "led_red": "apagado", "cable_suelto": "no", "otro_cable": "si"}, "R17"),
    ("PC con tarjeta de red dañada",
     {"alcance": "uno", "led_red": "apagado", "cable_suelto": "no", "otro_cable": "no",
      "otro_punto": "no"}, "R19"),
    ("Adaptador deshabilitado y congelado",
     {"alcance": "uno", "led_red": "encendido", "adaptador": "no", "congelado": "si"}, "R20"),
    ("Switch sin energía por UPS apagado",
     {"alcance": "laboratorio", "parte_lab": "todos", "switch_luces": "apagadas", "ups": "no"}, "R22"),
    ("Solo una fila del laboratorio sin internet",
     {"alcance": "laboratorio", "parte_lab": "zona"}, "R15"),
    ("Ámbito DHCP agotado en el laboratorio",
     {**_LAB, "ip_equipo": "apipa", "renovar": "falla", "algunos_con_ip": "si"}, "R27"),
    ("Conflicto por IP estática duplicada",
     {**_PC, "ip_equipo": "conflicto", "ip_estatica": "si"}, "R30"),
    ("Uplink del laboratorio desconectado",
     {**_LAB, "ip_equipo": "valida", "ping_gateway": "no", "uplink_luz": "no"}, "R34"),
    ("Internet bloqueado por evaluación",
     {**_LAB, "ip_equipo": "valida", "ping_gateway": "si", "ping_externo": "no", "intranet": "si",
      "examen": "si"}, "R39"),
    ("Campus sin internet (proveedor)",
     {"alcance": "campus", "mantenimiento": "no", "wifi_falla": "si", "ip_equipo": "valida",
      "ping_gateway": "si", "ping_externo": "no", "intranet": "si"}, "R41"),
    ("DNS manual incorrecto en una PC",
     {**_PC, "ip_equipo": "valida", "ping_gateway": "si", "ping_externo": "si", "resuelve_dns": "no",
      "dns_publico": "si", "dns_manual": "si"}, "R44"),
    ("Pila CMOS agotada",
     {**_PC, **_NAV_OK, "error_proxy": "no", "error_certificado": "si", "hora_reinicio": "si",
      "sitio_bloqueado": "no", "lentitud": "no"}, "R48"),
    ("Switch del laboratorio desconfigurado",
     {**_LAB, "ip_equipo": "valida", "ping_gateway": "si", "ping_externo": "no", "intranet": "no"}, "R59"),
    ("Switch quemado por descarga eléctrica",
     {"alcance": "laboratorio", "parte_lab": "todos", "switch_luces": "apagadas", "ups": "si",
      "otro_toma": "no", "descarga": "si"}, "R61"),
]
