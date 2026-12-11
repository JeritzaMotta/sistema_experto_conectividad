# Base de conocimiento

**Sistema experto basado en reglas para el diagnóstico de fallas de conectividad a internet en los laboratorios de cómputo de la USAT**

Motor de inferencia: encadenamiento hacia adelante. Resolución de conflictos: prioridad → especificidad → orden. Refracción: cada regla se dispara una sola vez.

## Árbol de preguntas

Las preguntas principales son generales. Según la respuesta, el sistema hace subpreguntas más específicas sobre lo que se respondió (y estas pueden tener sus propias subpreguntas). Una pregunta solo se hace si la rama correspondiente se activó; por ejemplo, la 2.1 solo aparece si en la 2 se respondió que el LED está apagado. La numeración de abajo es la del árbol completo; durante una consulta se numeran solo las que se hacen.

- **1** `alcance`: ¿Cuántos equipos están sin internet?  
  Respuestas: `uno` (Solo un equipo), `laboratorio` (Varios o todos los equipos de ESTE laboratorio), `campus` (Este y otros laboratorios (todo el campus))
  - **1.1** `mantenimiento`: ¿La Dirección de TI anunció un mantenimiento o corte programado para hoy?  
    Respuestas: `si` (Sí), `no` (No)
  - **1.2** `wifi_falla`: ¿El Wi-Fi institucional también está sin internet?  
    Respuestas: `si` (Sí), `no` (No)
  - **1.3** `parte_lab`: ¿Fallan todos los equipos del laboratorio o solo los de una zona (una fila o mesa)?  
    Respuestas: `todos` (Todos los equipos del laboratorio), `zona` (Solo una fila, mesa o zona)
- **2** `led_red`: ¿Cómo está el LED del puerto de red del equipo (o el ícono de red de Windows)?  
  Respuestas: `encendido` (LED encendido / ícono de red normal), `apagado` (LED apagado / ícono con X 'cable de red desconectado')
  - **2.1** `cable_suelto`: Al revisar el cable de red, ¿estaba suelto o desconectado en algún extremo?  
    Respuestas: `si` (Sí), `no` (No)
    - **2.1.1** `otro_cable`: Cambie el cable por uno que funcione en otro equipo. ¿Se enciende el LED?  
      Respuestas: `si` (Sí), `no` (No)
      - **2.1.1.1** `otro_punto`: Conecte el equipo a otro punto de red (roseta) que funcione. ¿Se enciende el LED?  
        Respuestas: `si` (Sí), `no` (No)
- **3** `adaptador`: En 'Conexiones de red' (Win + R → ncpa.cpl), ¿el adaptador Ethernet está habilitado?  
  Respuestas: `si` (Sí, está habilitado), `no` (No, aparece como 'Deshabilitado')
  - **3.1** `congelado`: ¿El equipo tiene un software de congelamiento activo (Deep Freeze u otro)?  
    Respuestas: `si` (Sí), `no` (No)
- **4** `switch_luces`: ¿Cómo están las luces del switch del laboratorio?  
  Respuestas: `encendidas` (Encendidas y parpadeando), `apagadas` (Apagadas / sin energía)
  - **4.1** `ups`: ¿El UPS o estabilizador del gabinete está encendido?  
    Respuestas: `si` (Sí), `no` (No)
    - **4.1.1** `otro_toma`: Conecte el switch directamente a otro tomacorriente que funcione. ¿Enciende?  
      Respuestas: `si` (Sí), `no` (No)
      - **4.1.1.1** `descarga`: ¿Hubo recientemente un apagón, tormenta o descarga eléctrica en el laboratorio?  
        Respuestas: `si` (Sí), `no` (No)
