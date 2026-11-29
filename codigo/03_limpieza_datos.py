# Nombres y apellidos: Vania Adriana Egas Araujo
# Código de matrícula: 2024200498D
# Tema N.º 82 del temario: Apalancamiento operativo y financiero en la industria manufacturera peruana
# Fecha de extracción: 2026-11-28
"""
Script 03 — Limpieza de los datos y construcción de la base procesada.

Qué hace:
  Lee los crudos que guardaron los scripts 01 y 02, tal como los entregaron
  las fuentes (no los modifica), y construye
  datos_procesados/datos_procesados_2024200498D.csv: una fila por emisora y
  trimestre (20 emisoras × 56 trimestres, 2012T1-2025T4).
    - SMV (script 02): datos_crudos/smv/*.html, un estado financiero
      individual por emisora y trimestre (2011T1-2025T4). Se leen las tablas
      del estado de situación financiera (grdBalanceGeneral) y del estado de
      resultados (grdEstadoGP).
    - BCRP (script 01): datos_crudos/bcrp/*.json, series mensuales del PBI
      manufacturero no primario (PN01764AM), del IPC de Lima Metropolitana
      (PN38705PM) y del tipo de cambio (PN01207PM).
  El año 2011 solo se usa para las comparaciones con el mismo trimestre del
  año anterior (t-4); no entra en la base.

Etapas (se elige con --etapa):
  diagnostico  Revisa los crudos y escribe en el log lo que encuentra
               (encabezados, títulos de cada partida por año, signos, ceros y
               vacíos, utilidad neta, arrendamientos, subsidiarias, cuadre de
               la ganancia bruta, moneda y series del BCRP). No crea archivos.
               Sus resultados justifican las reglas de la etapa limpieza.
  limpieza     Construye la base procesada, deja en el log los controles de
               calidad y el SHA-256 del archivo.

Ejecución (desde la raíz del proyecto):
    python codigo/03_limpieza_datos.py --etapa diagnostico
    python codigo/03_limpieza_datos.py --etapa limpieza

Reglas principales (detalle en los comentarios de cada bloque):
  1. Cada partida se identifica por su título y su sección: la SMV no trae
     códigos de cuenta. Los títulos cambian según la versión de la taxonomía
     de la SMV; la tabla TITULOS reúne los equivalentes.
  2. Del estado de resultados se usa la columna «Específico» del trimestre
     del reporte; del balance, el saldo al cierre del trimestre.
  3. Los montos de la SMV se guardan como vienen en el crudo (moneda y signo
     de la fuente). Una celda vacía queda vacía: no es 0 y no se rellena.
  4. Moneda: la unidad se lee del título de cada estado. Indeco y Quimpac
     (desde 2015T4) reportan en dólares; el rótulo de Alicorp 2025T4 dice
     dólares, pero sus cifras están en soles (regla UNIDAD_CORREGIDA). Solo
     el activo total y los ingresos se convierten a soles (columnas
     activo_total_soles e ingresos_soles), con el tipo de cambio promedio
     del trimestre, porque son las únicas variables que usan montos en
     nivel (ln_activos) o de dos trimestres distintos (crec_ventas). Los
     grados de apalancamiento, el ROA, la tangibilidad y el endeudamiento son
     cocientes del mismo trimestre: la moneda se cancela. Limitación: el
     activo, que es un saldo, se convierte con el tipo de cambio promedio y
     no con el de cierre.
  5. GAO, GAF y GAT se calculan en todas las filas donde la división existe.
     Las columnas estado_gao y estado_gaf indican si cada valor tiene sentido
     (la fórmula de punto pierde sentido con pérdidas o cerca del punto de
     equilibrio; Dudycz, 2024); el script 04 usa solo las filas válidas.
  6. Exclusiones: desde 2022T1 salen de la base UNACEM (45) y Compañía
     Universal Textil (57255), porque ya no tienen actividad manufacturera
     propia (constante EXCLUSIONES; evidencia en incidencias_fuente.md).
     La base queda con 1 088 filas emisora-trimestre.

Fuentes (APA 7.ª):
  Banco Central de Reserva del Perú. (2026). BCRPData [Series PN01764AM,
    PN38705PM y PN01207PM]. Consultado el 23 y el 28 de noviembre de 2026.
    https://estadisticas.bcrp.gob.pe/estadisticas/series/api
  Superintendencia del Mercado de Valores. (2026). Información financiera de
    emisores [Estados financieros intermedios individuales]. Sistema de
    Información del Mercado de Valores (SIMV). Consultado el 26 de noviembre
    de 2026. https://www.smv.gob.pe/simv/Frm_InformacionFinanciera

Fecha de extracción (línea 4): la de la última descarga de los datos que
procesa este script (tipo de cambio, 2026-11-28). El PBI y el IPC se
descargaron el 2026-11-23 y los estados financieros el 2026-11-26; el log
registra cada descarga.

Uso de inteligencia artificial:
  Este script se escribió con apoyo de un asistente de IA (Claude, de
  Anthropic) para redactar y revisar el código. La estudiante decidió las
  variables, las fórmulas y las reglas, ejecutó el script y revisó sus
  resultados.
"""

import argparse
import hashlib
import json
import math
import platform
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import bs4
import pandas as pd
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# RUTAS (relativas a la raíz del proyecto)
# ---------------------------------------------------------------------------
CODIGO_MATRICULA = "2024200498D"
RAIZ = Path(__file__).resolve().parent.parent
CARPETA_SMV = RAIZ / "datos_crudos" / "smv"
CARPETA_BCRP = RAIZ / "datos_crudos" / "bcrp"
RUTA_LOG = RAIZ / "log_ejecucion.txt"
RUTA_BASE = RAIZ / "datos_procesados" / f"datos_procesados_{CODIGO_MATRICULA}.csv"

