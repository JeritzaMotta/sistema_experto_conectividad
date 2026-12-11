"""
Interfaz gráfica (tkinter) del sistema experto de diagnóstico de fallas
de conectividad a internet en los laboratorios de cómputo de la USAT.

Ejecutar:  python main.py
"""
import re
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from sistema_experto.base_conocimiento import PREGUNTAS, Regla
from sistema_experto.casos_prueba import CASOS
from sistema_experto.motor_inferencia import ORIGEN_USUARIO, MotorInferencia
from sistema_experto.repositorio import (cargar_reglas, guardar_reglas, hechos_conocidos,
                                         restaurar_predeterminadas)

# ---------------------------------------------------------------------------
# Paleta: azul de cable de red, verde/rojo de los LEDs de un switch
# ---------------------------------------------------------------------------
P = {
    "fondo": "#EEF2F5", "panel": "#FFFFFF", "tinta": "#1B2A3A", "suave": "#5B6B7C",
    "linea": "#D5DDE5", "azul": "#1F5FAD", "azul_hover": "#174C8C", "azul_claro": "#E6EEF8",
    "ok": "#2E8B57", "ok_claro": "#E4F3EA", "falla": "#D2462F", "falla_claro": "#FBE7E3",
    "pendiente": "#AAB6C2", "pendiente_claro": "#F4F6F8", "ambar_claro": "#FBF1DC",
}
F = {}  # fuentes (se crean cuando ya existe la ventana)

# Nodos del recorrido que hace un paquete desde la PC hasta internet
NODOS = [("equipo", "Equipo"), ("enlace", "Cable"), ("switch", "Switch"),
         ("ip", "IP / DHCP"), ("gateway", "Gateway"), ("internet", "Internet"), ("dns", "DNS")]


def estado_nodos(h):
    """Traduce la memoria de trabajo a un estado (ok / falla / None) por nodo."""
    reglas_estado = {
        "equipo": (h.get("adaptador") == "si", h.get("adaptador") == "no"),
        "enlace": (h.get("led_red") == "encendido", h.get("led_red") == "apagado"),
        "switch": (h.get("switch_luces") == "encendidas", h.get("switch_luces") == "apagadas"),
        "ip": (h.get("ip_equipo") == "valida", h.get("ip_equipo") in ("apipa", "conflicto")),
        "gateway": (h.get("red_local") == "ok", h.get("red_local") == "falla"),
        "internet": (h.get("salida_internet") == "ok", h.get("salida_internet") == "falla"),
        "dns": (h.get("resolucion_nombres") == "ok", h.get("resolucion_nombres") == "falla"),
    }
    if h.get("parte_lab") == "zona":
        reglas_estado["switch"] = (False, True)
    if h.get("intranet") == "no" and h.get("alcance") != "campus":
        reglas_estado["switch"] = (False, True)  # sin intranet ni internet: problema de switch (TI)
    if h.get("mantenimiento") == "si":
        reglas_estado["internet"] = (False, True)
    est = {}
    for k, (ok, falla) in reglas_estado.items():
        est[k] = "falla" if falla else "ok" if ok else None
    # Si un tramo posterior funciona, los anteriores también funcionan
    claves = [k for k, _ in NODOS]
    ultimo_ok = max((i for i, k in enumerate(claves) if est[k] == "ok"), default=-1)
    for i in range(ultimo_ok):
        if est[claves[i]] is None:
            est[claves[i]] = "ok"
    return est


PREGUNTA_POR_HECHO = {p.hecho: p for p in PREGUNTAS}

FRECUENCIA_TEXTO = {"alta": "Causa frecuente según el área de TI",
                    "media": "Causa ocasional según el área de TI",
                    "baja": "Causa poco frecuente según el área de TI"}



def numerar(orden):
    """Numera las preguntas respondidas como árbol: 1, 1.1, 2, 2.1, 2.1.1 ..."""
    numeros, principales, hijos = {}, 0, {}
    for h in orden:
        p = PREGUNTA_POR_HECHO.get(h)
        if p is None:
            continue
        if p.padre is None or p.padre not in numeros:
            principales += 1
            numeros[h] = str(principales)
        else:
            hijos[p.padre] = hijos.get(p.padre, 0) + 1
            numeros[h] = f"{numeros[p.padre]}.{hijos[p.padre]}"
    return numeros


def etiqueta_respuesta(hecho, valor):
    p = PREGUNTA_POR_HECHO.get(hecho)
    return dict(p.opciones).get(valor, valor) if p else valor


def ordenar_por_arbol(hechos):
    return [p.hecho for p in PREGUNTAS if p.hecho in hechos]


# ---------------------------------------------------------------------------
# Widgets base
# ---------------------------------------------------------------------------
def tarjeta(master):
    return tk.Frame(master, bg=P["panel"], highlightthickness=1, highlightbackground=P["linea"])


def caja_texto(master):
    marco = tk.Frame(master, bg=P["panel"])
    t = tk.Text(marco, bg=P["panel"], fg=P["tinta"], relief="flat", bd=0, wrap="word",
                font=F["cuerpo"], padx=2, pady=2, highlightthickness=0, cursor="arrow",
                spacing1=2, spacing3=2)
    barra = ttk.Scrollbar(marco, orient="vertical", command=t.yview, style="Fina.Vertical.TScrollbar")
    t.configure(yscrollcommand=barra.set)
    barra.pack(side="right", fill="y")
    t.pack(side="left", fill="both", expand=True)
    t.tag_configure("h1", font=F["h1"], spacing1=4, spacing3=6)
    t.tag_configure("h2", font=F["h2"], spacing1=10, spacing3=4)
    t.tag_configure("suave", foreground=P["suave"])
    t.tag_configure("peq", font=F["peq"], foreground=P["suave"])
    t.tag_configure("azul", foreground=P["azul"], font=F["negrita"])
    t.tag_configure("ok", foreground=P["ok"])
    t.tag_configure("falla", foreground=P["falla"])
    t.tag_configure("mono", font=F["mono"])
    t.tag_configure("kw", foreground=P["azul"], font=F["mono_negrita"])
    t.tag_configure("paso", lmargin1=6, lmargin2=28)
    t.tag_configure("regla", foreground=P["azul"], font=F["peq"])
    t.tag_configure("num", foreground=P["azul"], font=F["mono"])
    t.tag_configure("frec_alta", foreground=P["falla"], font=F["boton"])
    t.tag_configure("frec_media", foreground="#9A6A00", font=F["boton"])
    t.tag_configure("frec_baja", foreground=P["suave"], font=F["boton"])
    t.bind("<Key>", lambda e: "break" if e.keysym not in ("Up", "Down", "Prior", "Next") else None)
    marco.texto = t
    return marco


def escribir(t, segmentos, limpiar=True):
    if limpiar:
        t.delete("1.0", "end")
    for texto, *tags in segmentos:
        t.insert("end", texto, tuple(tags))


class Boton(tk.Label):
    def __init__(self, master, texto, comando, estilo="primario"):
        estilos = {
            "primario": (P["azul"], "white", P["azul_hover"], P["azul"]),
            "secundario": (P["panel"], P["tinta"], P["azul_claro"], P["linea"]),
        }
        self._bg, fg, self._hover, borde = estilos[estilo]
        super().__init__(master, text=texto, bg=self._bg, fg=fg, font=F["boton"], cursor="hand2",
                         padx=16, pady=8, highlightthickness=1, highlightbackground=borde)
        self.bind("<Enter>", lambda e: self.configure(bg=self._hover))
        self.bind("<Leave>", lambda e: self.configure(bg=self._bg))
        self.bind("<Button-1>", lambda e: comando())