- **5** `ip_equipo`: Ejecute 'ipconfig' en CMD. ¿Qué dirección IPv4 tiene el equipo?  
  Respuestas: `valida` (Una IP de la subred del laboratorio (10.10.x.1 a 10.10.x.54)), `apipa` (169.254.x.x (IP automática APIPA)), `conflicto` (Windows avisa de un conflicto de dirección IP)
  - **5.1** `renovar`: Ejecute 'ipconfig /release' y luego 'ipconfig /renew'. ¿Qué ocurre?  
    Respuestas: `ok` (Obtiene una IP válida), `falla` (Da error o vuelve a 169.254.x.x)
    - **5.1.1** `algunos_con_ip`: ¿Algunos equipos del laboratorio sí obtuvieron una IP válida?  
      Respuestas: `si` (Sí), `no` (No)
  - **5.2** `ip_estatica`: ¿Este equipo tiene la IP configurada manualmente (estática)?  
    Respuestas: `si` (Sí), `no` (No)
- **6** `ping_gateway`: Ejecute 'ping <puerta de enlace>' (dato 'Puerta de enlace predeterminada' de ipconfig). ¿Responde?  
  Respuestas: `si` (Sí, hay respuesta), `no` (No (tiempo de espera agotado / host inaccesible))
  - **6.1** `config_manual`: ¿La IP, máscara y puerta de enlace del equipo fueron puestas manualmente?  
    Respuestas: `si` (Sí), `no` (No)
  - **6.2** `uplink_luz`: En el switch del laboratorio, ¿está encendida la luz del puerto de subida (uplink)?  
    Respuestas: `si` (Sí), `no` (No)
- **7** `ping_externo`: Ejecute 'ping 8.8.8.8'. ¿Responde?  
  Respuestas: `si` (Sí, hay respuesta), `no` (No hay respuesta)
  - **7.1** `intranet`: ¿Puede abrir la intranet o los sistemas internos de la universidad?  
    Respuestas: `si` (Sí, la intranet funciona (se ve dentro pero no fuera)), `no` (No, tampoco funciona la intranet)
    - **7.1.1** `firewall_local`: Desactive por un momento el firewall o antivirus del equipo. ¿Ahora responde 'ping 8.8.8.8'?  
      Respuestas: `si` (Sí), `no` (No)
    - **7.1.2** `examen`: ¿Hay un examen o evaluación en curso en el laboratorio?  
      Respuestas: `si` (Sí), `no` (No)
- **8** `resuelve_dns`: Ejecute 'nslookup www.google.com'. ¿Devuelve una dirección IP?  
  Respuestas: `si` (Sí, devuelve una IP), `no` (No (error, tiempo agotado o 'servidor desconocido'))
  - **8.1** `dns_publico`: Ejecute 'nslookup www.google.com 8.8.8.8'. ¿Devuelve una dirección IP?  
    Respuestas: `si` (Sí), `no` (No)
    - **8.1.1** `dns_manual`: En 'ipconfig /all', ¿los servidores DNS fueron puestos a mano (no son los de la universidad)?  
      Respuestas: `si` (Sí), `no` (No)
- **9** `error_proxy`: ¿El navegador muestra 'No se puede conectar al servidor proxy' (ERR_PROXY_CONNECTION_FAILED)?  
  Respuestas: `si` (Sí), `no` (No)
  - **9.1** `proxy_manual`: En Configuración → Red e Internet → Proxy, ¿hay un proxy manual activado?  
    Respuestas: `si` (Sí), `no` (No)
- **10** `error_certificado`: ¿Las páginas HTTPS dan error de certificado (ERR_CERT_DATE_INVALID) y la fecha/hora del equipo es incorrecta?  
  Respuestas: `si` (Sí), `no` (No)
  - **10.1** `hora_reinicio`: ¿La fecha y hora vuelven a desajustarse cada vez que se reinicia el equipo?  
    Respuestas: `si` (Sí), `no` (No)
- **11** `sitio_bloqueado`: ¿Solo algunas páginas no cargan y aparece un aviso de bloqueo del filtro de contenidos de la universidad?  
  Respuestas: `si` (Sí), `no` (No)