# ---------------------------------------------------------------------------
# PARÁMETROS DEL ESTUDIO
# ---------------------------------------------------------------------------
FECHA_INICIO = "2012T1"          # primer trimestre de la base
FECHA_CORTE = "2025T4"           # último trimestre de la base
ANIO_PREVIO = 2011               # solo para t-4 (no entra en la base)
EMISORAS_ESPERADAS = 20          # resultado de la selección del script 02
TRIMESTRES_CRUDO = 60            # 2011T1-2025T4 por emisora

SERIE_PBI = "PN01764AM"
SERIE_IPC = "PN38705PM"
SERIE_TC = "PN01207PM"

# Títulos aceptados para cada partida (normalizados: mayúsculas, sin tildes).
# Tabla: «gp» = estado de resultados; «bg» = balance. Sección: solo para
# «Otros Pasivos Financieros», que aparece en el pasivo corriente y en el no
# corriente con el mismo título. Equivalencias por taxonomía:
#   - Utilidad operativa: «Ganancia (Pérdida) Operativa» (2011-2012 y desde
#     2017) y «Ganancia (Pérdida) por actividades de operación» (Taxonomía
#     SMV 2012, Res. SMV N.º 039-2012-SMV/01; estados intermedios
#     2013-2016).
#   - PPE: «Propiedades, Planta y Equipo (neto)» (2011-2016) y «Propiedades,
#     Planta y Equipo» (Taxonomía SMV 2016, Res. SMV N.º 016-2015-SMV/01;
#     desde 2017); en ambos casos es el
#     valor neto (concepto XBRL PropertyPlantAndEquipment).
#   - Activo total: «TOTAL DE ACTIVOS» y «TOTAL ACTIVOS».
#   - Ingresos: en 2011-2012 «Ingresos de Actividades Ordinarias» es una
#     línea de encabezado (viene en 0) y el monto está en «Total de Ingresos
#     de Actividades Ordinarias»; desde 2013 la primera línea trae el monto.
#     Por eso el total va primero (los títulos se prueban en este orden).
# La utilidad neta es la del ejercicio (incluye operaciones discontinuadas;
# la etapa diagnostico cuenta los trimestres donde estas son distintas de 0).
TITULOS = {
    "ingresos":             ("gp", None, ["TOTAL DE INGRESOS DE ACTIVIDADES ORDINARIAS",
                                          "INGRESOS DE ACTIVIDADES ORDINARIAS"]),
    "costo_ventas":         ("gp", None, ["COSTO DE VENTAS"]),
    "ganancia_bruta":       ("gp", None, ["GANANCIA (PERDIDA) BRUTA"]),
    "utilidad_operativa":   ("gp", None, ["GANANCIA (PERDIDA) OPERATIVA",
                                          "GANANCIA (PERDIDA) POR ACTIVIDADES DE OPERACION"]),
    "gasto_financiero":     ("gp", None, ["GASTOS FINANCIEROS"]),
    "utilidad_neta":        ("gp", None, ["GANANCIA (PERDIDA) NETA DEL EJERCICIO"]),
    "activo_total":         ("bg", None, ["TOTAL DE ACTIVOS", "TOTAL ACTIVOS"]),
    "ppe_neto":             ("bg", None, ["PROPIEDADES, PLANTA Y EQUIPO",
                                          "PROPIEDADES, PLANTA Y EQUIPO (NETO)"]),
    "otros_pas_fin_corr":   ("bg", "PASIVO CORRIENTE", ["OTROS PASIVOS FINANCIEROS"]),
    "otros_pas_fin_nocorr": ("bg", "PASIVO NO CORRIENTE", ["OTROS PASIVOS FINANCIEROS"]),
}

# Partidas en las que una celda vacía se toma como 0. Por defecto, ninguna:
# una celda vacía es un dato faltante y no se rellena. Si la etapa
# diagnostico muestra que una partida viene vacía cuando la empresa no tiene
# deuda (por ejemplo, «Otros Pasivos Financieros»), la decisión de agregarla
# aquí se toma con esa evidencia y se documenta en el diccionario.
VACIO_COMO_CERO = set()


# Emisora-trimestres que salen de la base (regla 6 del docstring): desde 2022T1 estas dos
# emisoras no tienen actividad manufacturera propia (UNACEM 45 y Compañía
# Universal Textil 57255; evidencia en incidencias_fuente.md). La etapa
# limpieza comprueba que el costo de ventas sea 0 en cada trimestre excluido;
# si no lo es, se detiene.
EXCLUSIONES = {"45": "2022T1", "57255": "2022T1"}

# Unidades del título de cada estado: moneda de origen.
UNIDADES = {"EN MILES DE NUEVOS SOLES": "PEN", "EN MILES DE SOLES": "PEN",
            "EN MILES DE DOLARES": "USD"}

# Orden fijo de las columnas de la base (29).
COLUMNAS = ["codigo_smv", "emisora", "periodo",
            "ingresos", "costo_ventas", "ganancia_bruta", "utilidad_operativa",
            "gasto_financiero", "utilidad_neta", "activo_total", "ppe_neto",
            "otros_pas_fin_corr", "otros_pas_fin_nocorr",
            "moneda_origen", "tipo_cambio", "activo_total_soles", "ingresos_soles",
            "pbi_manuf_var", "ipc",
            "gao", "gaf", "gat",
            "roa", "tangibilidad", "endeudamiento_fin", "crec_ventas", "ln_activos",
            "estado_gao", "estado_gaf"]