class BotonOpcion(tk.Frame):
    """Opción de respuesta grande, con número para responder con el teclado."""

    def __init__(self, master, numero, texto, comando):
        super().__init__(master, bg=P["panel"], highlightthickness=1,
                         highlightbackground=P["linea"], cursor="hand2")
        self.num = tk.Label(self, text=str(numero), font=F["boton"], width=3, pady=12,
                            bg=P["azul_claro"], fg=P["azul"])
        self.num.pack(side="left", fill="y")
        self.lbl = tk.Label(self, text=texto, font=F["opcion"], bg=P["panel"], fg=P["tinta"],
                            anchor="w", justify="left", padx=14, pady=12)
        self.lbl.pack(side="left", fill="both", expand=True)
        self.lbl.bind("<Configure>", lambda e: self.lbl.configure(wraplength=max(e.width - 30, 200)))
        for w in (self, self.num, self.lbl):
            w.bind("<Enter>", lambda e: self._hover(True))
            w.bind("<Leave>", lambda e: self._hover(False))
            w.bind("<Button-1>", lambda e: comando())

    def _hover(self, activo):
        self.configure(highlightbackground=P["azul"] if activo else P["linea"])
        self.lbl.configure(bg=P["azul_claro"] if activo else P["panel"])


# ---------------------------------------------------------------------------
# Diagrama del recorrido de red
# ---------------------------------------------------------------------------
class DiagramaRed(tk.Canvas):
    R = 25

    def __init__(self, master):
        super().__init__(master, height=128, bg=P["panel"], highlightthickness=0)
        self.estados = {k: None for k, _ in NODOS}
        self._anim = None
        self.bind("<Configure>", lambda e: self.dibujar())

    def _posiciones(self):
        ancho = max(self.winfo_width(), 700)
        margen = 64
        paso = (ancho - 2 * margen) / (len(NODOS) - 1)
        return [(margen + i * paso, 42) for i in range(len(NODOS))]

    def actualizar(self, estados):
        if self._anim:
            self.after_cancel(self._anim)
            self._anim = None
        self.estados = estados
        self.dibujar()

    def dibujar(self, resaltar=None, extra=0, paquete_x=None):
        self.delete("all")
        pos = self._posiciones()
        claves = [k for k, _ in NODOS]
        r = self.R
        for i in range(len(pos) - 1):
            a, b = self.estados[claves[i]], self.estados[claves[i + 1]]
            (x1, y), (x2, _) = pos[i], pos[i + 1]
            if a == "ok" and b == "ok":
                self.create_line(x1 + r, y, x2 - r, y, fill=P["ok"], width=3)
            elif a == "ok" and b == "falla":
                self.create_line(x1 + r, y, x2 - r, y, fill=P["falla"], width=3, dash=(6, 4))
            else:
                self.create_line(x1 + r, y, x2 - r, y, fill=P["linea"], width=3)

        for (k, nombre), (x, y) in zip(NODOS, pos):
            e = self.estados[k]
            color = {"ok": P["ok"], "falla": P["falla"]}.get(e, P["pendiente"])
            relleno = {"ok": P["ok_claro"], "falla": P["falla_claro"]}.get(e, P["pendiente_claro"])
            if k == resaltar and extra:
                h = r + extra + 4
                self.create_oval(x - h, y - h, x + h, y + h, outline=P["falla"], width=2)
            self.create_oval(x - r, y - r, x + r, y + r, fill=relleno, outline=color, width=3)
            simbolo = {"ok": "✓", "falla": "✕"}.get(e, "?")
            self.create_text(x, y, text=simbolo, fill=color, font=F["simbolo"])
            self.create_text(x, y + r + 16, text=nombre, fill=P["tinta"], font=F["negrita"])
            estado = {"ok": "Correcto", "falla": "Falla"}.get(e, "Sin verificar")
            self.create_text(x, y + r + 34, text=estado, font=F["peq"],
                             fill=color if e else P["suave"])

        if paquete_x is not None:
            y = pos[0][1]
            self.create_oval(paquete_x - 7, y - 7, paquete_x + 7, y + 7, fill=P["azul"], outline="white", width=2)

    def animar(self):
        """Un paquete recorre la red hasta el primer tramo con falla, que parpadea."""
        claves = [k for k, _ in NODOS]
        destino = next((i for i, k in enumerate(claves) if self.estados[k] == "falla"), None)
        fin = destino if destino is not None else len(claves) - 1
        pos = self._posiciones()
        x0, x1 = pos[0][0], pos[fin][0]
        pasos = max(int((x1 - x0) / 14), 1)

        def mover(n):
            self.dibujar(paquete_x=x0 + (x1 - x0) * n / pasos)
            if n < pasos:
                self._anim = self.after(16, mover, n + 1)
            else:
                pulsar(0)

        def pulsar(n):
            if destino is None:
                self.dibujar()
                self._anim = None
                return
            self.dibujar(resaltar=claves[destino], extra=(6 if n % 2 == 0 else 0))
            if n < 5:
                self._anim = self.after(170, pulsar, n + 1)
            else:
                self._anim = None

        if self._anim:
            self.after_cancel(self._anim)
        mover(0)