- **12** `lentitud`: ¿Internet funciona pero de forma extremadamente lenta?  
  Respuestas: `si` (Sí), `no` (No)
  - **12.1** `proceso_red`: En Administrador de tareas → Rendimiento → Red, ¿algún proceso usa casi toda la red?  
    Respuestas: `si` (Sí), `no` (No)
  - **12.2** `uso_masivo`: ¿Hay muchos estudiantes viendo video o descargando archivos al mismo tiempo?  
    Respuestas: `si` (Sí), `no` (No)
  - **12.3** `hora_pico`: ¿La lentitud ocurre en horas de mayor uso (cambio de clase, mediodía)?  
    Respuestas: `si` (Sí), `no` (No)

## Reglas intermedias (deducen hechos nuevos)

- **R1** – Falla aislada en un equipo: SI `alcance = uno` ENTONCES `nivel_falla = equipo`
- **R2** – Falla a nivel de laboratorio: SI `alcance = laboratorio` ENTONCES `nivel_falla = laboratorio`
- **R3** – Falla a nivel de campus: SI `alcance = campus` ENTONCES `nivel_falla = campus`
- **R4** – Sin enlace físico en el equipo: SI `nivel_falla = equipo` Y `led_red = apagado` ENTONCES `capa_fisica = falla_enlace_equipo`
- **R5** – Switch del laboratorio sin funcionamiento: SI `nivel_falla = laboratorio` Y `switch_luces = apagadas` ENTONCES `capa_fisica = falla_switch`
- **R6** – Equipo sin respuesta del DHCP: SI `ip_equipo = apipa` ENTONCES `direccionamiento = sin_dhcp`
- **R7** – Dirección IP duplicada: SI `ip_equipo = conflicto` ENTONCES `direccionamiento = ip_duplicada`
- **R8** – Red local operativa: SI `ip_equipo = valida` Y `ping_gateway = si` ENTONCES `red_local = ok`
- **R9** – Red local con falla: SI `ip_equipo = valida` Y `ping_gateway = no` ENTONCES `red_local = falla`
- **R10** – Salida a internet operativa: SI `red_local = ok` Y `ping_externo = si` ENTONCES `salida_internet = ok`
- **R11** – Sin salida a internet: SI `red_local = ok` Y `ping_externo = no` ENTONCES `salida_internet = falla`
- **R12** – Resolución de nombres con falla: SI `salida_internet = ok` Y `resuelve_dns = no` ENTONCES `resolucion_nombres = falla`
- **R13** – Resolución de nombres operativa: SI `salida_internet = ok` Y `resuelve_dns = si` ENTONCES `resolucion_nombres = ok`

## Reglas de diagnóstico

### R14 – Diagnóstico: corte programado (prioridad 120)
SI `nivel_falla = campus` Y `mantenimiento = si`
ENTONCES **Corte programado por la Dirección de TI (no es una falla)**

Solución:
1. Esperar a que termine el mantenimiento anunciado.
2. Si se extiende más de lo previsto, consultar a la Dirección de TI.

### R15 – Diagnóstico: zona del laboratorio (prioridad 110)
SI `nivel_falla = laboratorio` Y `parte_lab = zona`
ENTONCES **Falla en el switch secundario o en el cableado que alimenta esa zona del laboratorio**

Solución:
1. Ubicar el switch pequeño o la canaleta que da servicio a esa fila o mesa.
2. Verificar que el switch secundario tenga energía y luces en sus puertos.
3. Revisar el cable que une ese switch con el switch principal del laboratorio.

### R16 – Diagnóstico: cable suelto (prioridad 100, frecuencia según TI: alta)
SI `capa_fisica = falla_enlace_equipo` Y `cable_suelto = si`
ENTONCES **Cable de red suelto o desconectado**

Solución:
1. Conectar firmemente el cable en el CPU y en la roseta hasta oír el clic.
2. Si la pestaña del conector está rota, reemplazar el patch cord.

### R17 – Diagnóstico: patch cord dañado (prioridad 100)
SI `capa_fisica = falla_enlace_equipo` Y `cable_suelto = no` Y `otro_cable = si`
ENTONCES **Patch cord (cable de red) dañado**

Solución:
1. Dejar instalado el cable que funcionó.
2. Desechar o etiquetar el cable dañado para que no se vuelva a usar.