MONTOS = ["ingresos", "costo_ventas", "ganancia_bruta", "utilidad_operativa",
          "gasto_financiero", "utilidad_neta", "activo_total", "ppe_neto",
          "otros_pas_fin_corr", "otros_pas_fin_nocorr"]

ZONA_HORARIA = ZoneInfo("America/Lima")
MESES_ES = {"Ene": 1, "Feb": 2, "Mar": 3, "Abr": 4, "May": 5, "Jun": 6,
            "Jul": 7, "Ago": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dic": 12}
MAX_CASOS_LOG = 20       # casos que se listan por grupo en el log

# ---------------------------------------------------------------------------
# FUNCIONES · 1. LOG, ENCABEZADO Y UTILIDADES
# ---------------------------------------------------------------------------
class Detener(Exception):
    """Error que detiene el script con un mensaje claro (nunca se genera una base incompleta)."""


def ahora():
    """Fecha y hora actual de Lima, con zona horaria (para el log)."""
    return datetime.now(ZONA_HORARIA).strftime("%Y-%m-%d %H:%M:%S %z")


def registrar(mensaje):
    """Muestra el mensaje en consola y lo agrega al log_ejecucion.txt (solo se agrega, nunca se borra)."""
    linea = f"{ahora()} | 03_limpieza_datos | {mensaje}"
    print(linea)
    with open(RUTA_LOG, "a", encoding="utf-8", newline="\n") as log:
        log.write(linea + "\n")


def verificar_encabezado():
    """
    Revisa las 4 líneas obligatorias del encabezado (numeral 2.4.2). Si falta
    algo, se detiene. Un encabezado incompleto o una fecha aproximada es una
    mala práctica: la fecha debe ser exacta (AAAA-MM-DD).
    """
    lineas = Path(__file__).read_text(encoding="utf-8").splitlines()[:4]
    reglas = [r"^# Nombres y apellidos: \S.+$", r"^# Código de matrícula: \S+$",
              r"^# Tema N\.º \d+ del temario: \S.+$",
              r"^# Fecha de extracción: (\d{4}-\d{2}-\d{2})\s*$"]
    for numero, regla in enumerate(reglas, start=1):
        linea = lineas[numero - 1] if len(lineas) >= numero else ""
        if not re.match(regla, linea):
            raise Detener(f"línea {numero} del encabezado no cumple el formato obligatorio: «{linea}»")
    registrar(f"Encabezado de 4 líneas verificado (fecha de extracción {re.match(reglas[3], lineas[3]).group(1)})")


def sha256(ruta):
    """SHA-256 de un archivo."""
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def normalizar(texto):
    """Mayúsculas, sin tildes y con un solo espacio, para comparar títulos."""
    texto = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().upper()
    return re.sub(r"\s+", " ", texto).strip()


def a_numero(texto):
    """
    Texto de una celda de la SMV → número. Los negativos vienen entre
    paréntesis: «(1,051,678)» → -1051678. Se quitan las comas de miles. Una
    celda vacía (o con guion) devuelve None: es un dato faltante, no un 0.
    Un texto que no es número detiene el script.
    """
    t = (texto or "").strip()
    if t in ("", "-", "--"):
        return None
    negativo = t.startswith("(") and t.endswith(")")
    limpio = t.strip("()").replace(",", "").strip()
    try:
        valor = float(limpio)
    except ValueError as error:
        raise Detener(f"valor no numérico en un estado financiero: «{texto}»") from error
    return -valor if negativo else valor


def periodo_a_tupla(periodo):
    """«2015T4» → (2015, 4)."""
    return int(periodo[:4]), int(periodo[5])


def periodo_menos(periodo, trimestres):
    """Trimestre anterior: periodo_menos("2016T1", 4) → «2015T1» (se busca por periodo, no por fila)."""
    anio, trim = periodo_a_tupla(periodo)
    indice = anio * 4 + (trim - 1) - trimestres
    return f"{indice // 4}T{indice % 4 + 1}"


def periodos(desde, hasta):
    """Lista de trimestres de desde a hasta, ambos incluidos."""
    salida, actual = [], desde
    while periodo_a_tupla(actual) <= periodo_a_tupla(hasta):
        salida.append(actual)
        actual = periodo_menos(actual, -1)
    return salida


def lista_corta(casos):
    """Primeros casos de una lista, para el log."""
    return f"{casos[:MAX_CASOS_LOG]}{' …' if len(casos) > MAX_CASOS_LOG else ''}"


# ---------------------------------------------------------------------------
# FUNCIONES · 2. LECTURA DE LOS CRUDOS DE LA SMV
# ---------------------------------------------------------------------------
def filas_tabla(sopa, id_tabla):
    """Filas de una tabla del detalle como listas de textos (título primero); None si no existe."""
    tabla = sopa.find("table", id=re.compile(id_tabla))
    if tabla is None:
        return None
    return [[c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])] for tr in tabla.find_all("tr")]


def secciones_balance(filas):
    """Anota a cada fila del balance su sección (activo, pasivo corriente, pasivo no corriente, patrimonio)."""
    seccion, salida = "ACTIVO", []
    for fila in filas:
        titulo = normalizar(fila[0]) if fila else ""
        if not titulo.startswith("TOTAL"):
            if "PASIVOS NO CORRIENTES" in titulo:
                seccion = "PASIVO NO CORRIENTE"
            elif "PASIVOS CORRIENTES" in titulo:
                seccion = "PASIVO CORRIENTE"
            elif titulo.startswith("PATRIMONIO"):
                seccion = "PATRIMONIO"
        salida.append((seccion, fila))
    return salida