# ---------------------------------------------------------------------------
# Vista: diagnóstico
# ---------------------------------------------------------------------------
class VistaDiagnostico(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=P["fondo"])
        self.app = app
        self.en_pregunta = False

        # Recorrido de la conexión
        card = tarjeta(self)
        card.pack(fill="x", padx=24, pady=(18, 12))
        fila = tk.Frame(card, bg=P["panel"])
        fila.pack(fill="x", padx=22, pady=(14, 2))
        tk.Label(fila, text="Recorrido de la conexión", font=F["h2"], bg=P["panel"],
                 fg=P["tinta"]).pack(side="left")
        leyenda = tk.Frame(fila, bg=P["panel"])
        leyenda.pack(side="right")
        for texto, color in (("Correcto", P["ok"]), ("Falla", P["falla"]), ("Sin verificar", P["pendiente"])):
            c = tk.Canvas(leyenda, width=12, height=12, bg=P["panel"], highlightthickness=0)
            c.create_oval(2, 2, 11, 11, fill=color, outline="")
            c.pack(side="left", padx=(14, 4))
            tk.Label(leyenda, text=texto, font=F["peq"], bg=P["panel"], fg=P["suave"]).pack(side="left")
        self.diagrama = DiagramaRed(card)
        self.diagrama.pack(fill="x", padx=8, pady=(0, 6))

        # Cuerpo: panel principal + memoria de trabajo
        cuerpo = tk.Frame(self, bg=P["fondo"])
        cuerpo.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        cuerpo.columnconfigure(0, weight=3, uniform="c")
        cuerpo.columnconfigure(1, weight=2, uniform="c")
        cuerpo.rowconfigure(0, weight=1)
        self.principal = tarjeta(cuerpo)
        self.principal.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        mem = tarjeta(cuerpo)
        mem.grid(row=0, column=1, sticky="nsew")
        tk.Label(mem, text="Datos del incidente", font=F["h2"], bg=P["panel"],
                 fg=P["tinta"]).pack(anchor="w", padx=22, pady=(16, 4))
        datos = tk.Frame(mem, bg=P["panel"])
        datos.pack(fill="x", padx=22)
        datos.columnconfigure(0, weight=3)
        datos.columnconfigure(1, weight=2)
        self.var_lab, self.var_equipo = tk.StringVar(), tk.StringVar()
        for col, (texto, var) in enumerate((("Laboratorio", self.var_lab), ("Equipo (nombre o N.º 1-54)", self.var_equipo))):
            tk.Label(datos, text=texto, font=F["peq"], bg=P["panel"], fg=P["suave"]).grid(
                row=0, column=col, sticky="w", padx=(0 if col == 0 else 8, 0))
            entrada(datos, var).grid(row=1, column=col, sticky="ew", ipady=4, padx=(0 if col == 0 else 8, 0))
        tk.Frame(mem, bg=P["linea"], height=1).pack(fill="x", padx=22, pady=(14, 0))
        tk.Label(mem, text="Memoria de trabajo", font=F["h2"], bg=P["panel"],
                 fg=P["tinta"]).pack(anchor="w", padx=22, pady=(12, 0))
        tk.Label(mem, text="Lo que el sistema sabe hasta ahora", font=F["peq"], bg=P["panel"],
                 fg=P["suave"]).pack(anchor="w", padx=22)
        marco = caja_texto(mem)
        marco.pack(fill="both", expand=True, padx=22, pady=(10, 18))
        self.txt_mem = marco.texto

        self.reiniciar()

    @property
    def motor(self):
        return self.app.motor

    # ----------------------------- flujo -----------------------------
    def reiniciar(self):
        self.hechos, self.pila = {}, []
        self._siguiente()

    def cargar_caso(self, hechos):
        self.hechos, self.pila = dict(hechos), ordenar_por_arbol(hechos)
        res = self.motor.inferir(self.hechos)
        self._refrescar(res)
        self._mostrar_resultado(res)

    def responder(self, valor):
        self.hechos[self.pregunta.hecho] = valor
        self.pila.append(self.pregunta.hecho)
        self._siguiente()

    def atras(self):
        if self.pila:
            del self.hechos[self.pila.pop()]
            self._siguiente()

    def _siguiente(self):
        res = self.motor.inferir(self.hechos)
        self._refrescar(res)
        p = next((p for p in PREGUNTAS if p.hecho not in self.hechos and p.mostrar_si(self.hechos)), None)
        if p is None:
            self._mostrar_resultado(res)
        else:
            self._mostrar_pregunta(p)

    def tecla(self, evento):
        if self.en_pregunta and evento.char.isdigit():
            n = int(evento.char)
            if 1 <= n <= len(self.pregunta.opciones):
                self.responder(self.pregunta.opciones[n - 1][0])
        elif evento.keysym == "BackSpace":
            self.atras()

    # ----------------------------- pantallas -----------------------------
    def _limpiar(self):
        for w in self.principal.winfo_children():
            w.destroy()

    def _etiqueta_ajustable(self, master, texto, fuente, **kw):
        lbl = tk.Label(master, text=texto, font=fuente, bg=kw.pop("bg", P["panel"]),
                       fg=kw.pop("fg", P["tinta"]), justify="left", anchor="w", **kw)
        lbl.bind("<Configure>", lambda e: lbl.configure(wraplength=max(e.width - 10, 200)))
        return lbl

    def _mostrar_pregunta(self, p):
        self._limpiar()
        self.pregunta, self.en_pregunta = p, True
        c = self.principal

        numeros = numerar(self.pila + [p.hecho])
        numero = numeros[p.hecho]
        es_sub = "." in numero
        cab = tk.Frame(c, bg=P["panel"])
        cab.pack(fill="x", padx=28, pady=(20, 0))
        tk.Label(cab, text=("Subpregunta " if es_sub else "Pregunta ") + numero, font=F["negrita"],
                 bg=P["panel"], fg=P["azul"]).pack(side="left")
        tk.Label(cab, text=p.hecho, font=F["mono"], bg=P["panel"], fg=P["suave"]).pack(side="right")

        if es_sub:  # muestra la rama del árbol que llevó a esta subpregunta
            rama, h = [], p.padre
            while h:
                rama.insert(0, h)
                h = PREGUNTA_POR_HECHO[h].padre
            caja = tk.Frame(c, bg=P["azul_claro"])
            caja.pack(fill="x", padx=28, pady=(10, 0))
            tk.Label(caja, text="Porque respondió:", font=F["peq"], bg=P["azul_claro"],
                     fg=P["suave"]).pack(anchor="w", padx=14, pady=(8, 2))
            for nivel, h in enumerate(rama):
                fila = tk.Frame(caja, bg=P["azul_claro"])
                fila.pack(fill="x", padx=(14 + 18 * nivel, 14), pady=(0, 2))
                tk.Label(fila, text=numeros[h], font=F["mono_negrita"], bg=P["azul_claro"], fg=P["azul"],
                         width=6, anchor="w").pack(side="left", anchor="n")
                self._etiqueta_ajustable(
                    fila, f"{PREGUNTA_POR_HECHO[h].texto}  →  {etiqueta_respuesta(h, self.hechos[h])}",
                    F["peq"], bg=P["azul_claro"]).pack(side="left", fill="x", expand=True)
            tk.Frame(caja, bg=P["azul_claro"], height=6).pack()

        self._etiqueta_ajustable(c, p.texto, F["pregunta"]).pack(fill="x", padx=28, pady=(10, 14))
        for i, (valor, etiqueta) in enumerate(p.opciones, 1):
            BotonOpcion(c, i, etiqueta, lambda v=valor: self.responder(v)).pack(fill="x", padx=28, pady=4)

        pie = tk.Frame(c, bg=P["panel"])
        pie.pack(side="bottom", fill="x", padx=28, pady=(8, 22))
        if self.pila:
            Boton(pie, "Atrás", self.atras, "secundario").pack(side="left")
        Boton(pie, "¿Por qué lo pregunta?", self._por_que, "secundario").pack(side="right")
        if p.ayuda:
            Boton(pie, "Cómo verificarlo", self._ayuda, "secundario").pack(side="right", padx=(0, 8))
        tk.Label(c, text="También puede responder con las teclas 1, 2 o 3.", font=F["peq"],
                 bg=P["panel"], fg=P["suave"]).pack(side="bottom", anchor="w", padx=28)

        self.info = self._etiqueta_ajustable(c, "", F["peq"], bg=P["ambar_claro"], padx=14, pady=10)

    def _mostrar_info(self, texto):
        self.info.configure(text=texto)
        self.info.pack(fill="x", padx=28, pady=(14, 0))

    def _ayuda(self):
        self._mostrar_info(self.pregunta.ayuda)

    def _por_que(self):
        reglas = self.motor.reglas_que_usan(self.pregunta.hecho)
        self._mostrar_info("Este dato se necesita para evaluar estas reglas:\n\n"
                           + "\n".join(r.como_texto() for r in reglas))

    def _mostrar_resultado(self, res):
        self._limpiar()
        self.en_pregunta, self.res = False, res
        c = self.principal

        cab = tk.Frame(c, bg=P["panel"])
        cab.pack(fill="x", padx=28, pady=(20, 6))
        n = len(res.diagnosticos)
        resumen = ("Sin diagnóstico" if n == 0 else
                   "Diagnóstico" if n == 1 else f"{n} hallazgos")
        tk.Label(cab, text=resumen, font=F["negrita"], bg=P["panel"], fg=P["azul"]).pack(side="left")
        incidente = "   ".join(x for x in (
            f"Laboratorio: {self.var_lab.get().strip()}" if self.var_lab.get().strip() else "",
            f"Equipo: {self.var_equipo.get().strip()}" if self.var_equipo.get().strip() else "") if x)
        if incidente:
            tk.Label(cab, text=incidente, font=F["peq"], bg=P["panel"], fg=P["suave"]).pack(side="right")

        selector = tk.Frame(c, bg=P["panel"])
        selector.pack(fill="x", padx=28, pady=(4, 10))
        self._pestanas = {}
        for clave, texto in (("solucion", "Solución"), ("traza", "Traza de inferencia"),
                             ("explicacion", "Explicación")):
            lbl = tk.Label(selector, text=texto, font=F["boton"], bg=P["panel"], padx=12, pady=6,
                           cursor="hand2", highlightthickness=1)
            lbl.pack(side="left", padx=(0, 6))
            lbl.bind("<Button-1>", lambda e, k=clave: self._ver(k))
            self._pestanas[clave] = lbl

        pie = tk.Frame(c, bg=P["panel"])
        pie.pack(side="bottom", fill="x", padx=28, pady=(8, 20))
        Boton(pie, "Nuevo diagnóstico", self.reiniciar).pack(side="right")
        if self.pila:
            Boton(pie, "Corregir última respuesta", self.atras, "secundario").pack(side="left")

        marco = caja_texto(c)
        marco.pack(fill="both", expand=True, padx=28)
        self.txt_res = marco.texto
        self._ver("solucion")
        self.diagrama.animar()

    def _ver(self, clave):
        for k, lbl in self._pestanas.items():
            activo = k == clave
            lbl.configure(bg=P["azul"] if activo else P["panel"], fg="white" if activo else P["tinta"],
                          highlightbackground=P["azul"] if activo else P["linea"])
        t, res = self.txt_res, self.res
        segs = []
        if clave == "solucion":
            if not res.diagnosticos:
                segs += [("No se pudo determinar la falla\n", "h1"),
                         ("Los síntomas no coinciden con ninguna regla de diagnóstico. "
                          "Registre lo observado y escale el caso a la Dirección de TI.\n", "suave")]
            for i, d in enumerate(res.diagnosticos):
                sin_falla = d.no_es_falla
                if i:
                    segs.append(("\n", ))
                segs += [(d.diagnostico + "\n", "h1", "ok" if sin_falla else "falla"),
                         (f"Concluido por la regla {d.id}: {d.nombre}\n", "peq"),
                         *([(FRECUENCIA_TEXTO[d.frecuencia] + "\n", "frec_" + d.frecuencia)]
                           if d.frecuencia in FRECUENCIA_TEXTO else []),
                         ("Pasos para solucionarlo\n", "h2")]
                segs += [(f"{j}.  {s}\n", "paso") for j, s in enumerate(d.solucion, 1)]
        elif clave == "traza":
            segs.append(("Encadenamiento hacia adelante: en cada ciclo se arma el conjunto conflicto "
                         "y se dispara la regla de mayor prioridad.\n\n", "suave"))
            for paso in res.traza:
                regla = self.motor.regla(paso.regla_disparada)
                efecto = ("diagnóstico" if regla.es_diagnostico else
                          ", ".join(f"{h} = {v}" for h, v in paso.hechos_nuevos.items()))
                segs += [(f"Ciclo {paso.ciclo}\n", "h2"),
                         ("Conjunto conflicto  ", "suave"),
                         ("{" + ", ".join(paso.conjunto_conflicto) + "}\n", "mono"),
                         ("Se dispara          ", "suave"), (paso.regla_disparada, "kw"),
                         (f"  →  {efecto}\n", "mono")]
        else:
            segs.append(("Cómo se llegó a cada conclusión, desde la regla final hasta los síntomas.\n\n",
                         "suave"))
            for d in res.diagnosticos:
                for linea in self.motor.explicar(res, d.id):
                    if "se disparó" in linea:
                        segs.append((linea + "\n", "mono", "azul"))
                    else:
                        segs.append((linea + "\n", "mono"))
                segs.append(("\n", ))
        escribir(t, segs)

    def _refrescar(self, res):
        self.diagrama.actualizar(estado_nodos(res.hechos))
        numeros = numerar(self.pila)
        observados = [(h, res.hechos[h]) for h in self.pila if h in res.hechos]
        deducidos = [(h, v, res.origen[h]) for h, v in res.hechos.items() if res.origen[h] != ORIGEN_USUARIO]
        segs = [("Respuestas (árbol de preguntas)\n", "h2")]
        for h, v in observados:
            n = numeros.get(h, "")
            sangria = "   " * n.count(".")
            segs += [(f"{sangria}{n:<8}", "num"), (f"{h} = {v}\n", "mono")]
        if not observados:
            segs.append(("Aún no hay respuestas.\n", "suave"))
        segs.append(("Hechos deducidos\n", "h2"))
        for h, v, regla in deducidos:
            segs += [(f"{h} = {v}", "mono"), (f"   por {regla}\n", "regla")]
        if not deducidos:
            segs.append(("Ninguno todavía.\n", "suave"))
        segs.append(("Reglas disparadas\n", "h2"))
        disparadas = [p.regla_disparada for p in res.traza]
        segs.append(("  ".join(disparadas) + "\n" if disparadas else "Ninguna todavía.\n",
                     "mono" if disparadas else "suave"))
        escribir(self.txt_mem, segs)