### R18 – Diagnóstico: punto de red dañado (prioridad 100)
SI `capa_fisica = falla_enlace_equipo` Y `otro_cable = no` Y `otro_punto = si`
ENTONCES **Punto de red (roseta) o cableado de pared defectuoso**

Solución:
1. Dejar el equipo conectado al punto de red que funciona.
2. Reportar el punto dañado a la Dirección de TI para certificar o reponer el cableado.

### R19 – Diagnóstico: tarjeta de red (prioridad 100)
SI `capa_fisica = falla_enlace_equipo` Y `otro_cable = no` Y `otro_punto = no`
ENTONCES **Tarjeta de red del equipo dañada o sin driver**

Solución:
1. Revisar en el Administrador de dispositivos si la tarjeta aparece con advertencia.
2. Reinstalar o actualizar el driver de la tarjeta de red.
3. Si no se detecta, instalar una tarjeta de red USB o PCI de reemplazo.

### R20 – Diagnóstico: adaptador deshabilitado y congelado (prioridad 95)
SI `nivel_falla = equipo` Y `adaptador = no` Y `congelado = si`
ENTONCES **Adaptador de red deshabilitado y guardado así por el software de congelamiento**

Solución:
1. Descongelar el equipo (modo mantenimiento).
2. Habilitar el adaptador en ncpa.cpl → clic derecho sobre Ethernet → Habilitar.
3. Reiniciar y volver a congelar el equipo.

### R21 – Diagnóstico: adaptador deshabilitado (prioridad 95)
SI `nivel_falla = equipo` Y `adaptador = no` Y `congelado = no`
ENTONCES **Adaptador de red deshabilitado manualmente**

Solución:
1. Abrir ncpa.cpl → clic derecho sobre Ethernet → Habilitar.
2. Revisar si el usuario tiene permisos para deshabilitarlo y restringirlos si es necesario.

### R22 – Diagnóstico: UPS apagado (prioridad 100)
SI `capa_fisica = falla_switch` Y `ups = no`
ENTONCES **Corte de energía en el gabinete: UPS o estabilizador apagado**

Solución:
1. Encender el UPS o estabilizador y verificar que tenga carga.
2. Si no enciende, conectar el switch temporalmente a la red eléctrica y reportar el UPS.

### R23 – Diagnóstico: tomacorriente (prioridad 100)
SI `capa_fisica = falla_switch` Y `ups = si` Y `otro_toma = si`
ENTONCES **Tomacorriente o regleta del gabinete dañados**

Solución:
1. Dejar el switch conectado al tomacorriente que funciona.
2. Reportar la regleta o el tomacorriente dañado a mantenimiento.

### R24 – Diagnóstico: fuente del switch (prioridad 100)
SI `capa_fisica = falla_switch` Y `ups = si` Y `otro_toma = no` Y `descarga = no`
ENTONCES **Fuente de poder del switch dañada**

Solución:
1. Reemplazar el switch por uno de respaldo.
2. Reportar el equipo dañado a la Dirección de TI para garantía o reparación.

### R25 – Diagnóstico: concesión DHCP atascada (prioridad 90)
SI `direccionamiento = sin_dhcp` Y `renovar = ok`
ENTONCES **Concesión DHCP vencida o atascada; se resolvió al renovar la IP**

Solución:
1. La renovación ya solucionó el problema.
2. Si vuelve a ocurrir, revisar el tiempo de concesión en el servidor DHCP.

### R26 – Diagnóstico: puerto sin DHCP (prioridad 90, frecuencia según TI: baja)
SI `nivel_falla = equipo` Y `direccionamiento = sin_dhcp` Y `renovar = falla`
ENTONCES **El puerto del switch no entrega DHCP al equipo (VLAN incorrecta o puerto bloqueado)**

Solución:
1. Conectar el equipo a otro puerto del switch para confirmar.
2. Revisar en el switch administrable la VLAN del puerto y si tiene seguridad de puerto activada.