def leer_crudos_smv():
    """
    Lee los HTML de la SMV una sola vez. Comprueba que estén las 20 emisoras
    con sus 60 trimestres y que cada estado tenga sus dos tablas; si no, se
    detiene. Devuelve una lista de registros (uno por crudo).
    """
    archivos = sorted(CARPETA_SMV.glob(f"datos_crudos_{CODIGO_MATRICULA}_smv_*.html"))
    por_emisora = defaultdict(set)
    for ruta in archivos:
        partes = ruta.name.split("_")
        por_emisora[partes[4]].add(partes[5])
    esperados = set(periodos(f"{ANIO_PREVIO}T1", FECHA_CORTE))
    incompletas = {c: sorted(esperados - t) for c, t in por_emisora.items() if t != esperados}
    registrar(f"Crudos de la SMV: {len(archivos)} archivos | {len(por_emisora)} emisoras")
    if len(por_emisora) != EMISORAS_ESPERADAS or incompletas or len(archivos) != EMISORAS_ESPERADAS * TRIMESTRES_CRUDO:
        raise Detener(f"faltan crudos de la SMV o sobran archivos: emisoras {len(por_emisora)}, "
                      f"trimestres incompletos {incompletas}")

    registros = []
    for ruta in archivos:
        partes = ruta.name.split("_")
        sopa = BeautifulSoup(ruta.read_bytes(), "lxml")
        gp, bg = filas_tabla(sopa, "grdEstadoGP"), filas_tabla(sopa, "grdBalanceGeneral")
        if not gp or not bg:
            raise Detener(f"{ruta.name}: falta el estado de resultados o el balance")
        unidad = re.search(r"EN MILES DE [A-Z ]*?(SOLES|DOLARES)", normalizar(sopa.get_text(" ")))
        registros.append({"archivo": ruta.name, "codigo": partes[4], "periodo": partes[5],
                          "anio": int(partes[5][:4]),
                          "unidad": unidad.group(0) if unidad else "NO ENCONTRADA",
                          "gp": gp, "bg": secciones_balance(bg)})
    return registros


def verificar_columnas(registro):
    """
    La 3.ª columna del estado de resultados debe ser el «Específico» del año
    del reporte, y la 3.ª del balance, el saldo de ese año. Si no, se detiene:
    leer otra columna mezclaría trimestres.
    """
    enc_gp, enc_bg = registro["gp"][0], registro["bg"][0][1]
    anio = str(registro["anio"])
    if len(enc_gp) < 3 or not normalizar(enc_gp[2]).startswith("ESPECIFICO") or anio not in enc_gp[2]:
        raise Detener(f"{registro['archivo']}: la 3.ª columna del estado de resultados no es el "
                      f"«Específico» de {anio}: {enc_gp}")
    if len(enc_bg) < 3 or anio not in enc_bg[2]:
        raise Detener(f"{registro['archivo']}: la 3.ª columna del balance no es el cierre de {anio}: {enc_bg}")


def fila_partida(registro, partida):
    """
    Fila de la partida (título y, si aplica, sección). Los títulos se prueban
    en el orden de TITULOS y gana el primero que aparece: así, en 2011-2012,
    «Total de Ingresos de Actividades Ordinarias» se prefiere a la línea de
    encabezado «Ingresos de Actividades Ordinarias», que viene en 0.
    Devuelve None si la partida no existe.
    """
    tabla, seccion, titulos = TITULOS[partida]
    filas = [("RESULTADOS", f) for f in registro["gp"][1:]] if tabla == "gp" else registro["bg"][1:]
    for titulo in titulos:
        for s, fila in filas:
            if fila and normalizar(fila[0]) == titulo and (seccion is None or s == seccion):
                return fila
    return None

def valor_partida(registro, partida, columna=2):
    """
    Valor de la partida en la columna indicada (2 = trimestre del reporte).
    Devuelve (clase, número): clase es «fila no encontrada», «vacío» o «valor».
    """
    fila = fila_partida(registro, partida)
    if fila is None:
        return "fila no encontrada", None
    numero = a_numero(fila[columna] if len(fila) > columna else "")
    if numero is None:
        return "vacío", (0.0 if partida in VACIO_COMO_CERO else None)
    return "valor", numero


# ---------------------------------------------------------------------------
# FUNCIONES · 3. MONEDA (regla UNIDAD_CORREGIDA)
# ---------------------------------------------------------------------------
def monedas_por_crudo(registros):
    """
    Moneda de origen de cada crudo, leída del título del estado. Se detiene
    ante una unidad desconocida.
    UNIDAD_CORREGIDA: si el título dice dólares, pero el total de activos de
    su columna comparativa (31-dic del año anterior) es idéntico al del crudo
    del IV trimestre anterior de la misma emisora, y ese crudo está en soles,
    el rótulo es un error y las cifras están en soles (caso Alicorp 2025T4).
    Un cambio real de moneda reexpresa también el comparativo (NIC 21), así
    que en ese caso las cifras no coinciden y la moneda del título se respeta
    (caso Quimpac 2015T4).
    """
    por_clave = {(r["codigo"], r["periodo"]): r for r in registros}
    titulo = {}
    for r in registros:
        if r["unidad"] not in UNIDADES:
            raise Detener(f"{r['archivo']}: unidad desconocida en el título: «{r['unidad']}»")
        titulo[(r["codigo"], r["periodo"])] = UNIDADES[r["unidad"]]
    monedas, corregidos = dict(titulo), []
    for (codigo, periodo), moneda in titulo.items():
        anterior = por_clave.get((codigo, f"{int(periodo[:4]) - 1}T4"))
        if moneda != "USD" or anterior is None or titulo[(codigo, anterior["periodo"])] != "PEN":
            continue
        comparativo = valor_partida(por_clave[(codigo, periodo)], "activo_total", columna=3)[1]
        cierre_anterior = valor_partida(anterior, "activo_total")[1]
        if comparativo is not None and comparativo == cierre_anterior:
            monedas[(codigo, periodo)] = "PEN"
            corregidos.append(f"{codigo} {periodo} (comparativo {comparativo:,.0f} = cierre en soles de {anterior['periodo']})")
    return monedas, corregidos