# ---------------------------------------------------------------------------
# Vista: base de reglas
# ---------------------------------------------------------------------------
class MarcoDesplazable(tk.Frame):
    """Marco con barra de desplazamiento vertical para formularios largos."""

    def __init__(self, master):
        super().__init__(master, bg=P["panel"])
        self.canvas = tk.Canvas(self, bg=P["panel"], highlightthickness=0)
        barra = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview,
                              style="Fina.Vertical.TScrollbar")
        self.interior = tk.Frame(self.canvas, bg=P["panel"])
        ventana = self.canvas.create_window((0, 0), window=self.interior, anchor="nw")
        self.interior.bind("<Configure>",
                           lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(ventana, width=e.width))
        self.canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

    def desplazar(self, evento):
        if self.interior.winfo_height() <= self.canvas.winfo_height():
            return
        arriba = getattr(evento, "num", 0) == 4 or getattr(evento, "delta", 0) > 0
        self.canvas.yview_scroll(-2 if arriba else 2, "units")


def entrada(master, variable, width=None, fuente=None):
    return tk.Entry(master, textvariable=variable, width=width, font=fuente or F["cuerpo"],
                    relief="flat", bg=P["fondo"], fg=P["tinta"], highlightthickness=1,
                    highlightbackground=P["linea"], highlightcolor=P["azul"],
                    insertbackground=P["tinta"])


class FilaHecho(tk.Frame):
    """Una fila 'hecho = valor' del SI o del ENTONCES."""

    def __init__(self, master, editor, hecho="", valor=""):
        super().__init__(master, bg=P["panel"])
        self.editor = editor
        self.var_h, self.var_v = tk.StringVar(value=hecho), tk.StringVar(value=valor)
        self.cb_h = ttk.Combobox(self, textvariable=self.var_h, font=F["mono"],
                                 values=sorted(editor.hechos))
        tk.Label(self, text="=", font=F["mono"], bg=P["panel"], fg=P["suave"]).pack(side="left")
        self.cb_v = ttk.Combobox(self, textvariable=self.var_v, font=F["mono"],
                                 values=editor.hechos.get(hecho, []))
        self.cb_h.pack(side="left", fill="x", expand=True, before=self.winfo_children()[1], padx=(0, 6))
        self.cb_v.pack(side="left", fill="x", expand=True, padx=6)
        quitar = tk.Label(self, text="✕", font=F["negrita"], bg=P["panel"], fg=P["suave"],
                          cursor="hand2", padx=6)
        quitar.pack(side="left")
        quitar.bind("<Button-1>", lambda e: editor.quitar_fila(self))
        quitar.bind("<Enter>", lambda e: quitar.configure(fg=P["falla"]))
        quitar.bind("<Leave>", lambda e: quitar.configure(fg=P["suave"]))
        self.var_h.trace_add("write", self._hecho_cambio)
        self.var_v.trace_add("write", lambda *a: editor.marcar_cambio())
        for cb in (self.cb_h, self.cb_v):  # la rueda desplaza el formulario, no cambia el valor
            for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                cb.bind(ev, lambda e: (editor.scroll.desplazar(e), "break")[1])

    def _hecho_cambio(self, *a):
        self.cb_v.configure(values=self.editor.hechos.get(self.var_h.get().strip().lower(), []))
        self.editor.marcar_cambio()

    def leer(self):
        return self.var_h.get().strip().lower(), self.var_v.get().strip().lower()