### R27 – Diagnóstico: ámbito DHCP agotado (prioridad 90)
SI `nivel_falla = laboratorio` Y `direccionamiento = sin_dhcp` Y `renovar = falla` Y `algunos_con_ip = si`
ENTONCES **Ámbito DHCP del laboratorio agotado: no quedan direcciones libres**

Solución:
1. Revisar las concesiones activas del ámbito en el servidor DHCP.
2. Reducir el tiempo de concesión o ampliar el rango de direcciones.

### R28 – Diagnóstico: DHCP no llega al laboratorio (prioridad 90)
SI `nivel_falla = laboratorio` Y `direccionamiento = sin_dhcp` Y `renovar = falla` Y `algunos_con_ip = no`
ENTONCES **Las solicitudes DHCP no salen del laboratorio (uplink, VLAN o relay DHCP mal configurados)**

Solución:
1. Verificar el puerto uplink y la VLAN del switch del laboratorio.
2. Revisar la configuración del relay DHCP (ip helper) en el cuarto de comunicaciones del 2.º piso.

### R29 – Diagnóstico: DHCP central (prioridad 90)
SI `nivel_falla = campus` Y `direccionamiento = sin_dhcp` Y `renovar = falla`
ENTONCES **Servidor DHCP central caído o inaccesible**

Solución:
1. Escalar de inmediato a la Dirección de TI (afecta a todo el campus).
2. Revisar el servidor DHCP en el cuarto de comunicaciones del 2.º piso.
3. Mientras tanto, asignar IP estática temporal solo a equipos críticos.

### R30 – Diagnóstico: IP estática duplicada (prioridad 85, frecuencia según TI: media)
SI `direccionamiento = ip_duplicada` Y `ip_estatica = si`
ENTONCES **IP estática de este equipo duplicada con otro dispositivo**

Solución:
1. Cambiar el equipo a 'Obtener una dirección IP automáticamente'.
2. Si necesita IP fija, solicitar una reserva DHCP en vez de configurarla a mano.
3. Recuerde que cada máquina del laboratorio tiene asignado su número (1 a 54) dentro de la subred.

### R31 – Diagnóstico: estática dentro del rango DHCP (prioridad 85, frecuencia según TI: media)
SI `direccionamiento = ip_duplicada` Y `ip_estatica = no`
ENTONCES **Otro dispositivo usa de forma manual una IP que también entrega el DHCP**

Solución:
1. Identificar el dispositivo con 'arp -a' o en la tabla del switch.
2. Configurarlo por DHCP o excluir su IP del rango del servidor DHCP.

### R32 – Diagnóstico: configuración manual errónea (prioridad 80)
SI `nivel_falla = equipo` Y `red_local = falla` Y `config_manual = si`
ENTONCES **IP estática con máscara o puerta de enlace incorrectas**

Solución:
1. Comparar 'ipconfig /all' con un equipo vecino que funcione.
2. Volver a 'Obtener una dirección IP automáticamente'.

### R33 – Diagnóstico: puerto con errores (prioridad 80, frecuencia según TI: baja)
SI `nivel_falla = equipo` Y `red_local = falla` Y `config_manual = no`
ENTONCES **Puerto del switch con errores o en una VLAN distinta a la del laboratorio**

Solución:
1. Conectar el equipo a otro puerto del switch.
2. Revisar los contadores de errores y la VLAN del puerto en el switch administrable.

### R34 – Diagnóstico: uplink desconectado (prioridad 80)
SI `nivel_falla = laboratorio` Y `red_local = falla` Y `uplink_luz = no`
ENTONCES **Cable o fibra del uplink del laboratorio desconectado o dañado**

Solución:
1. Revisar el cable o fibra que une el switch del laboratorio con la red de distribución.
2. Reemplazar el patch cord o el transceptor (SFP) del uplink.
3. Si el cable llega hasta el cuarto de comunicaciones del 2.º piso, revisar también ese extremo.

