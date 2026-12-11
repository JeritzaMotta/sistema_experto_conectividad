"""
BASE DE CONOCIMIENTO
====================
Sistema experto basado en reglas para el diagnóstico de fallas de
conectividad a internet en los laboratorios de cómputo de la USAT.

Contiene:
  * PREGUNTAS: árbol de preguntas. Cada pregunta principal, según la
    respuesta, abre SUBPREGUNTAS más específicas (campo `padre`), que a su
    vez pueden tener sus propias subpreguntas.
  * REGLAS: reglas de producción SI-ENTONCES.
      - R1  a R13 -> reglas intermedias (deducen hechos nuevos).
      - R14 a R61 -> reglas de diagnóstico; usan las respuestas de las
                     subpreguntas para llegar a una causa concreta.

Parte del conocimiento proviene de la entrevista con el personal de TI de
la USAT (ver CONOCIMIENTO_EXPERTO.md): subredes por laboratorio, switch
administrable, causas más frecuentes, prueba de la intranet, proveedores
de internet y cuarto de comunicaciones del 2.º piso.
"""
from dataclasses import dataclass, field
from typing import Callable, Dict, Optional, Tuple

VERSION_BASE = 3  # cambia cuando se reestructura la base predeterminada


# ---------------------------------------------------------------------------
# Estructuras de datos
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Pregunta:
    hecho: str                                   # nombre del hecho que se llena
    texto: str                                   # pregunta mostrada al usuario
    opciones: Tuple[Tuple[str, str], ...]        # (valor interno, etiqueta)
    ayuda: str = ""
    # Solo se pregunta si tiene sentido según las respuestas anteriores
    mostrar_si: Callable[[Dict[str, str]], bool] = lambda h: True
    padre: Optional[str] = None                  # hecho de la pregunta de la que depende


@dataclass(frozen=True)
class Regla:
    id: str
    nombre: str
    si: Dict[str, str]                                       # antecedente (AND)
    entonces: Dict[str, str] = field(default_factory=dict)   # hechos deducidos
    diagnostico: Optional[str] = None                        # conclusión final
    solucion: Tuple[str, ...] = ()
    prioridad: int = 0                                       # resolución de conflictos
    frecuencia: Optional[str] = None                         # alta / media / baja según TI

    @property
    def es_diagnostico(self) -> bool:
        return self.diagnostico is not None

    @property
    def no_es_falla(self) -> bool:
        d = (self.diagnostico or "").lower()
        return "no es una falla" in d or d.startswith("no ")

    def como_texto(self) -> str:
        condicion = " Y ".join(f"{h} = {v}" for h, v in self.si.items())
        if self.es_diagnostico:
            conclusion = f"DIAGNÓSTICO = «{self.diagnostico}»"
        else:
            conclusion = " Y ".join(f"{h} = {v}" for h, v in self.entonces.items())
        return f"{self.id}: SI {condicion} ENTONCES {conclusion}"


# ---------------------------------------------------------------------------
# Árbol de preguntas
# ---------------------------------------------------------------------------
SI_NO = (("si", "Sí"), ("no", "No"))


def _sigue(h: Dict[str, str]) -> bool:
    """Falso cuando una respuesta anterior ya cerró el caso."""
    return h.get("mantenimiento") != "si" and h.get("parte_lab") != "zona"


def _sin_falla_fisica(h: Dict[str, str]) -> bool:
    return (_sigue(h) and h.get("led_red") != "apagado"
            and h.get("switch_luces") != "apagadas" and h.get("adaptador") != "no")