class EditorRegla(tk.Frame):
    """Formulario para añadir una regla nueva o modificar una existente."""

    def __init__(self, master, vista):
        super().__init__(master, bg=P["panel"], highlightthickness=1, highlightbackground=P["linea"])
        self.vista, self.app = vista, vista.app
        self.original = None
        self.sucio = False
        self._cargando = True  # evita marcar cambios mientras se construye el formulario
        self.filas_si, self.filas_entonces = [], []

        cab = tk.Frame(self, bg=P["panel"])
        cab.pack(fill="x", padx=24, pady=(18, 6))
        self.lbl_titulo = tk.Label(cab, font=F["h1"], bg=P["panel"], fg=P["tinta"])
        self.lbl_titulo.pack(side="left")
        self.lbl_sucio = tk.Label(cab, text="", font=F["peq"], bg=P["panel"], fg="#9A6A00")
        self.lbl_sucio.pack(side="right")

        pie = tk.Frame(self, bg=P["panel"])
        pie.pack(side="bottom", fill="x", padx=24, pady=(8, 18))
        Boton(pie, "Guardar regla", self.guardar).pack(side="right")
        Boton(pie, "Descartar cambios", self.descartar, "secundario").pack(side="right", padx=(0, 8))
        self.btn_eliminar = Boton(pie, "Eliminar regla", self.eliminar, "secundario")
        self.lbl_estado = tk.Label(self, text="", font=F["peq"], bg=P["panel"], anchor="w",
                                   justify="left", wraplength=520)
        self.lbl_estado.pack(side="bottom", fill="x", padx=24)

        self.scroll = MarcoDesplazable(self)
        self.scroll.pack(fill="both", expand=True, padx=(24, 8))
        c = self.scroll.interior

        # Código, nombre, tipo y prioridad
        self.var_id, self.var_nombre = tk.StringVar(), tk.StringVar()
        self.var_tipo, self.var_prio = tk.StringVar(value="diagnostico"), tk.StringVar(value="50")
        self.var_diag = tk.StringVar()
        self.var_frec = tk.StringVar(value="Sin dato")
        for v in (self.var_id, self.var_nombre, self.var_prio, self.var_diag, self.var_frec):
            v.trace_add("write", lambda *a: self.marcar_cambio())
        self.var_tipo.trace_add("write", lambda *a: (self._mostrar_conclusion(), self.marcar_cambio()))

        fila = tk.Frame(c, bg=P["panel"])
        fila.pack(fill="x", pady=(4, 0), padx=(0, 12))
        col = self._campo(fila, "Código")
        col.pack(side="left")
        self.ent_id = entrada(col, self.var_id, width=8, fuente=F["mono"])
        self.ent_id.pack(fill="x", ipady=5)
        col = self._campo(fila, "Nombre")
        col.pack(side="left", fill="x", expand=True, padx=(12, 0))
        entrada(col, self.var_nombre).pack(fill="x", ipady=5)

        fila = tk.Frame(c, bg=P["panel"])
        fila.pack(fill="x", pady=(12, 0), padx=(0, 12))
        col = self._campo(fila, "Tipo de regla")
        col.pack(side="left")
        for valor, texto in (("intermedia", "Intermedia (deduce hechos)"), ("diagnostico", "Diagnóstico")):
            tk.Radiobutton(col, text=texto, value=valor, variable=self.var_tipo, font=F["cuerpo"],
                           bg=P["panel"], fg=P["tinta"], activebackground=P["panel"],
                           selectcolor=P["panel"], highlightthickness=0, cursor="hand2"
                           ).pack(side="left", padx=(0, 14))
        col = self._campo(fila, "Prioridad")
        col.pack(side="right")
        tk.Spinbox(col, from_=0, to=999, increment=5, textvariable=self.var_prio, width=6,
                   font=F["mono"], relief="flat", bg=P["fondo"], highlightthickness=1,
                   highlightbackground=P["linea"], highlightcolor=P["azul"],
                   buttonbackground=P["fondo"]).pack(ipady=4)

        # SI
        self._seccion(c, "SI", "Todas las condiciones deben cumplirse a la vez.")
        self.marco_si = tk.Frame(c, bg=P["panel"])
        self.marco_si.pack(fill="x", padx=(0, 12))
        self._enlace(c, "Agregar condición", lambda: self.agregar_fila("si"))

        # ENTONCES
        self._seccion(c, "ENTONCES", "")
        self.lbl_ayuda_entonces = c.winfo_children()[-1]
        self.marco_conclusion = tk.Frame(c, bg=P["panel"])
        self.marco_conclusion.pack(fill="x", padx=(0, 12))

        self.marco_entonces = tk.Frame(self.marco_conclusion, bg=P["panel"])
        self.filas_marco_entonces = tk.Frame(self.marco_entonces, bg=P["panel"])
        self.filas_marco_entonces.pack(fill="x")
        self._enlace(self.marco_entonces, "Agregar hecho deducido", lambda: self.agregar_fila("entonces"))

        self.marco_diag = tk.Frame(self.marco_conclusion, bg=P["panel"])
        col = self._campo(self.marco_diag, "Diagnóstico")
        col.pack(fill="x")
        entrada(col, self.var_diag).pack(fill="x", ipady=5)
        col = self._campo(self.marco_diag, "Frecuencia según el área de TI")
        col.pack(fill="x", pady=(10, 0))
        ttk.Combobox(col, textvariable=self.var_frec, values=["Sin dato", "Alta", "Media", "Baja"],
                     state="readonly", font=F["cuerpo"], width=12).pack(anchor="w")
        col = self._campo(self.marco_diag, "Pasos de solución (uno por línea)")
        col.pack(fill="x", pady=(10, 0))
        self.txt_sol = tk.Text(col, height=5, wrap="word", font=F["cuerpo"], relief="flat",
                               bg=P["fondo"], fg=P["tinta"], highlightthickness=1,
                               highlightbackground=P["linea"], highlightcolor=P["azul"],
                               insertbackground=P["tinta"], padx=8, pady=6, undo=True)
        self.txt_sol.pack(fill="x")
        self.txt_sol.bind("<<Modified>>", self._sol_modificada)

        # Vista previa
        self._seccion(c, "Vista previa", "Así queda la regla en la base de conocimiento.")
        self.lbl_previa = tk.Label(c, font=F["mono"], bg=P["azul_claro"], fg=P["tinta"],
                                   justify="left", anchor="w", padx=12, pady=10)
        self.lbl_previa.pack(fill="x", padx=(0, 12), pady=(0, 16))
        self.lbl_previa.bind("<Configure>", lambda e: self.lbl_previa.configure(wraplength=e.width - 24))
        self._cargando = False

    # ----------------------------- construcción -----------------------------
    def _campo(self, master, etiqueta):
        col = tk.Frame(master, bg=P["panel"])
        tk.Label(col, text=etiqueta, font=F["peq"], bg=P["panel"], fg=P["suave"]).pack(anchor="w", pady=(0, 3))
        return col

    def _seccion(self, master, titulo, ayuda):
        tk.Label(master, text=titulo, font=F["mono_negrita"], bg=P["panel"],
                 fg=P["azul"]).pack(anchor="w", pady=(18, 0))
        tk.Label(master, text=ayuda, font=F["peq"], bg=P["panel"], fg=P["suave"]).pack(anchor="w", pady=(0, 6))

    def _enlace(self, master, texto, comando):
        lbl = tk.Label(master, text="+ " + texto, font=F["boton"], bg=P["panel"], fg=P["azul"], cursor="hand2")
        lbl.pack(anchor="w", pady=(6, 0))
        lbl.bind("<Button-1>", lambda e: comando())

    @property
    def hechos(self):
        return hechos_conocidos(self.app.reglas)

    def agregar_fila(self, donde, hecho="", valor=""):
        destino = self.marco_si if donde == "si" else self.filas_marco_entonces
        fila = FilaHecho(destino, self, hecho, valor)
        fila.pack(fill="x", pady=3)
        (self.filas_si if donde == "si" else self.filas_entonces).append(fila)
        self.marcar_cambio()
        return fila

    def quitar_fila(self, fila):
        for lista in (self.filas_si, self.filas_entonces):
            if fila in lista:
                lista.remove(fila)
        fila.destroy()
        self.marcar_cambio()

    def _mostrar_conclusion(self):
        diag = self.var_tipo.get() == "diagnostico"
        self.marco_entonces.pack_forget()
        self.marco_diag.pack_forget()
        (self.marco_diag if diag else self.marco_entonces).pack(fill="x")
        self.lbl_ayuda_entonces.configure(
            text="Falla concluida y cómo solucionarla." if diag else
                 "Hechos nuevos que se agregan a la memoria de trabajo.")

    def _sol_modificada(self, _):
        if self.txt_sol.edit_modified():
            self.marcar_cambio()
            self.txt_sol.edit_modified(False)

    # ----------------------------- estado -----------------------------
    def cargar(self, regla):
        """Carga una regla existente, o un formulario vacío si regla es None."""
        self._cargando = True
        self.original = regla
        for f in self.filas_si + self.filas_entonces:
            f.destroy()
        self.filas_si, self.filas_entonces = [], []
        if regla:
            self.var_id.set(regla.id)
            self.var_nombre.set(regla.nombre)
            self.var_tipo.set("diagnostico" if regla.es_diagnostico else "intermedia")
            self.var_prio.set(str(regla.prioridad))
            self.var_frec.set((regla.frecuencia or "sin dato").capitalize())
            self.var_diag.set(regla.diagnostico or "")
            sol = "\n".join(regla.solucion)
            for h, v in regla.si.items():
                self.agregar_fila("si", h, v)
            for h, v in regla.entonces.items():
                self.agregar_fila("entonces", h, v)
        else:
            self.var_id.set(self._siguiente_id())
            self.var_nombre.set("")
            self.var_tipo.set("diagnostico")
            self.var_prio.set("50")
            self.var_frec.set("Sin dato")
            self.var_diag.set("")
            sol = ""
            self.agregar_fila("si")
        if not self.filas_entonces:
            self.agregar_fila("entonces")
        self.txt_sol.delete("1.0", "end")
        self.txt_sol.insert("1.0", sol)
        self.txt_sol.edit_modified(False)
        self.txt_sol.edit_reset()
        self.ent_id.configure(state="disabled" if regla else "normal",
                              disabledbackground=P["pendiente_claro"], disabledforeground=P["suave"])
        self.lbl_titulo.configure(text=f"Modificar regla {regla.id}" if regla else "Nueva regla")
        if regla:
            self.btn_eliminar.pack(side="left")
        else:
            self.btn_eliminar.pack_forget()
        self._mostrar_conclusion()
        self._cargando = False
        self.sucio = False
        self.lbl_sucio.configure(text="")
        self.estado("")
        self._actualizar_previa()
        self.scroll.canvas.yview_moveto(0)

    def marcar_cambio(self):
        if self._cargando:
            return
        self.sucio = True
        self.lbl_sucio.configure(text="Cambios sin guardar")
        self.estado("")
        self._actualizar_previa()

    def estado(self, texto, tipo="ok"):
        self.lbl_estado.configure(text=texto, fg=P["ok"] if tipo == "ok" else P["falla"])

    def _actualizar_previa(self):
        try:
            self.lbl_previa.configure(text=self._leer(validar_id=False).como_texto(), fg=P["tinta"])
        except ValueError as e:
            self.lbl_previa.configure(text=str(e), fg=P["suave"])

    def _siguiente_id(self):
        numeros = [int(r.id[1:]) for r in self.app.reglas if re.fullmatch(r"R\d+", r.id)]
        return f"R{max(numeros, default=0) + 1}"

    # ----------------------------- lectura y validación -----------------------------
    def _leer_filas(self, filas, seccion):
        resultado = {}
        for f in filas:
            h, v = f.leer()
            if not h and not v:
                continue
            if not h or not v:
                raise ValueError(f"Complete el hecho y el valor de cada fila del {seccion}.")
            if not re.fullmatch(r"[a-z_][a-z0-9_]*", h) or not re.fullmatch(r"[a-z0-9_]+", v):
                raise ValueError("Use solo minúsculas sin tildes, números y guion bajo en hechos y valores "
                                 "(ejemplo: ping_gateway = si).")
            if h in resultado:
                raise ValueError(f"El hecho '{h}' aparece dos veces en el {seccion}.")
            resultado[h] = v
        return resultado

    def _leer(self, validar_id=True):
        rid = self.var_id.get().strip().upper()
        if not re.fullmatch(r"R\d+", rid):
            raise ValueError("El código debe tener la forma R35.")
        if validar_id and self.original is None and any(r.id == rid for r in self.app.reglas):
            raise ValueError(f"Ya existe una regla con el código {rid}.")
        nombre = self.var_nombre.get().strip()
        if not nombre:
            raise ValueError("Escriba un nombre para la regla.")
        try:
            prioridad = int(self.var_prio.get())
        except ValueError:
            raise ValueError("La prioridad debe ser un número entero.")
        si = self._leer_filas(self.filas_si, "SI")
        if not si:
            raise ValueError("Agregue al menos una condición en el SI.")
        if self.var_tipo.get() == "intermedia":
            entonces = self._leer_filas(self.filas_entonces, "ENTONCES")
            if not entonces:
                raise ValueError("Agregue al menos un hecho deducido en el ENTONCES.")
            return Regla(rid, nombre, si, entonces, prioridad=prioridad)
        diagnostico = self.var_diag.get().strip()
        if not diagnostico:
            raise ValueError("Escriba el diagnóstico que concluye la regla.")
        pasos = tuple(l.strip() for l in self.txt_sol.get("1.0", "end").splitlines() if l.strip())
        if not pasos:
            raise ValueError("Escriba al menos un paso de solución.")
        frecuencia = {"Alta": "alta", "Media": "media", "Baja": "baja"}.get(self.var_frec.get())
        return Regla(rid, nombre, si, diagnostico=diagnostico, solucion=pasos, prioridad=prioridad,
                     frecuencia=frecuencia)

    def _avisos(self, regla):
        """Condiciones que nunca podrían cumplirse con la base actual."""
        otras = [r for r in self.app.reglas if r.id != regla.id]
        alcanzables = hechos_conocidos(otras)
        avisos = []
        for h, v in regla.si.items():
            if h not in alcanzables:
                avisos.append(f"Ningún síntoma ni regla produce el hecho '{h}'.")
            elif v not in alcanzables[h]:
                avisos.append(f"El hecho '{h}' nunca toma el valor '{v}' "
                              f"(valores posibles: {', '.join(alcanzables[h])}).")
        if avisos:
            avisos.append("Con estas condiciones la regla nunca se disparará.")
        return avisos

    # ----------------------------- acciones -----------------------------
    def guardar(self):
        try:
            regla = self._leer()
        except ValueError as e:
            self.estado(str(e), "falla")
            return
        avisos = self._avisos(regla)
        if avisos and not messagebox.askyesno("Revisar regla", "\n\n".join(avisos) + "\n\n¿Guardar de todos modos?"):
            return
        reglas = list(self.app.reglas)
        if self.original:
            reglas[[r.id for r in reglas].index(self.original.id)] = regla
        elif regla.es_diagnostico:
            reglas.append(regla)
        else:  # las intermedias se ubican junto a las demás intermedias
            pos = max((i for i, r in enumerate(reglas) if not r.es_diagnostico), default=-1) + 1
            reglas.insert(pos, regla)
        accion = "modificada" if self.original else "añadida"
        if self.app.actualizar_reglas(reglas):
            self.sucio = False
            self.vista.refrescar(seleccionar=regla.id)
            self.estado(f"Regla {regla.id} {accion} y guardada en datos/reglas.json.")

    def descartar(self):
        self.cargar(self.original)

    def eliminar(self):
        r = self.original
        if not r:
            return
        otras = [x for x in self.app.reglas if x.id != r.id]
        producidos_por_otras = hechos_conocidos(otras)
        dependientes = sorted({x.id for x in otras for h, v in x.si.items()
                               if r.entonces.get(h) == v and v not in producidos_por_otras.get(h, [])})
        mensaje = f"¿Eliminar la regla {r.id} ({r.nombre})?"
        if dependientes:
            mensaje += (f"\n\nLas reglas {', '.join(dependientes)} dependen de un hecho que solo deduce "
                        f"{r.id}; dejarán de dispararse.")
        if not messagebox.askyesno("Eliminar regla", mensaje, icon="warning"):
            return
        if self.app.actualizar_reglas(otras):
            self.sucio = False
            self.vista.refrescar()
            self.estado(f"Regla {r.id} eliminada.")