### R35 – Diagnóstico: uplink mal configurado (prioridad 80, frecuencia según TI: alta)
SI `nivel_falla = laboratorio` Y `red_local = falla` Y `uplink_luz = si`
ENTONCES **Switch del laboratorio desconfigurado: uplink con VLAN o enlace troncal mal configurados**

Solución:
1. Ingresar al switch administrable y verificar que el uplink esté como troncal y permita la VLAN (subred) del laboratorio.
2. Restaurar la última configuración respaldada del switch.
3. Reportar a la Dirección de TI si hubo cambios recientes en la configuración.

### R36 – Diagnóstico: núcleo de red (prioridad 80)
SI `nivel_falla = campus` Y `red_local = falla`
ENTONCES **Falla en el núcleo de la red del campus (switch core / router)**

Solución:
1. Escalar a la Dirección de TI.
2. Revisar los equipos del cuarto de comunicaciones del 2.º piso, donde está toda la red.

### R37 – Diagnóstico: firewall local (prioridad 70)
SI `nivel_falla = equipo` Y `salida_internet = falla` Y `intranet = si` Y `firewall_local = si`
ENTONCES **Firewall o antivirus del equipo bloqueando el tráfico saliente**

Solución:
1. Restablecer la configuración del firewall de Windows a valores predeterminados.
2. Revisar las reglas del antivirus y volver a activarlo.

### R38 – Diagnóstico: equipo bloqueado en la red (prioridad 70)
SI `nivel_falla = equipo` Y `salida_internet = falla` Y `intranet = si` Y `firewall_local = no`
ENTONCES **La IP o MAC del equipo está bloqueada en el firewall de la universidad**

Solución:
1. Anotar el nombre del equipo, su IP y su MAC ('ipconfig /all').
2. Solicitar a la Dirección de TI que revise si el equipo está en una lista de bloqueo.

### R39 – Diagnóstico: bloqueo por evaluación (prioridad 70)
SI `nivel_falla = laboratorio` Y `salida_internet = falla` Y `intranet = si` Y `examen = si`
ENTONCES **Internet bloqueado durante la evaluación (no es una falla)**

Solución:
1. Confirmar con el docente el horario del bloqueo.
2. El acceso se restablece al terminar la evaluación.

### R40 – Diagnóstico: ACL mal aplicada (prioridad 70)
SI `nivel_falla = laboratorio` Y `salida_internet = falla` Y `intranet = si` Y `examen = no`
ENTONCES **Regla de firewall o ACL bloqueando por error la salida del laboratorio**

Solución:
1. Solicitar a la Dirección de TI revisar las reglas aplicadas a la VLAN del laboratorio.
2. Verificar si quedó activo un bloqueo de una evaluación anterior.

### R41 – Diagnóstico: proveedor de internet (prioridad 70, frecuencia según TI: media)
SI `nivel_falla = campus` Y `salida_internet = falla` Y `intranet = si` Y `wifi_falla = si`
ENTONCES **Caída del servicio del proveedor de internet (Claro / Movistar) o del firewall perimetral**

Solución:
1. Confirmar con la Dirección de TI qué enlace está caído (Claro o Movistar).
2. Reportar la incidencia al proveedor con la hora de inicio.
3. Mientras tanto, la intranet sigue disponible porque la red interna funciona.

### R42 – Diagnóstico: salida de la red cableada (prioridad 70)
SI `nivel_falla = campus` Y `salida_internet = falla` Y `intranet = si` Y `wifi_falla = no`
ENTONCES **Falla en el router o firewall que da salida a la red cableada de los laboratorios**

Solución:
1. Informar a la Dirección de TI que el Wi-Fi funciona pero la red cableada no.
2. Revisar en el cuarto de comunicaciones del 2.º piso las rutas y reglas del firewall para las subredes de los laboratorios.

### R43 – Diagnóstico: DNS bloqueado (prioridad 60)
SI `resolucion_nombres = falla` Y `dns_publico = no`
ENTONCES **Un firewall está bloqueando las consultas DNS (puerto 53)**

Solución:
1. Reportar a la Dirección de TI que ningún servidor DNS responde desde el equipo.
2. Revisar el firewall local por si bloquea el puerto 53.