PREGUNTAS: Tuple[Pregunta, ...] = (
    # ---------------- 1. Alcance de la falla ----------------
    Pregunta("alcance", "¿Cuántos equipos están sin internet?",
             (("uno", "Solo un equipo"),
              ("laboratorio", "Varios o todos los equipos de ESTE laboratorio"),
              ("campus", "Este y otros laboratorios (todo el campus)")),
             ayuda="Pruebe en 2 o 3 equipos del mismo laboratorio y en uno de un laboratorio vecino."),
    Pregunta("mantenimiento", "¿La Dirección de TI anunció un mantenimiento o corte programado para hoy?",
             SI_NO, ayuda="Revise el correo institucional o consulte con el personal de soporte.",
             mostrar_si=lambda h: h.get("alcance") == "campus", padre="alcance"),
    Pregunta("wifi_falla", "¿El Wi-Fi institucional también está sin internet?",
             SI_NO, ayuda="Pruebe con un celular conectado a la red Wi-Fi de la universidad.",
             mostrar_si=lambda h: h.get("alcance") == "campus" and h.get("mantenimiento") == "no",
             padre="alcance"),
    Pregunta("parte_lab", "¿Fallan todos los equipos del laboratorio o solo los de una zona (una fila o mesa)?",
             (("todos", "Todos los equipos del laboratorio"),
              ("zona", "Solo una fila, mesa o zona")),
             mostrar_si=lambda h: h.get("alcance") == "laboratorio", padre="alcance"),

    # ---------------- 2. Enlace físico del equipo ----------------
    Pregunta("led_red", "¿Cómo está el LED del puerto de red del equipo (o el ícono de red de Windows)?",
             (("encendido", "LED encendido / ícono de red normal"),
              ("apagado", "LED apagado / ícono con X 'cable de red desconectado'")),
             ayuda="Revise la parte trasera del CPU, junto al conector RJ-45.",
             mostrar_si=lambda h: h.get("alcance") == "uno"),
    Pregunta("cable_suelto", "Al revisar el cable de red, ¿estaba suelto o desconectado en algún extremo?",
             SI_NO, ayuda="Retire el cable del CPU y de la roseta y vuelva a conectarlo hasta oír el clic.",
             mostrar_si=lambda h: h.get("led_red") == "apagado", padre="led_red"),
    Pregunta("otro_cable", "Cambie el cable por uno que funcione en otro equipo. ¿Se enciende el LED?",
             SI_NO, mostrar_si=lambda h: h.get("cable_suelto") == "no", padre="cable_suelto"),
    Pregunta("otro_punto", "Conecte el equipo a otro punto de red (roseta) que funcione. ¿Se enciende el LED?",
             SI_NO, mostrar_si=lambda h: h.get("otro_cable") == "no", padre="otro_cable"),

    # ---------------- 3. Adaptador de red ----------------
    Pregunta("adaptador", "En 'Conexiones de red' (Win + R → ncpa.cpl), ¿el adaptador Ethernet está habilitado?",
             (("si", "Sí, está habilitado"), ("no", "No, aparece como 'Deshabilitado'")),
             mostrar_si=lambda h: h.get("alcance") == "uno" and h.get("led_red") == "encendido"),
    Pregunta("congelado", "¿El equipo tiene un software de congelamiento activo (Deep Freeze u otro)?",
             SI_NO, ayuda="Suele verse como un ícono junto al reloj de Windows.",
             mostrar_si=lambda h: h.get("adaptador") == "no", padre="adaptador"),

    # ---------------- 4. Switch del laboratorio ----------------
    Pregunta("switch_luces", "¿Cómo están las luces del switch del laboratorio?",
             (("encendidas", "Encendidas y parpadeando"), ("apagadas", "Apagadas / sin energía")),
             ayuda="El switch suele estar en el gabinete o rack del laboratorio.",
             mostrar_si=lambda h: h.get("parte_lab") == "todos"),
    Pregunta("ups", "¿El UPS o estabilizador del gabinete está encendido?",
             SI_NO, mostrar_si=lambda h: h.get("switch_luces") == "apagadas", padre="switch_luces"),
    Pregunta("otro_toma", "Conecte el switch directamente a otro tomacorriente que funcione. ¿Enciende?",
             SI_NO, mostrar_si=lambda h: h.get("ups") == "si", padre="ups"),
    Pregunta("descarga", "¿Hubo recientemente un apagón, tormenta o descarga eléctrica en el laboratorio?",
             SI_NO, ayuda="Pregunte al personal o revise si otros equipos del laboratorio tampoco encienden.",
             mostrar_si=lambda h: h.get("otro_toma") == "no", padre="otro_toma"),

    # ---------------- 5. Dirección IP ----------------
    Pregunta("ip_equipo", "Ejecute 'ipconfig' en CMD. ¿Qué dirección IPv4 tiene el equipo?",
             (("valida", "Una IP de la subred del laboratorio (10.10.x.1 a 10.10.x.54)"),
              ("apipa", "169.254.x.x (IP automática APIPA)"),
              ("conflicto", "Windows avisa de un conflicto de dirección IP")),
             ayuda="Busque la línea 'Dirección IPv4' del adaptador Ethernet. Cada laboratorio tiene su propia "
                   "subred (por ejemplo 10.10.10.x o 10.10.11.x) y cada máquina un número del 1 al 54.",
             mostrar_si=_sin_falla_fisica),
    Pregunta("renovar", "Ejecute 'ipconfig /release' y luego 'ipconfig /renew'. ¿Qué ocurre?",
             (("ok", "Obtiene una IP válida"), ("falla", "Da error o vuelve a 169.254.x.x")),
             mostrar_si=lambda h: h.get("ip_equipo") == "apipa", padre="ip_equipo"),
    Pregunta("algunos_con_ip", "¿Algunos equipos del laboratorio sí obtuvieron una IP válida?",
             SI_NO, mostrar_si=lambda h: h.get("renovar") == "falla" and h.get("alcance") == "laboratorio",
             padre="renovar"),
    Pregunta("ip_estatica", "¿Este equipo tiene la IP configurada manualmente (estática)?",
             SI_NO, ayuda="ncpa.cpl → Ethernet → Propiedades → Protocolo de Internet versión 4.",
             mostrar_si=lambda h: h.get("ip_equipo") == "conflicto", padre="ip_equipo"),

    # ---------------- 6. Puerta de enlace ----------------
    Pregunta("ping_gateway",
             "Ejecute 'ping <puerta de enlace>' (dato 'Puerta de enlace predeterminada' de ipconfig). ¿Responde?",
             (("si", "Sí, hay respuesta"), ("no", "No (tiempo de espera agotado / host inaccesible)")),
             mostrar_si=lambda h: _sigue(h) and h.get("ip_equipo") == "valida"),
    Pregunta("config_manual", "¿La IP, máscara y puerta de enlace del equipo fueron puestas manualmente?",
             SI_NO, ayuda="ncpa.cpl → Ethernet → Propiedades → Protocolo de Internet versión 4.",
             mostrar_si=lambda h: h.get("ping_gateway") == "no" and h.get("alcance") == "uno",
             padre="ping_gateway"),
    Pregunta("uplink_luz", "En el switch del laboratorio, ¿está encendida la luz del puerto de subida (uplink)?",
             SI_NO, ayuda="Es el puerto que conecta el switch del laboratorio con el resto de la red.",
             mostrar_si=lambda h: h.get("ping_gateway") == "no" and h.get("alcance") == "laboratorio",
             padre="ping_gateway"),

    # ---------------- 7. Salida a internet ----------------
    Pregunta("ping_externo", "Ejecute 'ping 8.8.8.8'. ¿Responde?",
             (("si", "Sí, hay respuesta"), ("no", "No hay respuesta")),
             mostrar_si=lambda h: h.get("ping_gateway") == "si"),
    Pregunta("intranet", "¿Puede abrir la intranet o los sistemas internos de la universidad?",
             (("si", "Sí, la intranet funciona (se ve dentro pero no fuera)"),
              ("no", "No, tampoco funciona la intranet")),
             ayuda="La universidad tiene su intranet propia. Si funciona por dentro pero no por fuera, el problema "
                   "está en la salida a internet; si no funciona ninguna, el problema es del switch.",
             mostrar_si=lambda h: h.get("ping_externo") == "no", padre="ping_externo"),
    Pregunta("firewall_local", "Desactive por un momento el firewall o antivirus del equipo. ¿Ahora responde 'ping 8.8.8.8'?",
             SI_NO, ayuda="Vuelva a activarlo después de la prueba.",
             mostrar_si=lambda h: h.get("intranet") == "si" and h.get("alcance") == "uno",
             padre="intranet"),
    Pregunta("examen", "¿Hay un examen o evaluación en curso en el laboratorio?",
             SI_NO,
             mostrar_si=lambda h: h.get("intranet") == "si" and h.get("alcance") == "laboratorio",
             padre="intranet"),

    # ---------------- 8. DNS ----------------
    Pregunta("resuelve_dns", "Ejecute 'nslookup www.google.com'. ¿Devuelve una dirección IP?",
             (("si", "Sí, devuelve una IP"), ("no", "No (error, tiempo agotado o 'servidor desconocido')")),
             mostrar_si=lambda h: h.get("ping_externo") == "si"),
    Pregunta("dns_publico", "Ejecute 'nslookup www.google.com 8.8.8.8'. ¿Devuelve una dirección IP?",
             SI_NO, ayuda="Así se consulta directamente al DNS público de Google en lugar del configurado.",
             mostrar_si=lambda h: h.get("resuelve_dns") == "no", padre="resuelve_dns"),
    Pregunta("dns_manual", "En 'ipconfig /all', ¿los servidores DNS fueron puestos a mano (no son los de la universidad)?",
             SI_NO, mostrar_si=lambda h: h.get("dns_publico") == "si", padre="dns_publico"),

    # ---------------- 9. Navegador ----------------
    Pregunta("error_proxy",
             "¿El navegador muestra 'No se puede conectar al servidor proxy' (ERR_PROXY_CONNECTION_FAILED)?",
             SI_NO, mostrar_si=lambda h: h.get("resuelve_dns") == "si"),
    Pregunta("proxy_manual", "En Configuración → Red e Internet → Proxy, ¿hay un proxy manual activado?",
             SI_NO, mostrar_si=lambda h: h.get("error_proxy") == "si", padre="error_proxy"),
    Pregunta("error_certificado",
             "¿Las páginas HTTPS dan error de certificado (ERR_CERT_DATE_INVALID) y la fecha/hora del equipo es incorrecta?",
             SI_NO, mostrar_si=lambda h: h.get("resuelve_dns") == "si"),
    Pregunta("hora_reinicio", "¿La fecha y hora vuelven a desajustarse cada vez que se reinicia el equipo?",
             SI_NO, mostrar_si=lambda h: h.get("error_certificado") == "si", padre="error_certificado"),
    Pregunta("sitio_bloqueado",
             "¿Solo algunas páginas no cargan y aparece un aviso de bloqueo del filtro de contenidos de la universidad?",
             SI_NO, mostrar_si=lambda h: h.get("resuelve_dns") == "si"),

    # ---------------- 10. Lentitud ----------------
    Pregunta("lentitud", "¿Internet funciona pero de forma extremadamente lenta?",
             SI_NO, mostrar_si=lambda h: h.get("resuelve_dns") == "si"),
    Pregunta("proceso_red", "En Administrador de tareas → Rendimiento → Red, ¿algún proceso usa casi toda la red?",
             SI_NO, ayuda="Ctrl + Shift + Esc abre el Administrador de tareas; la pestaña Procesos tiene la columna Red.",
             mostrar_si=lambda h: h.get("lentitud") == "si" and h.get("alcance") == "uno", padre="lentitud"),
    Pregunta("uso_masivo", "¿Hay muchos estudiantes viendo video o descargando archivos al mismo tiempo?",
             SI_NO, mostrar_si=lambda h: h.get("lentitud") == "si" and h.get("alcance") == "laboratorio",
             padre="lentitud"),
    Pregunta("hora_pico", "¿La lentitud ocurre en horas de mayor uso (cambio de clase, mediodía)?",
             SI_NO, mostrar_si=lambda h: h.get("lentitud") == "si" and h.get("alcance") == "campus",
             padre="lentitud"),
)