class VistaReglas(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=P["fondo"])
        self.app = app
        self._ignorar = False
        self._actual = None

        cuerpo = tk.Frame(self, bg=P["fondo"])
        cuerpo.pack(fill="both", expand=True, padx=24, pady=18)
        cuerpo.columnconfigure(0, weight=5, uniform="r")
        cuerpo.columnconfigure(1, weight=6, uniform="r")
        cuerpo.rowconfigure(0, weight=1)

        izq = tarjeta(cuerpo)
        izq.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        tk.Label(izq, text="Base de conocimiento", font=F["h1"], bg=P["panel"],
                 fg=P["tinta"]).pack(anchor="w", padx=22, pady=(18, 0))
        self.lbl_resumen = tk.Label(izq, font=F["peq"], bg=P["panel"], fg=P["suave"])
        self.lbl_resumen.pack(anchor="w", padx=22)

        barra = tk.Frame(izq, bg=P["panel"])
        barra.pack(fill="x", padx=22, pady=(14, 10))
        Boton(barra, "Añadir regla", self.nueva).pack(side="right", padx=(10, 0))
        self.busqueda = tk.StringVar()
        tk.Label(barra, text="Buscar", font=F["peq"], bg=P["panel"], fg=P["suave"]).pack(side="left", padx=(0, 8))
        entrada(barra, self.busqueda).pack(side="left", fill="x", expand=True, ipady=6)
        self.busqueda.trace_add("write", lambda *a: self.refrescar(seleccionar=self._actual))

        pie = tk.Frame(izq, bg=P["panel"])
        pie.pack(side="bottom", fill="x", padx=22, pady=(8, 18))
        Boton(pie, "Restaurar reglas originales", self.restaurar, "secundario").pack(side="left")

        marco = tk.Frame(izq, bg=P["panel"])
        marco.pack(fill="both", expand=True, padx=22)
        self.tabla = ttk.Treeview(marco, columns=("id", "nombre", "tipo"), show="headings",
                                  style="Reglas.Treeview", selectmode="browse")
        for col, texto, ancho, estirar in (("id", "Regla", 64, False), ("nombre", "Nombre", 220, True),
                                           ("tipo", "Tipo", 100, False)):
            self.tabla.heading(col, text=texto, anchor="w")
            self.tabla.column(col, width=ancho, stretch=estirar, anchor="w")
        self.tabla.tag_configure("diag", foreground=P["tinta"])
        self.tabla.tag_configure("inter", foreground=P["suave"])
        barra_t = ttk.Scrollbar(marco, orient="vertical", command=self.tabla.yview,
                                style="Fina.Vertical.TScrollbar")
        self.tabla.configure(yscrollcommand=barra_t.set)
        barra_t.pack(side="right", fill="y")
        self.tabla.pack(side="left", fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self._seleccion)

        self.editor = EditorRegla(cuerpo, self)
        self.editor.grid(row=0, column=1, sticky="nsew")

        self.refrescar()
        primera = self.tabla.get_children()
        if primera:
            self._seleccionar(primera[0])

    def _confirmar_descarte(self):
        if not self.editor.sucio:
            return True
        return messagebox.askyesno("Cambios sin guardar",
                                   "La regla que está editando tiene cambios sin guardar. ¿Descartarlos?")

    def _seleccionar(self, rid):
        self._ignorar = True
        self.tabla.selection_set(rid)
        self.tabla.see(rid)
        self._ignorar = False
        self._actual = rid
        self.editor.cargar(self.app.motor.regla(rid))

    def _seleccion(self, _):
        if self._ignorar or not self.tabla.selection():
            return
        rid = self.tabla.selection()[0]
        if rid == self._actual:
            return
        if not self._confirmar_descarte():
            self._ignorar = True
            if self._actual and self.tabla.exists(self._actual):
                self.tabla.selection_set(self._actual)
            else:
                self.tabla.selection_remove(rid)
            self._ignorar = False
            return
        self._seleccionar(rid)

    def refrescar(self, seleccionar=None):
        filtro = self.busqueda.get().strip().lower()
        self._ignorar = True
        self.tabla.delete(*self.tabla.get_children())
        for r in self.app.reglas:
            texto = (r.como_texto() + r.nombre + " ".join(r.solucion)).lower()
            if filtro in texto:
                self.tabla.insert("", "end", iid=r.id, values=(r.id, r.nombre,
                                  "Diagnóstico" if r.es_diagnostico else "Intermedia"),
                                  tags=("diag" if r.es_diagnostico else "inter",))
        self._ignorar = False
        n_int = sum(not r.es_diagnostico for r in self.app.reglas)
        self.lbl_resumen.configure(text=f"{len(self.app.reglas)} reglas: {n_int} intermedias y "
                                        f"{len(self.app.reglas) - n_int} de diagnóstico.")
        if seleccionar and self.tabla.exists(seleccionar):
            self._ignorar = True
            self.tabla.selection_set(seleccionar)
            self.tabla.see(seleccionar)
            self._ignorar = False
            self._actual = seleccionar
            if not self.editor.sucio:
                self.editor.cargar(self.app.motor.regla(seleccionar))
        elif seleccionar is None and not self.editor.sucio:
            self._actual = None
            self.editor.cargar(None)

    def nueva(self):
        if not self._confirmar_descarte():
            return
        self._ignorar = True
        self.tabla.selection_remove(*self.tabla.selection())
        self._ignorar = False
        self._actual = None
        self.editor.cargar(None)

    def restaurar(self):
        if not messagebox.askyesno("Restaurar reglas originales",
                                   "Se perderán todas las reglas añadidas y los cambios hechos. ¿Continuar?",
                                   icon="warning"):
            return
        if self.app.actualizar_reglas(restaurar_predeterminadas()):
            self.editor.sucio = False
            self.refrescar()
            primera = self.tabla.get_children()
            if primera:
                self._seleccionar(primera[0])
            self.editor.estado("Se restauraron las reglas originales.")