### R44 – Diagnóstico: DNS manual incorrecto (prioridad 60)
SI `resolucion_nombres = falla` Y `dns_publico = si` Y `dns_manual = si`
ENTONCES **DNS configurado manualmente con un servidor que no responde**

Solución:
1. Cambiar a 'Obtener la dirección del servidor DNS automáticamente'.
2. Ejecutar 'ipconfig /flushdns'.

### R45 – Diagnóstico: DNS de la universidad (prioridad 60)
SI `resolucion_nombres = falla` Y `dns_publico = si` Y `dns_manual = no`
ENTONCES **Servidor DNS de la universidad caído o sin respuesta**

Solución:
1. Reportar el servidor DNS a la Dirección de TI.
2. Como medida temporal, configurar un DNS público en los equipos críticos.

### R46 – Diagnóstico: proxy manual (prioridad 50)
SI `resolucion_nombres = ok` Y `error_proxy = si` Y `proxy_manual = si`
ENTONCES **Proxy manual configurado en Windows (configuración antigua o malware)**

Solución:
1. Desactivar el proxy manual en Configuración → Red e Internet → Proxy.
2. Ejecutar 'netsh winhttp reset proxy' y un análisis antivirus.

### R47 – Diagnóstico: proxy del navegador (prioridad 50)
SI `resolucion_nombres = ok` Y `error_proxy = si` Y `proxy_manual = no`
ENTONCES **El navegador o una extensión fuerza un proxy propio**

Solución:
1. Revisar la configuración de proxy del navegador (Firefox tiene la suya).
2. Desactivar extensiones de VPN o proxy.

### R48 – Diagnóstico: pila CMOS (prioridad 45)
SI `resolucion_nombres = ok` Y `error_certificado = si` Y `hora_reinicio = si`
ENTONCES **Pila CMOS de la placa base agotada (la hora se pierde al reiniciar)**

Solución:
1. Reemplazar la pila CR2032 de la placa base.
2. Ajustar la fecha y hora en la BIOS y en Windows.

### R49 – Diagnóstico: sincronización de hora (prioridad 45)
SI `resolucion_nombres = ok` Y `error_certificado = si` Y `hora_reinicio = no`
ENTONCES **Sincronización automática de hora (NTP) desactivada**

Solución:
1. Activar 'Establecer la hora automáticamente' en Configuración → Hora.
2. Ejecutar 'w32tm /resync' como administrador.

### R50 – Diagnóstico: filtro de contenidos (prioridad 40)
SI `resolucion_nombres = ok` Y `sitio_bloqueado = si`
ENTONCES **El sitio está bloqueado por la política de filtrado de la universidad (no es una falla)**

Solución:
1. Si el sitio es necesario para una clase, solicitar el desbloqueo a la Dirección de TI.

### R51 – Diagnóstico: proceso que consume la red (prioridad 30)
SI `resolucion_nombres = ok` Y `lentitud = si` Y `nivel_falla = equipo` Y `proceso_red = si`
ENTONCES **Un proceso consume el ancho de banda del equipo (actualizaciones, descargas o malware)**

Solución:
1. Identificar el proceso en el Administrador de tareas y pausarlo o cerrarlo.
2. Si es desconocido, ejecutar un análisis antivirus.

### R52 – Diagnóstico: velocidad de la tarjeta (prioridad 30)
SI `resolucion_nombres = ok` Y `lentitud = si` Y `nivel_falla = equipo` Y `proceso_red = no`
ENTONCES **La tarjeta de red negocia a baja velocidad (10/100 Mbps) o tiene el driver desactualizado**

Solución:
1. Revisar la velocidad del enlace en ncpa.cpl → Ethernet → Estado.
2. Cambiar el patch cord (un cable dañado reduce la velocidad) y actualizar el driver.

### R53 – Diagnóstico: uso masivo (prioridad 30)
SI `resolucion_nombres = ok` Y `lentitud = si` Y `nivel_falla = laboratorio` Y `uso_masivo = si`
ENTONCES **Saturación del ancho de banda del laboratorio por uso masivo**