# ---------------------------------------------------------------------------
# Reglas de producción
# ---------------------------------------------------------------------------
P_INTERMEDIA = 200   # las reglas intermedias se disparan antes que los diagnósticos


def _d(rid, nombre, si, diagnostico, solucion, prioridad, frecuencia=None):
    return Regla(rid, nombre, si, diagnostico=diagnostico, solucion=tuple(solucion), prioridad=prioridad,
                 frecuencia=frecuencia)


REGLAS: Tuple[Regla, ...] = (
    # ======================= REGLAS INTERMEDIAS =======================
    Regla("R1", "Falla aislada en un equipo",
          si={"alcance": "uno"}, entonces={"nivel_falla": "equipo"}, prioridad=P_INTERMEDIA),
    Regla("R2", "Falla a nivel de laboratorio",
          si={"alcance": "laboratorio"}, entonces={"nivel_falla": "laboratorio"}, prioridad=P_INTERMEDIA),
    Regla("R3", "Falla a nivel de campus",
          si={"alcance": "campus"}, entonces={"nivel_falla": "campus"}, prioridad=P_INTERMEDIA),
    Regla("R4", "Sin enlace físico en el equipo",
          si={"nivel_falla": "equipo", "led_red": "apagado"},
          entonces={"capa_fisica": "falla_enlace_equipo"}, prioridad=P_INTERMEDIA),
    Regla("R5", "Switch del laboratorio sin funcionamiento",
          si={"nivel_falla": "laboratorio", "switch_luces": "apagadas"},
          entonces={"capa_fisica": "falla_switch"}, prioridad=P_INTERMEDIA),
    Regla("R6", "Equipo sin respuesta del DHCP",
          si={"ip_equipo": "apipa"}, entonces={"direccionamiento": "sin_dhcp"}, prioridad=P_INTERMEDIA),
    Regla("R7", "Dirección IP duplicada",
          si={"ip_equipo": "conflicto"}, entonces={"direccionamiento": "ip_duplicada"}, prioridad=P_INTERMEDIA),
    Regla("R8", "Red local operativa",
          si={"ip_equipo": "valida", "ping_gateway": "si"},
          entonces={"red_local": "ok"}, prioridad=P_INTERMEDIA),
    Regla("R9", "Red local con falla",
          si={"ip_equipo": "valida", "ping_gateway": "no"},
          entonces={"red_local": "falla"}, prioridad=P_INTERMEDIA),
    Regla("R10", "Salida a internet operativa",
          si={"red_local": "ok", "ping_externo": "si"},
          entonces={"salida_internet": "ok"}, prioridad=P_INTERMEDIA),
    Regla("R11", "Sin salida a internet",
          si={"red_local": "ok", "ping_externo": "no"},
          entonces={"salida_internet": "falla"}, prioridad=P_INTERMEDIA),
    Regla("R12", "Resolución de nombres con falla",
          si={"salida_internet": "ok", "resuelve_dns": "no"},
          entonces={"resolucion_nombres": "falla"}, prioridad=P_INTERMEDIA),
    Regla("R13", "Resolución de nombres operativa",
          si={"salida_internet": "ok", "resuelve_dns": "si"},
          entonces={"resolucion_nombres": "ok"}, prioridad=P_INTERMEDIA),

    # ======================= ALCANCE =======================
    _d("R14", "Diagnóstico: corte programado",
       {"nivel_falla": "campus", "mantenimiento": "si"},
       "Corte programado por la Dirección de TI (no es una falla)",
       ["Esperar a que termine el mantenimiento anunciado.",
        "Si se extiende más de lo previsto, consultar a la Dirección de TI."], 120),
    _d("R15", "Diagnóstico: zona del laboratorio",
       {"nivel_falla": "laboratorio", "parte_lab": "zona"},
       "Falla en el switch secundario o en el cableado que alimenta esa zona del laboratorio",
       ["Ubicar el switch pequeño o la canaleta que da servicio a esa fila o mesa.",
        "Verificar que el switch secundario tenga energía y luces en sus puertos.",
        "Revisar el cable que une ese switch con el switch principal del laboratorio."], 110),

    # ======================= ENLACE FÍSICO DEL EQUIPO =======================
    _d("R16", "Diagnóstico: cable suelto",
       {"capa_fisica": "falla_enlace_equipo", "cable_suelto": "si"},
       "Cable de red suelto o desconectado",
       ["Conectar firmemente el cable en el CPU y en la roseta hasta oír el clic.",
        "Si la pestaña del conector está rota, reemplazar el patch cord."], 100, "alta"),
    _d("R17", "Diagnóstico: patch cord dañado",
       {"capa_fisica": "falla_enlace_equipo", "cable_suelto": "no", "otro_cable": "si"},
       "Patch cord (cable de red) dañado",
       ["Dejar instalado el cable que funcionó.",
        "Desechar o etiquetar el cable dañado para que no se vuelva a usar."], 100),
    _d("R18", "Diagnóstico: punto de red dañado",
       {"capa_fisica": "falla_enlace_equipo", "otro_cable": "no", "otro_punto": "si"},
       "Punto de red (roseta) o cableado de pared defectuoso",
       ["Dejar el equipo conectado al punto de red que funciona.",
        "Reportar el punto dañado a la Dirección de TI para certificar o reponer el cableado."], 100),
    _d("R19", "Diagnóstico: tarjeta de red",
       {"capa_fisica": "falla_enlace_equipo", "otro_cable": "no", "otro_punto": "no"},
       "Tarjeta de red del equipo dañada o sin driver",
       ["Revisar en el Administrador de dispositivos si la tarjeta aparece con advertencia.",
        "Reinstalar o actualizar el driver de la tarjeta de red.",
        "Si no se detecta, instalar una tarjeta de red USB o PCI de reemplazo."], 100),

    # ======================= ADAPTADOR =======================
    _d("R20", "Diagnóstico: adaptador deshabilitado y congelado",
       {"nivel_falla": "equipo", "adaptador": "no", "congelado": "si"},
       "Adaptador de red deshabilitado y guardado así por el software de congelamiento",
       ["Descongelar el equipo (modo mantenimiento).",
        "Habilitar el adaptador en ncpa.cpl → clic derecho sobre Ethernet → Habilitar.",
        "Reiniciar y volver a congelar el equipo."], 95),
    _d("R21", "Diagnóstico: adaptador deshabilitado",
       {"nivel_falla": "equipo", "adaptador": "no", "congelado": "no"},
       "Adaptador de red deshabilitado manualmente",
       ["Abrir ncpa.cpl → clic derecho sobre Ethernet → Habilitar.",
        "Revisar si el usuario tiene permisos para deshabilitarlo y restringirlos si es necesario."], 95),

    # ======================= SWITCH DEL LABORATORIO =======================
    _d("R22", "Diagnóstico: UPS apagado",
       {"capa_fisica": "falla_switch", "ups": "no"},
       "Corte de energía en el gabinete: UPS o estabilizador apagado",
       ["Encender el UPS o estabilizador y verificar que tenga carga.",
        "Si no enciende, conectar el switch temporalmente a la red eléctrica y reportar el UPS."], 100),
    _d("R23", "Diagnóstico: tomacorriente",
       {"capa_fisica": "falla_switch", "ups": "si", "otro_toma": "si"},
       "Tomacorriente o regleta del gabinete dañados",
       ["Dejar el switch conectado al tomacorriente que funciona.",
        "Reportar la regleta o el tomacorriente dañado a mantenimiento."], 100),
    _d("R24", "Diagnóstico: fuente del switch",
       {"capa_fisica": "falla_switch", "ups": "si", "otro_toma": "no", "descarga": "no"},
       "Fuente de poder del switch dañada",
       ["Reemplazar el switch por uno de respaldo.",
        "Reportar el equipo dañado a la Dirección de TI para garantía o reparación."], 100),

    # ======================= DHCP =======================
    _d("R25", "Diagnóstico: concesión DHCP atascada",
       {"direccionamiento": "sin_dhcp", "renovar": "ok"},
       "Concesión DHCP vencida o atascada; se resolvió al renovar la IP",
       ["La renovación ya solucionó el problema.",
        "Si vuelve a ocurrir, revisar el tiempo de concesión en el servidor DHCP."], 90),
    _d("R26", "Diagnóstico: puerto sin DHCP",
       {"nivel_falla": "equipo", "direccionamiento": "sin_dhcp", "renovar": "falla"},
       "El puerto del switch no entrega DHCP al equipo (VLAN incorrecta o puerto bloqueado)",
       ["Conectar el equipo a otro puerto del switch para confirmar.",
        "Revisar en el switch administrable la VLAN del puerto y si tiene seguridad de puerto activada."], 90, "baja"),
    _d("R27", "Diagnóstico: ámbito DHCP agotado",
       {"nivel_falla": "laboratorio", "direccionamiento": "sin_dhcp", "renovar": "falla",
        "algunos_con_ip": "si"},
       "Ámbito DHCP del laboratorio agotado: no quedan direcciones libres",
       ["Revisar las concesiones activas del ámbito en el servidor DHCP.",
        "Reducir el tiempo de concesión o ampliar el rango de direcciones."], 90),
    _d("R28", "Diagnóstico: DHCP no llega al laboratorio",
       {"nivel_falla": "laboratorio", "direccionamiento": "sin_dhcp", "renovar": "falla",
        "algunos_con_ip": "no"},
       "Las solicitudes DHCP no salen del laboratorio (uplink, VLAN o relay DHCP mal configurados)",
       ["Verificar el puerto uplink y la VLAN del switch del laboratorio.",
        "Revisar la configuración del relay DHCP (ip helper) en el cuarto de comunicaciones del 2.º piso."], 90),
    _d("R29", "Diagnóstico: DHCP central",
       {"nivel_falla": "campus", "direccionamiento": "sin_dhcp", "renovar": "falla"},
       "Servidor DHCP central caído o inaccesible",
       ["Escalar de inmediato a la Dirección de TI (afecta a todo el campus).",
        "Revisar el servidor DHCP en el cuarto de comunicaciones del 2.º piso.",
        "Mientras tanto, asignar IP estática temporal solo a equipos críticos."], 90),

    # ======================= CONFLICTO DE IP =======================
    _d("R30", "Diagnóstico: IP estática duplicada",
       {"direccionamiento": "ip_duplicada", "ip_estatica": "si"},
       "IP estática de este equipo duplicada con otro dispositivo",
       ["Cambiar el equipo a 'Obtener una dirección IP automáticamente'.",
        "Si necesita IP fija, solicitar una reserva DHCP en vez de configurarla a mano.",
        "Recuerde que cada máquina del laboratorio tiene asignado su número (1 a 54) dentro de la subred."], 85, "media"),
    _d("R31", "Diagnóstico: estática dentro del rango DHCP",
       {"direccionamiento": "ip_duplicada", "ip_estatica": "no"},
       "Otro dispositivo usa de forma manual una IP que también entrega el DHCP",
       ["Identificar el dispositivo con 'arp -a' o en la tabla del switch.",
        "Configurarlo por DHCP o excluir su IP del rango del servidor DHCP."], 85, "media"),

    # ======================= PUERTA DE ENLACE =======================
    _d("R32", "Diagnóstico: configuración manual errónea",
       {"nivel_falla": "equipo", "red_local": "falla", "config_manual": "si"},
       "IP estática con máscara o puerta de enlace incorrectas",
       ["Comparar 'ipconfig /all' con un equipo vecino que funcione.",
        "Volver a 'Obtener una dirección IP automáticamente'."], 80),
    _d("R33", "Diagnóstico: puerto con errores",
       {"nivel_falla": "equipo", "red_local": "falla", "config_manual": "no"},
       "Puerto del switch con errores o en una VLAN distinta a la del laboratorio",
       ["Conectar el equipo a otro puerto del switch.",
        "Revisar los contadores de errores y la VLAN del puerto en el switch administrable."], 80, "baja"),
    _d("R34", "Diagnóstico: uplink desconectado",
       {"nivel_falla": "laboratorio", "red_local": "falla", "uplink_luz": "no"},
       "Cable o fibra del uplink del laboratorio desconectado o dañado",
       ["Revisar el cable o fibra que une el switch del laboratorio con la red de distribución.",
        "Reemplazar el patch cord o el transceptor (SFP) del uplink.",
        "Si el cable llega hasta el cuarto de comunicaciones del 2.º piso, revisar también ese extremo."], 80),
    _d("R35", "Diagnóstico: uplink mal configurado",
       {"nivel_falla": "laboratorio", "red_local": "falla", "uplink_luz": "si"},
       "Switch del laboratorio desconfigurado: uplink con VLAN o enlace troncal mal configurados",
       ["Ingresar al switch administrable y verificar que el uplink esté como troncal y permita la VLAN "
        "(subred) del laboratorio.",
        "Restaurar la última configuración respaldada del switch.",
        "Reportar a la Dirección de TI si hubo cambios recientes en la configuración."], 80, "alta"),
    _d("R36", "Diagnóstico: núcleo de red",
       {"nivel_falla": "campus", "red_local": "falla"},
       "Falla en el núcleo de la red del campus (switch core / router)",
       ["Escalar a la Dirección de TI.",
        "Revisar los equipos del cuarto de comunicaciones del 2.º piso, donde está toda la red."], 80),

    # ======================= SALIDA A INTERNET =======================
    _d("R37", "Diagnóstico: firewall local",
       {"nivel_falla": "equipo", "salida_internet": "falla", "intranet": "si", "firewall_local": "si"},
       "Firewall o antivirus del equipo bloqueando el tráfico saliente",
       ["Restablecer la configuración del firewall de Windows a valores predeterminados.",
        "Revisar las reglas del antivirus y volver a activarlo."], 70),
    _d("R38", "Diagnóstico: equipo bloqueado en la red",
       {"nivel_falla": "equipo", "salida_internet": "falla", "intranet": "si", "firewall_local": "no"},
       "La IP o MAC del equipo está bloqueada en el firewall de la universidad",
       ["Anotar el nombre del equipo, su IP y su MAC ('ipconfig /all').",
        "Solicitar a la Dirección de TI que revise si el equipo está en una lista de bloqueo."], 70),
    _d("R39", "Diagnóstico: bloqueo por evaluación",
       {"nivel_falla": "laboratorio", "salida_internet": "falla", "intranet": "si", "examen": "si"},
       "Internet bloqueado durante la evaluación (no es una falla)",
       ["Confirmar con el docente el horario del bloqueo.",
        "El acceso se restablece al terminar la evaluación."], 70),
    _d("R40", "Diagnóstico: ACL mal aplicada",
       {"nivel_falla": "laboratorio", "salida_internet": "falla", "intranet": "si", "examen": "no"},
       "Regla de firewall o ACL bloqueando por error la salida del laboratorio",
       ["Solicitar a la Dirección de TI revisar las reglas aplicadas a la VLAN del laboratorio.",
        "Verificar si quedó activo un bloqueo de una evaluación anterior."], 70),
    _d("R41", "Diagnóstico: proveedor de internet",
       {"nivel_falla": "campus", "salida_internet": "falla", "intranet": "si", "wifi_falla": "si"},
       "Caída del servicio del proveedor de internet (Claro / Movistar) o del firewall perimetral",
       ["Confirmar con la Dirección de TI qué enlace está caído (Claro o Movistar).",
        "Reportar la incidencia al proveedor con la hora de inicio.",
        "Mientras tanto, la intranet sigue disponible porque la red interna funciona."], 70, "media"),
    _d("R42", "Diagnóstico: salida de la red cableada",
       {"nivel_falla": "campus", "salida_internet": "falla", "intranet": "si", "wifi_falla": "no"},
       "Falla en el router o firewall que da salida a la red cableada de los laboratorios",
       ["Informar a la Dirección de TI que el Wi-Fi funciona pero la red cableada no.",
        "Revisar en el cuarto de comunicaciones del 2.º piso las rutas y reglas del firewall para las "
        "subredes de los laboratorios."], 70),

    # ======================= DNS =======================
    _d("R43", "Diagnóstico: DNS bloqueado",
       {"resolucion_nombres": "falla", "dns_publico": "no"},
       "Un firewall está bloqueando las consultas DNS (puerto 53)",
       ["Reportar a la Dirección de TI que ningún servidor DNS responde desde el equipo.",
        "Revisar el firewall local por si bloquea el puerto 53."], 60),
    _d("R44", "Diagnóstico: DNS manual incorrecto",
       {"resolucion_nombres": "falla", "dns_publico": "si", "dns_manual": "si"},
       "DNS configurado manualmente con un servidor que no responde",
       ["Cambiar a 'Obtener la dirección del servidor DNS automáticamente'.",
        "Ejecutar 'ipconfig /flushdns'."], 60),
    _d("R45", "Diagnóstico: DNS de la universidad",
       {"resolucion_nombres": "falla", "dns_publico": "si", "dns_manual": "no"},
       "Servidor DNS de la universidad caído o sin respuesta",
       ["Reportar el servidor DNS a la Dirección de TI.",
        "Como medida temporal, configurar un DNS público en los equipos críticos."], 60),

    # ======================= NAVEGADOR =======================
    _d("R46", "Diagnóstico: proxy manual",
       {"resolucion_nombres": "ok", "error_proxy": "si", "proxy_manual": "si"},
       "Proxy manual configurado en Windows (configuración antigua o malware)",
       ["Desactivar el proxy manual en Configuración → Red e Internet → Proxy.",
        "Ejecutar 'netsh winhttp reset proxy' y un análisis antivirus."], 50),
    _d("R47", "Diagnóstico: proxy del navegador",
       {"resolucion_nombres": "ok", "error_proxy": "si", "proxy_manual": "no"},
       "El navegador o una extensión fuerza un proxy propio",
       ["Revisar la configuración de proxy del navegador (Firefox tiene la suya).",
        "Desactivar extensiones de VPN o proxy."], 50),
    _d("R48", "Diagnóstico: pila CMOS",
       {"resolucion_nombres": "ok", "error_certificado": "si", "hora_reinicio": "si"},
       "Pila CMOS de la placa base agotada (la hora se pierde al reiniciar)",
       ["Reemplazar la pila CR2032 de la placa base.",
        "Ajustar la fecha y hora en la BIOS y en Windows."], 45),
    _d("R49", "Diagnóstico: sincronización de hora",
       {"resolucion_nombres": "ok", "error_certificado": "si", "hora_reinicio": "no"},
       "Sincronización automática de hora (NTP) desactivada",
       ["Activar 'Establecer la hora automáticamente' en Configuración → Hora.",
        "Ejecutar 'w32tm /resync' como administrador."], 45),
    _d("R50", "Diagnóstico: filtro de contenidos",
       {"resolucion_nombres": "ok", "sitio_bloqueado": "si"},
       "El sitio está bloqueado por la política de filtrado de la universidad (no es una falla)",
       ["Si el sitio es necesario para una clase, solicitar el desbloqueo a la Dirección de TI."], 40),

    # ======================= LENTITUD =======================
    _d("R51", "Diagnóstico: proceso que consume la red",
       {"resolucion_nombres": "ok", "lentitud": "si", "nivel_falla": "equipo", "proceso_red": "si"},
       "Un proceso consume el ancho de banda del equipo (actualizaciones, descargas o malware)",
       ["Identificar el proceso en el Administrador de tareas y pausarlo o cerrarlo.",
        "Si es desconocido, ejecutar un análisis antivirus."], 30),
    _d("R52", "Diagnóstico: velocidad de la tarjeta",
       {"resolucion_nombres": "ok", "lentitud": "si", "nivel_falla": "equipo", "proceso_red": "no"},
       "La tarjeta de red negocia a baja velocidad (10/100 Mbps) o tiene el driver desactualizado",
       ["Revisar la velocidad del enlace en ncpa.cpl → Ethernet → Estado.",
        "Cambiar el patch cord (un cable dañado reduce la velocidad) y actualizar el driver."], 30),
    _d("R53", "Diagnóstico: uso masivo",
       {"resolucion_nombres": "ok", "lentitud": "si", "nivel_falla": "laboratorio", "uso_masivo": "si"},
       "Saturación del ancho de banda del laboratorio por uso masivo",
       ["Pedir que se pausen descargas y videos que no sean de la clase.",
        "Solicitar a la Dirección de TI aplicar control de ancho de banda (QoS)."], 30),
    _d("R54", "Diagnóstico: bucle de red",
       {"resolucion_nombres": "ok", "lentitud": "si", "nivel_falla": "laboratorio", "uso_masivo": "no"},
       "Posible bucle de red o tormenta de broadcast en el switch del laboratorio",
       ["Buscar cables conectados con ambos extremos al mismo switch.",
        "Revisar si las luces del switch parpadean todas al mismo ritmo, señal de tormenta de broadcast."], 30),
    _d("R55", "Diagnóstico: horas pico",
       {"resolucion_nombres": "ok", "lentitud": "si", "nivel_falla": "campus", "hora_pico": "si"},
       "Saturación del enlace a internet del campus en horas pico",
       ["Reportar a la Dirección de TI para evaluar ampliar el ancho de banda contratado."], 30),
    _d("R56", "Diagnóstico: proveedor lento",
       {"resolucion_nombres": "ok", "lentitud": "si", "nivel_falla": "campus", "hora_pico": "no"},
       "Degradación del servicio del proveedor de internet (Claro / Movistar)",
       ["Hacer pruebas de velocidad en distintos horarios y guardarlas como evidencia.",
        "Reportar al ISP a través de la Dirección de TI."], 30),
    _d("R57", "Diagnóstico: sin falla de red",
       {"resolucion_nombres": "ok", "error_proxy": "no", "error_certificado": "no",
        "sitio_bloqueado": "no", "lentitud": "no"},
       "No se detecta falla de conectividad; el problema es de la aplicación o del sitio web",
       ["Probar con otro navegador o en modo incógnito.",
        "Verificar si el sitio está caído desde otro equipo o red."], 10),

    # ======================= CONOCIMIENTO DEL EXPERTO DE TI =======================
    _d("R58", "Diagnóstico: switch restringe al equipo",
       {"nivel_falla": "equipo", "salida_internet": "falla", "intranet": "no"},
       "El switch administrable restringe a este equipo (no llega ni a la intranet ni a internet)",
       ["Conectar el equipo en el puerto de una máquina vecina que funcione.",
        "Si así funciona, revisar en el switch administrable la configuración de su puerto."], 75, "baja"),
    _d("R59", "Diagnóstico: switch del laboratorio desconfigurado",
       {"nivel_falla": "laboratorio", "salida_internet": "falla", "intranet": "no"},
       "Switch administrable del laboratorio desconfigurado (sin intranet ni internet)",
       ["Ingresar al switch administrable del laboratorio y revisar VLAN, uplink y rutas de su subred.",
        "Restaurar la última configuración respaldada del switch.",
        "Si no se resuelve, revisar el enlace en el cuarto de comunicaciones del 2.º piso."], 75, "alta"),
    _d("R60", "Diagnóstico: cuarto de comunicaciones",
       {"nivel_falla": "campus", "salida_internet": "falla", "intranet": "no"},
       "Falla en el cuarto de comunicaciones del 2.º piso: sin intranet ni internet en todo el campus",
       ["Escalar de inmediato a la Dirección de TI.",
        "Revisar energía, switch core y firewall en el cuarto de comunicaciones del 2.º piso."], 75),
    _d("R61", "Diagnóstico: equipos quemados",
       {"capa_fisica": "falla_switch", "ups": "si", "otro_toma": "no", "descarga": "si"},
       "Switch (y posiblemente otros equipos del laboratorio) quemados por una descarga eléctrica",
       ["Reemplazar el switch por uno de respaldo.",
        "Revisar las tarjetas de red y fuentes de los equipos del laboratorio.",
        "Reportar a la Dirección de TI y a mantenimiento eléctrico para revisar la instalación."], 100),
)