# ---------------------------------------------------------------------------
# FUNCIONES · 4. SERIES DEL BCRP
# ---------------------------------------------------------------------------
def serie_trimestral(codigo):
    """
    Lee el JSON de una serie del BCRP y devuelve su promedio por trimestre.
    Se detiene si falta el archivo, si hay meses con «n.d.» o si algún
    trimestre de 2011T1-2025T4 no tiene sus 3 meses.
    """
    ruta = CARPETA_BCRP / f"datos_crudos_{CODIGO_MATRICULA}_bcrp_{codigo}.json"
    if not ruta.exists():
        raise Detener(f"falta el crudo del BCRP {ruta.name} (ejecutar el script 01)")
    datos = json.loads(ruta.read_bytes().decode("utf-8", errors="replace"))
    valores = defaultdict(list)
    for p in datos["periods"]:
        mes, anio = p["name"].split(".")
        valor = p["values"][0]
        if valor == "n.d.":
            raise Detener(f"{codigo}: el mes {p['name']} no tiene dato («n.d.»)")
        valores[f"{anio}T{(MESES_ES[mes] - 1) // 3 + 1}"].append(float(valor))
    faltan = [t for t in periodos(f"{ANIO_PREVIO}T1", FECHA_CORTE) if len(valores.get(t, [])) != 3]
    if faltan:
        raise Detener(f"{codigo}: trimestres sin sus 3 meses: {faltan}")
    registrar(f"BCRP {codigo} | «{datos['config']['series'][0]['name']}» | {len(datos['periods'])} meses | "
              f"SHA-256 {sha256(ruta)}")
    return {t: sum(v) / 3 for t, v in valores.items()}


def nombres_emisoras():
    """
    Denominación social de cada emisora incluida, tomada de las líneas
    SELECCION del log que escribió el script 02 (no se escribe a mano).
    """
    nombres = {}
    for linea in RUTA_LOG.read_text(encoding="utf-8").splitlines():
        m = re.search(r"\| SELECCION \| INCLUIDA \| (\d+) \| ([^|]+?) \|", linea)
        if m:
            nombres[m.group(1)] = m.group(2).strip()
    return nombres