# ---------------------------------------------------------------------------
# Vista: casos de prueba
# ---------------------------------------------------------------------------
class VistaCasos(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=P["fondo"])
        self.app = app
        tk.Label(self, text="Casos de prueba", font=F["h1"], bg=P["fondo"],
                 fg=P["tinta"]).pack(anchor="w", padx=24, pady=(20, 0))
        tk.Label(self, text="Elija un caso para cargar sus síntomas y ver cómo razona el sistema.",
                 font=F["cuerpo"], bg=P["fondo"], fg=P["suave"]).pack(anchor="w", padx=24, pady=(0, 12))
        self.rejilla = tk.Frame(self, bg=P["fondo"])
        self.rejilla.pack(fill="both", expand=True, padx=18)
        self.reconstruir()

    def reconstruir(self):
        for w in self.rejilla.winfo_children():
            w.destroy()
        columnas = 3
        for c in range(columnas):
            self.rejilla.columnconfigure(c, weight=1, uniform="caso")
        for i, (nombre, hechos, esperado) in enumerate(CASOS):
            self._tarjeta(self.rejilla, nombre, hechos, esperado).grid(
                row=i // columnas, column=i % columnas, sticky="nsew", padx=6, pady=6)

    def _tarjeta(self, master, nombre, hechos, esperado):
        existe = any(r.id == esperado for r in self.app.reglas)
        texto_diag = self.app.motor.regla(esperado).diagnostico if existe else \
            f"La regla {esperado} ya no está en la base de conocimiento."
        t = tk.Frame(master, bg=P["panel"], highlightthickness=1, highlightbackground=P["linea"], cursor="hand2")
        a = tk.Label(t, text=nombre, font=F["negrita"], bg=P["panel"], fg=P["tinta"], anchor="w")
        b = tk.Label(t, text=f"{len(hechos)} síntomas, diagnóstico esperado {esperado}",
                     font=F["peq"], bg=P["panel"], fg=P["suave"], anchor="w")
        d = tk.Label(t, text=texto_diag, font=F["peq"], bg=P["panel"], fg=P["falla"] if existe else P["suave"],
                     anchor="w", justify="left", wraplength=300)
        a.pack(fill="x", padx=16, pady=(14, 0))
        b.pack(fill="x", padx=16)
        d.pack(fill="x", padx=16, pady=(6, 14))
        for w in (t, a, b, d):
            w.bind("<Enter>", lambda e: t.configure(highlightbackground=P["azul"]))
            w.bind("<Leave>", lambda e: t.configure(highlightbackground=P["linea"]))
            w.bind("<Button-1>", lambda e, h=hechos: self.app.abrir_caso(h))
        return t


# ---------------------------------------------------------------------------
# Ventana principal
# ---------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sistema experto de conectividad - Laboratorios USAT")
        self.geometry("1220x800")
        self.minsize(1060, 720)
        self.configure(bg=P["fondo"])
        self._crear_fuentes()
        self._estilos()
        self.reglas = cargar_reglas()
        self.motor = MotorInferencia(self.reglas)

        self._cabecera()
        cont = tk.Frame(self, bg=P["fondo"])
        cont.pack(fill="both", expand=True)
        self.vistas = {"diag": VistaDiagnostico(cont, self), "reglas": VistaReglas(cont, self),
                       "casos": VistaCasos(cont, self)}
        self.bind("<Key>", self._tecla)
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(ev, self._rueda, add="+")
        self.mostrar("diag")

    def actualizar_reglas(self, reglas):
        """Guarda la nueva base de reglas y reinicia el motor de inferencia."""
        try:
            MotorInferencia(reglas)
            guardar_reglas(reglas)
        except (OSError, ValueError) as e:
            messagebox.showerror("No se pudo guardar", f"No se pudo guardar la base de reglas: {e}")
            return False
        self.reglas = list(reglas)
        self.motor = MotorInferencia(self.reglas)
        self.vistas["diag"].reiniciar()
        self.vistas["casos"].reconstruir()
        return True

    def _rueda(self, evento):
        w = self.winfo_containing(evento.x_root, evento.y_root)
        while w is not None:
            if isinstance(w, MarcoDesplazable):
                w.desplazar(evento)
                return
            if isinstance(w, tk.Text):
                return
            w = w.master

    def _crear_fuentes(self):
        familias = set(tkfont.families(self))

        def elegir(opciones, defecto):
            return next((f for f in opciones if f in familias), defecto)

        sans = elegir(["Segoe UI", "SF Pro Text", "Helvetica Neue", "Ubuntu", "DejaVu Sans"], "Helvetica")
        mono = elegir(["Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono"], "Courier")
        F.update({
            "titulo": (sans, 19, "bold"), "h1": (sans, 16, "bold"), "h2": (sans, 12, "bold"),
            "pregunta": (sans, 16, "bold"), "opcion": (sans, 12), "cuerpo": (sans, 11),
            "negrita": (sans, 11, "bold"), "peq": (sans, 10), "boton": (sans, 10, "bold"),
            "simbolo": (sans, 15, "bold"), "mono": (mono, 10), "mono_negrita": (mono, 10, "bold"),
            "pestana": (sans, 11, "bold"),
        })

    def _estilos(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Fina.Vertical.TScrollbar", gripcount=0, background=P["linea"], troughcolor=P["panel"],
                    bordercolor=P["panel"], lightcolor=P["linea"], darkcolor=P["linea"], arrowsize=0, width=8)
        s.map("Fina.Vertical.TScrollbar", background=[("active", P["pendiente"])])
        s.configure("Reglas.Treeview", background=P["panel"], fieldbackground=P["panel"],
                    foreground=P["tinta"], rowheight=30, font=F["cuerpo"], borderwidth=0)
        s.configure("Reglas.Treeview.Heading", background=P["fondo"], foreground=P["suave"],
                    font=F["peq"], relief="flat", borderwidth=0, padding=(4, 6))
        s.map("Reglas.Treeview", background=[("selected", P["azul_claro"])],
              foreground=[("selected", P["azul"])])
        s.map("Reglas.Treeview.Heading", background=[("active", P["fondo"])])
        s.layout("Reglas.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        s.configure("TCombobox", fieldbackground=P["fondo"], background=P["panel"], foreground=P["tinta"],
                    bordercolor=P["linea"], lightcolor=P["fondo"], darkcolor=P["fondo"],
                    arrowcolor=P["suave"], padding=4)
        s.map("TCombobox", bordercolor=[("focus", P["azul"])], fieldbackground=[("readonly", P["fondo"])])
        self.option_add("*TCombobox*Listbox.font", F["mono"])

    def _cabecera(self):
        cab = tk.Frame(self, bg=P["panel"])
        cab.pack(fill="x")
        izq = tk.Frame(cab, bg=P["panel"])
        izq.pack(side="left", padx=26, pady=(14, 0))
        tk.Label(izq, text="Diagnóstico de conectividad", font=F["titulo"], bg=P["panel"],
                 fg=P["tinta"]).pack(anchor="w")
        tk.Label(izq, text="Sistema experto basado en reglas para los laboratorios de cómputo de la USAT",
                 font=F["cuerpo"], bg=P["panel"], fg=P["suave"]).pack(anchor="w", pady=(0, 14))

        der = tk.Frame(cab, bg=P["panel"])
        der.pack(side="right", padx=20, fill="y")
        self._tabs = {}
        for clave, texto in (("diag", "Diagnóstico"), ("reglas", "Reglas"), ("casos", "Casos de prueba")):
            marco = tk.Frame(der, bg=P["panel"])
            marco.pack(side="left", fill="y", padx=4)
            lbl = tk.Label(marco, text=texto, font=F["pestana"], bg=P["panel"], padx=12, cursor="hand2")
            lbl.pack(fill="both", expand=True)
            barra = tk.Frame(marco, height=3, bg=P["panel"])
            barra.pack(fill="x", side="bottom")
            lbl.bind("<Button-1>", lambda e, k=clave: self.mostrar(k))
            self._tabs[clave] = (lbl, barra)
        tk.Frame(self, bg=P["linea"], height=1).pack(fill="x")

    def mostrar(self, clave):
        for k, v in self.vistas.items():
            v.pack_forget()
            lbl, barra = self._tabs[k]
            lbl.configure(fg=P["azul"] if k == clave else P["suave"])
            barra.configure(bg=P["azul"] if k == clave else P["panel"])
        self.vistas[clave].pack(fill="both", expand=True)
        self.actual = clave

    def abrir_caso(self, hechos):
        self.mostrar("diag")
        self.update_idletasks()
        self.vistas["diag"].cargar_caso(hechos)

    def _tecla(self, evento):
        if self.actual == "diag" and not isinstance(evento.widget, tk.Entry):
            self.vistas["diag"].tecla(evento)


def iniciar():
    try:  # texto nítido en pantallas de alta resolución (Windows)
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    App().mainloop()


if __name__ == "__main__":
    iniciar()