Solución:
1. Pedir que se pausen descargas y videos que no sean de la clase.
2. Solicitar a la Dirección de TI aplicar control de ancho de banda (QoS).

### R54 – Diagnóstico: bucle de red (prioridad 30)
SI `resolucion_nombres = ok` Y `lentitud = si` Y `nivel_falla = laboratorio` Y `uso_masivo = no`
ENTONCES **Posible bucle de red o tormenta de broadcast en el switch del laboratorio**

Solución:
1. Buscar cables conectados con ambos extremos al mismo switch.
2. Revisar si las luces del switch parpadean todas al mismo ritmo, señal de tormenta de broadcast.

### R55 – Diagnóstico: horas pico (prioridad 30)
SI `resolucion_nombres = ok` Y `lentitud = si` Y `nivel_falla = campus` Y `hora_pico = si`
ENTONCES **Saturación del enlace a internet del campus en horas pico**

Solución:
1. Reportar a la Dirección de TI para evaluar ampliar el ancho de banda contratado.

### R56 – Diagnóstico: proveedor lento (prioridad 30)
SI `resolucion_nombres = ok` Y `lentitud = si` Y `nivel_falla = campus` Y `hora_pico = no`
ENTONCES **Degradación del servicio del proveedor de internet (Claro / Movistar)**

Solución:
1. Hacer pruebas de velocidad en distintos horarios y guardarlas como evidencia.
2. Reportar al ISP a través de la Dirección de TI.

### R57 – Diagnóstico: sin falla de red (prioridad 10)
SI `resolucion_nombres = ok` Y `error_proxy = no` Y `error_certificado = no` Y `sitio_bloqueado = no` Y `lentitud = no`
ENTONCES **No se detecta falla de conectividad; el problema es de la aplicación o del sitio web**

Solución:
1. Probar con otro navegador o en modo incógnito.
2. Verificar si el sitio está caído desde otro equipo o red.

### R58 – Diagnóstico: switch restringe al equipo (prioridad 75, frecuencia según TI: baja)
SI `nivel_falla = equipo` Y `salida_internet = falla` Y `intranet = no`
ENTONCES **El switch administrable restringe a este equipo (no llega ni a la intranet ni a internet)**

Solución:
1. Conectar el equipo en el puerto de una máquina vecina que funcione.
2. Si así funciona, revisar en el switch administrable la configuración de su puerto.

### R59 – Diagnóstico: switch del laboratorio desconfigurado (prioridad 75, frecuencia según TI: alta)
SI `nivel_falla = laboratorio` Y `salida_internet = falla` Y `intranet = no`
ENTONCES **Switch administrable del laboratorio desconfigurado (sin intranet ni internet)**

Solución:
1. Ingresar al switch administrable del laboratorio y revisar VLAN, uplink y rutas de su subred.
2. Restaurar la última configuración respaldada del switch.
3. Si no se resuelve, revisar el enlace en el cuarto de comunicaciones del 2.º piso.

### R60 – Diagnóstico: cuarto de comunicaciones (prioridad 75)
SI `nivel_falla = campus` Y `salida_internet = falla` Y `intranet = no`
ENTONCES **Falla en el cuarto de comunicaciones del 2.º piso: sin intranet ni internet en todo el campus**

Solución:
1. Escalar de inmediato a la Dirección de TI.
2. Revisar energía, switch core y firewall en el cuarto de comunicaciones del 2.º piso.

### R61 – Diagnóstico: equipos quemados (prioridad 100)
SI `capa_fisica = falla_switch` Y `ups = si` Y `otro_toma = no` Y `descarga = si`
ENTONCES **Switch (y posiblemente otros equipos del laboratorio) quemados por una descarga eléctrica**

Solución:
1. Reemplazar el switch por uno de respaldo.
2. Revisar las tarjetas de red y fuentes de los equipos del laboratorio.
3. Reportar a la Dirección de TI y a mantenimiento eléctrico para revisar la instalación.