# ---------------------------------------------------------------------------
# ETAPA «diagnostico»: revisa los crudos y escribe lo que encuentra en el log
# (no crea archivos). Sus resultados justifican las reglas de la limpieza.
# ---------------------------------------------------------------------------
def etapa_diagnostico(registros):
    # 1. Encabezados de las columnas de cada estado (formas distintas).
    def patron(texto):
        return re.sub(r"\d{4}", "AAAA", re.sub(r"\b\d{1,2}\b", "DD", normalizar(texto)))
    formas_gp = Counter(" ; ".join(patron(c) for c in r["gp"][0]) for r in registros)
    formas_bg = Counter(" ; ".join(patron(c) for c in r["bg"][0][1]) for r in registros)
    for forma, n in formas_gp.most_common():
        registrar(f"DIAGNOSTICO | encabezado resultados | {n} archivos | {forma}")
    for forma, n in formas_bg.most_common():
        registrar(f"DIAGNOSTICO | encabezado balance | {n} archivos | {forma}")
    for r in registros:
        verificar_columnas(r)
    registrar("DIAGNOSTICO | columnas | los 1200 estados tienen en la 3.ª columna el periodo del reporte")

    # 2. Títulos usados por cada partida, con su rango de años.
    for partida in TITULOS:
        usados = {}
        for r in registros:
            fila = fila_partida(r, partida)
            titulo = normalizar(fila[0]) if fila else "(no encontrada)"
            d = usados.setdefault(titulo, [0, 9999, 0])
            d[0], d[1], d[2] = d[0] + 1, min(d[1], r["anio"]), max(d[2], r["anio"])
        for titulo, (n, desde, hasta) in sorted(usados.items(), key=lambda x: -x[1][0]):
            registrar(f"DIAGNOSTICO | título | {partida} | {titulo} | {n} archivos | {desde}-{hasta}")

    # 3. Signos, ceros y vacíos de cada partida (trimestre del reporte).
    for partida in TITULOS:
        conteo, casos = Counter(), defaultdict(list)
        for r in registros:
            clase, numero = valor_partida(r, partida)
            if clase == "valor":
                clase = "negativo" if numero < 0 else ("cero" if numero == 0 else "positivo")
            conteo[clase] += 1
            if clase in ("cero", "vacío", "fila no encontrada") or (partida == "gasto_financiero" and clase == "positivo"):
                casos[clase].append(f"{r['codigo']} {r['periodo']}")
        registrar(f"DIAGNOSTICO | valores | {partida} | " +
                  " | ".join(f"{k}: {conteo.get(k, 0)}" for k in
                             ["negativo", "cero", "vacío", "positivo", "fila no encontrada"]))
        for clase, lista in casos.items():
            registrar(f"DIAGNOSTICO | casos | {partida} | {clase} | {len(lista)} | {lista_corta(lista)}")

    # 4. Utilidad neta: líneas presentes y operaciones discontinuadas distintas de 0.
    presencia, discontinuadas = Counter(), []
    for r in registros:
        for nombre, clave in [("continuadas", "OPERACIONES CONTINUADAS"),
                              ("discontinuadas", "OPERACIONES DISCONTINUADAS"),
                              ("del ejercicio", "NETA DEL EJERCICIO")]:
            filas = [f for f in r["gp"][1:] if f and clave in normalizar(f[0])]
            if filas:
                presencia[nombre] += 1
                valor = a_numero(filas[0][2]) if nombre == "discontinuadas" and len(filas[0]) > 2 else None
                if valor:
                    discontinuadas.append(f"{r['codigo']} {r['periodo']}")
    registrar(f"DIAGNOSTICO | utilidad neta | archivos con cada línea: {dict(presencia)} | "
              f"trimestres con operaciones discontinuadas distintas de 0: {len(discontinuadas)} {lista_corta(discontinuadas)}")

    # 5. Arrendamientos (NIIF 16): líneas propias en el balance.
    arrend = Counter()
    for r in registros:
        for seccion, fila in r["bg"][1:]:
            titulo = normalizar(fila[0]) if fila else ""
            if "ARRENDAMIENTO" in titulo or "DERECHO DE USO" in titulo or "DERECHOS DE USO" in titulo:
                arrend[(seccion, titulo)] += 1
    registrar(f"DIAGNOSTICO | arrendamientos | líneas propias en el balance: "
              f"{dict(arrend) if arrend else 'ninguna (estarían dentro de Otros Pasivos Financieros y de la PPE)'}")

    # 6. Subsidiarias: peso mediano en el activo y posición de la línea de resultados.
    for codigo in sorted({r["codigo"] for r in registros}, key=int):
        pesos, posicion = [], Counter()
        for r in (x for x in registros if x["codigo"] == codigo):
            activo = valor_partida(r, "activo_total")[1]
            inversion = next((a_numero(f[2]) for s, f in r["bg"][1:]
                              if f and len(f) > 2 and "INVERSIONES EN SUBSIDIARIAS" in normalizar(f[0])), None)
            if activo and inversion is not None:
                pesos.append(100 * inversion / activo)
            titulos = [normalizar(f[0]) for f in r["gp"][1:] if f]
            i_op = next((i for i, t in enumerate(titulos) if t in TITULOS["utilidad_operativa"][2]), None)
            i_sub = next((i for i, t in enumerate(titulos) if "SUBSIDIARIAS" in t or "ASOCIADAS" in t), None)
            posicion["sin línea" if i_sub is None else
                     ("antes de la operativa" if i_op is not None and i_sub < i_op else "después de la operativa")] += 1
        mediana = sorted(pesos)[len(pesos) // 2] if pesos else None
        registrar(f"DIAGNOSTICO | subsidiarias | {codigo} | peso mediano en el activo: "
                  f"{'-' if mediana is None else f'{mediana:.1f} %'} | línea de resultados: {dict(posicion)}")

    # 7. Cuadre: ingresos + costo de ventas = ganancia bruta (signo de la fuente).
    cuadra, no_cuadra = 0, []
    for r in registros:
        v = [valor_partida(r, p)[1] for p in ("ingresos", "costo_ventas", "ganancia_bruta")]
        if None not in v:
            if abs(v[0] + v[1] - v[2]) < 1:
                cuadra += 1
            else:
                no_cuadra.append(f"{r['codigo']} {r['periodo']} (dif. {v[0] + v[1] - v[2]:,.0f})")
    registrar(f"DIAGNOSTICO | cuadre ganancia bruta | cuadran {cuadra} | no cuadran {len(no_cuadra)} {lista_corta(no_cuadra)}")

    # 8. Moneda por emisora (título y regla UNIDAD_CORREGIDA).
    monedas, corregidos = monedas_por_crudo(registros)
    por_emisora = defaultdict(Counter)
    for (codigo, _), moneda in monedas.items():
        por_emisora[codigo][moneda] += 1
    for codigo, conteo in sorted(por_emisora.items(), key=lambda x: int(x[0])):
        if conteo.get("USD"):
            usd = sorted(p for (c, p), m in monedas.items() if c == codigo and m == "USD")
            registrar(f"DIAGNOSTICO | moneda | {codigo} | PEN {conteo.get('PEN', 0)} | USD {conteo['USD']} | {usd[0]} a {usd[-1]}")
    registrar(f"DIAGNOSTICO | moneda | emisoras solo en soles: {sum(1 for c in por_emisora.values() if not c.get('USD'))} | "
              f"UNIDAD_CORREGIDA: {corregidos or 'ninguno'}")

    # 9. Series del BCRP (detiene si falta algún trimestre).
    for codigo in (SERIE_PBI, SERIE_IPC, SERIE_TC):
        serie_trimestral(codigo)
    registrar("DIAGNOSTICO | BCRP | las tres series tienen los 60 trimestres de 2011T1-2025T4")


# ---------------------------------------------------------------------------
# ETAPA «limpieza»: construye la base procesada y deja los controles en el log
# ---------------------------------------------------------------------------
def estado_gao(gb, uo):
    """Validez del GAO: se prueban las condiciones en este orden."""
    if gb is None or uo is None:
        return "dato_faltante"
    if uo <= 0:
        return "utilidad_op_no_positiva"
    if gb <= 0:
        return "ganancia_bruta_no_positiva"
    if uo > gb:
        return "utilidad_op_supera_ganancia_bruta"
    return "valido"


def estado_gaf(uo, gasto_fuente):
    """
    Validez del GAF: se prueban las condiciones en este orden. El gasto
    financiero viene negativo en la fuente: GF = -valor de la fuente. Si lo trae
    positivo, no se corrige con el valor absoluto: se marca como inconsistente.
    """
    if uo is None or gasto_fuente is None:
        return "dato_faltante"
    if gasto_fuente > 0:
        return "gasto_fin_inconsistente"
    if uo <= 0:
        return "utilidad_op_no_positiva"
    if uo <= -gasto_fuente:
        return "utilidad_op_no_cubre_gasto_fin"
    return "valido"


def dividir(a, b):
    """a ÷ b; vacío si falta un dato o si b es 0 (la división no existe)."""
    return None if a is None or b is None or b == 0 else a / b


def etapa_limpieza(registros):
    for r in registros:
        verificar_columnas(r)
    monedas, corregidos = monedas_por_crudo(registros)
    registrar(f"LIMPIEZA | UNIDAD_CORREGIDA (rótulo en dólares con cifras en soles): {corregidos or 'ninguno'}")
    pbi, ipc, tc = (serie_trimestral(s) for s in (SERIE_PBI, SERIE_IPC, SERIE_TC))
    nombres = nombres_emisoras()

    # Montos de la SMV de cada crudo (2011T1-2025T4), con el signo y la moneda de la fuente.
    montos, clases = {}, Counter()
    for r in registros:
        fila = {}
        for partida in MONTOS:
            clase, numero = valor_partida(r, partida)
            clases[(partida, clase)] += 1
            fila[partida] = numero
        montos[(r["codigo"], r["periodo"])] = fila
    for partida in MONTOS:
        registrar(f"LIMPIEZA | lectura | {partida} | con valor {clases[(partida, 'valor')]} | "
                  f"vacío {clases[(partida, 'vacío')]} | fila no encontrada {clases[(partida, 'fila no encontrada')]}"
                  f"{' | vacío tomado como 0' if partida in VACIO_COMO_CERO else ''}")

    # Conversión a soles: solo activo total e ingresos (ver docstring, regla 4).
    def en_soles(codigo, periodo, partida):
        valor = montos[(codigo, periodo)][partida]
        if valor is None:
            return None
        return valor * tc[periodo] if monedas[(codigo, periodo)] == "USD" else valor

    # Regla 6 del docstring: emisora-trimestres sin actividad manufacturera propia (ver EXCLUSIONES).
    excluidas = sorted((c, p) for (c, p) in montos if c in EXCLUSIONES and p >= EXCLUSIONES[c])
    con_costo = [f"{c} {p}" for c, p in excluidas if montos[(c, p)]["costo_ventas"] != 0]
    if con_costo:
        raise Detener(f"EXCLUSIONES: trimestres excluidos con costo de ventas distinto de 0: {con_costo}")
    for c in EXCLUSIONES:
        registrar(f"LIMPIEZA | exclusión | {c} {nombres[c]} | "
                  f"{sum(1 for x, _ in excluidas if x == c)} trimestres desde {EXCLUSIONES[c]} | "
                  f"costo de ventas 0 en todos")

    filas = []
    panel = periodos(FECHA_INICIO, FECHA_CORTE)
    for codigo in sorted({r["codigo"] for r in registros}, key=int):
        if codigo not in nombres:
            raise Detener(f"la emisora {codigo} no tiene línea SELECCION INCLUIDA en el log del script 02")
        for periodo in panel:
            if codigo in EXCLUSIONES and periodo >= EXCLUSIONES[codigo]:
                continue
            m = montos[(codigo, periodo)]
            gb, uo, gasto = m["ganancia_bruta"], m["utilidad_operativa"], m["gasto_financiero"]
            gf = None if gasto is None else -gasto                      # gasto con signo cambiado (la fuente lo trae negativo)
            activo, activo_soles = m["activo_total"], en_soles(codigo, periodo, "activo_total")
            ventas_t = en_soles(codigo, periodo, "ingresos")
            ventas_t4 = en_soles(codigo, periodo_menos(periodo, 4), "ingresos")
            # crec_ventas real: t-4 se busca por periodo; vacía si t-4 falta o es <= 0.
            crec = None
            if ventas_t is not None and ventas_t4 is not None and ventas_t4 > 0:
                crec = ((ventas_t / ipc[periodo]) / (ventas_t4 / ipc[periodo_menos(periodo, 4)]) - 1) * 100
            gao = dividir(gb, uo)
            gaf = dividir(uo, None if uo is None or gf is None else uo - gf)
            deuda = None if m["otros_pas_fin_corr"] is None or m["otros_pas_fin_nocorr"] is None \
                else m["otros_pas_fin_corr"] + m["otros_pas_fin_nocorr"]
            pbi_t, pbi_t4 = pbi[periodo], pbi[periodo_menos(periodo, 4)]
            filas.append({
                "codigo_smv": codigo, "emisora": nombres[codigo], "periodo": periodo, **m,
                "moneda_origen": monedas[(codigo, periodo)], "tipo_cambio": tc[periodo],
                "activo_total_soles": activo_soles, "ingresos_soles": ventas_t,
                "pbi_manuf_var": (pbi_t / pbi_t4 - 1) * 100, "ipc": ipc[periodo],
                "gao": gao, "gaf": gaf, "gat": None if gao is None or gaf is None else gao * gaf,
                "roa": None if dividir(m["utilidad_neta"], activo) is None else 100 * dividir(m["utilidad_neta"], activo),
                "tangibilidad": None if dividir(m["ppe_neto"], activo) is None else 100 * dividir(m["ppe_neto"], activo),
                "endeudamiento_fin": None if dividir(deuda, activo) is None else 100 * dividir(deuda, activo),
                "crec_ventas": crec,
                "ln_activos": math.log(activo_soles / ipc[periodo]) if activo_soles and activo_soles > 0 else None,
                "estado_gao": estado_gao(gb, uo), "estado_gaf": estado_gaf(uo, gasto),
            })
    base = pd.DataFrame(filas)[COLUMNAS]

    # Controles de calidad (todos al log).
    duplicados = int(base.duplicated(["codigo_smv", "periodo"]).sum())
    if duplicados:
        raise Detener(f"hay {duplicados} filas duplicadas emisora-periodo")
    if base[["pbi_manuf_var", "ipc", "tipo_cambio"]].isna().any().any():
        raise Detener("el PBI, el IPC o el tipo de cambio quedaron vacíos en algún trimestre")
    registrar(f"LIMPIEZA | control | filas {len(base)} | {base['codigo_smv'].nunique()} emisoras | "
              f"{base['periodo'].nunique()} trimestres | panel no balanceado por las exclusiones | "
              f"duplicados emisora-periodo: 0")
    gb_ok = base.dropna(subset=["ingresos", "costo_ventas", "ganancia_bruta"])
    descuadre = (gb_ok["ingresos"] + gb_ok["costo_ventas"] - gb_ok["ganancia_bruta"]).abs() >= 1
    registrar(f"LIMPIEZA | control | ingresos + costo de ventas = ganancia bruta: cuadran "
              f"{int((~descuadre).sum())} | no cuadran {int(descuadre.sum())}")
    # Control del GAT: es una identidad algebraica (GB ÷ (UO − GF) = GAO × GAF), así
    # que solo detecta errores de programación, no errores de los datos.
    gat = base.dropna(subset=["gat"])
    directo = gat["ganancia_bruta"] / (gat["utilidad_operativa"] + gat["gasto_financiero"])
    registrar(f"LIMPIEZA | control | GAT directo frente a GAO × GAF: diferencia máxima "
              f"{float((directo - gat['gat']).abs().max()) if len(gat) else 0:.2e} (solo detecta errores de programación)")
    for col in ("estado_gao", "estado_gaf"):
        registrar(f"LIMPIEZA | control | {col}: {({k: int(v) for k, v in base[col].value_counts().items()})}")
    comun = base[(base["estado_gao"] == "valido") & (base["estado_gaf"] == "valido")]
    completas = base.dropna(subset=["roa", "tangibilidad", "endeudamiento_fin", "crec_ventas", "ln_activos"])
    registrar(f"LIMPIEZA | control | filas de la base: {len(base)} | con GAO y GAF válidos (muestra común): "
              f"{len(comun)} | con las variables del modelo completas en t: {len(completas)}")
    for col in COLUMNAS:
        vacios = int(base[col].isna().sum())
        registrar(f"LIMPIEZA | vacíos | {col} | {vacios} | {100 * vacios / len(base):.1f} %")
    monedas_base = base.groupby("codigo_smv")["moneda_origen"].agg(lambda s: dict(Counter(s)))
    registrar(f"LIMPIEZA | moneda | emisoras con filas en dólares (2012T1-2025T4): "
              f"{ {c: v for c, v in monedas_base.items() if 'USD' in v} }")

    # Escritura: UTF-8, saltos de línea \n, sin índice; montos enteros y
    # cocientes con 6 decimales. Nunca abrir y guardar la base en Excel.
    for col in MONTOS:
        base[col] = base[col].round(0).astype("Int64")
    for col in ["tipo_cambio", "activo_total_soles", "ingresos_soles", "pbi_manuf_var", "ipc",
                "gao", "gaf", "gat", "roa", "tangibilidad", "endeudamiento_fin", "crec_ventas", "ln_activos"]:
        base[col] = base[col].astype(float).round(6)
    RUTA_BASE.parent.mkdir(parents=True, exist_ok=True)
    base.to_csv(RUTA_BASE, index=False, encoding="utf-8", lineterminator="\n")
    registrar(f"LIMPIEZA | base procesada | {RUTA_BASE.relative_to(RAIZ).as_posix()} | {len(base)} filas × "
              f"{len(base.columns)} columnas | SHA-256 {sha256(RUTA_BASE)}")


# ---------------------------------------------------------------------------
# EJECUCIÓN PRINCIPAL
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Script 03: limpieza y construcción de la base")
    parser.add_argument("--etapa", choices=["diagnostico", "limpieza"], required=True)
    etapa = parser.parse_args().etapa

    registrar("=" * 70)
    registrar(f"INICIO script 03 — limpieza de datos | etapa {etapa}")
    registrar(f"Python {platform.python_version()} | pandas {pd.__version__} | "
              f"beautifulsoup4 {bs4.__version__}")
    try:
        verificar_encabezado()
        registros = leer_crudos_smv()
        if etapa == "diagnostico":
            etapa_diagnostico(registros)
        else:
            etapa_limpieza(registros)
    except Detener as error:
        registrar(f"DETENIDO: {error}")
        registrar("=" * 70)
        sys.exit(1)
    registrar(f"FIN correcto | etapa {etapa}")
    registrar("=" * 70)


if __name__ == "__main__":
    main()
