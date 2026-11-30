# Nombres y apellidos: Vania Adriana Egas Araujo
# Código de matrícula: 2024200498D
# Tema N.º 82 del temario: Apalancamiento operativo y financiero en la industria manufacturera peruana
# Fecha de extracción: 2026-11-28
"""
Script 04 — Análisis: grados de apalancamiento y regresión del ROA.

Qué hace:
  Lee la base procesada (datos_procesados/datos_procesados_2024200498D.csv,
  generada por el script 03) y produce en salidas/ todas las tablas y
  figuras del artículo. No consulta ninguna fuente ni modifica la base.
    - Objetivo general (descriptivo): nivel y evolución del GAO, el GAF y
      el GAT, rentabilidad por año, validez de los grados y costos fijos.
    - Objetivo específico (regresión): relación de la tangibilidad (proxy
      del apalancamiento operativo) y del endeudamiento financiero (proxy
      del apalancamiento financiero) con el ROA, con efecto fijo de emisora.

Ejecución (desde la raíz del proyecto):
    python codigo/04_analisis.py

Salidas (todas figuran en el artículo, en el cuerpo o en el anexo), en el
orden del artículo:
  Parte descriptiva
    Tabla 1   Estadísticos del GAO, el GAF y el GAT y parte operativa del GAT
    Tabla 2   Causas de los trimestres no válidos (estado_gao y estado_gaf)
    Figura 1  Mediana del GAO, el GAF y el GAT por año, con la pandemia
    Figura 2  Trimestres por causa de validez, por año
    Figura 3  Mediana del GAO y variación del PBI manufacturero, por año
  Parte de regresión
    Tabla 3   Estadísticos de las variables del modelo
    Tabla 4   Pruebas de especificación del panel
    Tabla 5   Regresión del ROA trimestral (principal y robustez)
    Figura 4  Histograma del ROA trimestral
    Figura 5  ROA anual, tangibilidad, endeudamiento y PBI por año
    Figura 6  Crecimiento real de las ventas y PBI manufacturero por año
    Figura 7  Regresión parcial de cada variable del modelo principal
  Anexo
    Tabla A1  Raíz unitaria
    Tabla A2  Factor de inflación de la varianza (VIF)
  Las cifras que van en las notas o en el texto (Spearman, valores por año
  de las figuras, NIIF 16, robustez de cada coeficiente) se escriben en
  log_ejecucion.txt.

Reglas fijadas antes de estimar:
  1. Cada grado se describe con sus trimestres válidos (estado = «valido»);
     el GAT y la parte operativa, con los trimestres en que el GAO y el GAF
     son válidos. La fórmula de punto pierde sentido con pérdidas o cerca
     del punto de equilibrio (Dudycz, 2024).
  2. Modelo principal: ROA(t) en función de tangibilidad(t-1),
     endeudamiento financiero(t-1), crecimiento real de las ventas(t),
     ln del activo real(t-1), variación del PBI manufacturero(t) y variables
     de trimestre (T2, T3 y T4), con efecto fijo de emisora y errores
     agrupados por emisora. Los rezagos se toman del trimestre anterior de
     la misma emisora; el primer trimestre de cada emisora queda fuera de la
     regresión.
  3. Robustez: (2) efectos fijos de emisora y de periodo; (3) sin las
     emisoras cuyas inversiones en subsidiarias pesan al menos 20 % del
     activo. Un coeficiente es robusto si conserva su signo y cae dentro del
     intervalo de confianza del 95 % del modelo principal; si no, se reporta
     y se discute. El modelo principal no cambia.
  4. Una variable explicativa con raíz unitaria (prueba de Fisher-ADF, o
     ADF para el PBI, p ≥ 0,05) entra en primeras diferencias.
  5. Si una variable explicativa tiene un VIF mayor que 10, la Tabla 5
     agrega una columna sin esa variable.

Referencias de las pruebas: Dickey y Fuller (1979); Maddala y Wu (1999);
Hausman (1978); Mundlak (1978); Wooldridge (2010), para la prueba de
autocorrelación en paneles; Greene (2018), para la prueba de Wald
modificada de heterocedasticidad entre grupos. Referencias completas en el
README y en el artículo.

Fecha de extracción (línea 4): la de la última descarga de los datos que
analiza este script (tipo de cambio, 2026-11-28), igual que en el script 03.

Uso de inteligencia artificial:
  Este script se escribió con apoyo de un asistente de IA (Claude, de
  Anthropic) para redactar y revisar el código. La estudiante decidió las
  pruebas, las tablas, las figuras y las reglas, ejecutó el script y revisó
  sus resultados.
"""

import hashlib
import platform
import re
import warnings
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib
matplotlib.use("Agg")                     # sin pantalla: solo guarda archivos
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from linearmodels.panel import PanelOLS, PooledOLS, RandomEffects
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.tsa.stattools import adfuller

# ---------------------------------------------------------------------------
# RUTAS (relativas a la raíz del proyecto)
# ---------------------------------------------------------------------------
CODIGO_MATRICULA = "2024200498D"
RAIZ = Path(__file__).resolve().parent.parent
RUTA_BASE = RAIZ / "datos_procesados" / f"datos_procesados_{CODIGO_MATRICULA}.csv"
CARPETA_SALIDAS = RAIZ / "salidas"
RUTA_LOG = RAIZ / "log_ejecucion.txt"

# ---------------------------------------------------------------------------
# PARÁMETROS
# ---------------------------------------------------------------------------
# SHA-256 de la base que generó el script 03 (commit en GitHub). Si la base
# cambia, el script se detiene: el análisis debe corresponder a esa base.
SHA_BASE = "b760bcf8bd4f2d79bbb26528fb01ff23470dad7e40b3ae3a995661b1a344ec65"
FILAS_BASE, COLUMNAS_BASE = 1088, 29

ALFA = 0.05                 # nivel de significancia de todas las pruebas
UMBRAL_VIF = 10             # regla 5 del docstring
ANIO_NIIF16 = 2019          # entrada en vigencia de la NIIF 16 (arrendamientos)

# Emisoras cuyas inversiones en subsidiarias pesan al menos 20 % del activo
# (mediana de sus trimestres), según las líneas «DIAGNOSTICO | subsidiarias»
# que el script 03 escribió en el log: Alicorp 51,2 %, Yura 44,9 %,
# UNACEM 40,2 %, Backus 22,5 %, Filamentos Industriales 21,5 % y Cervecería
# San Juan 20,1 %. Se excluyen en la columna 3 de la Tabla 5.
SUBSIDIARIAS = {"73": "Alicorp", "33862": "Yura", "45": "UNACEM",
                "47": "Backus", "108": "Filamentos Industriales",
                "49": "Cervecería San Juan"}

# Variables del modelo: nombre de la columna en la regresión → etiqueta en las tablas.
VARIABLES = {"tangibilidad_l1": "Tangibilidad (t-1)",
             "endeudamiento_fin_l1": "Endeudamiento financiero (t-1)",
             "crec_ventas": "Crecimiento real de las ventas",
             "ln_activos_l1": "ln(activo real) (t-1)",
             "pbi_manuf_var": "Variación del PBI manufacturero"}
TRIMESTRES = ["T2", "T3", "T4"]          # T1 es la referencia
INTERES = ["tangibilidad_l1", "endeudamiento_fin_l1"]   # coeficientes de interés

ZONA_HORARIA = ZoneInfo("America/Lima")
FUENTE_FIGURAS = "Fuente: elaboración propia con datos de la SMV y del BCRP."

# ---------------------------------------------------------------------------
# FUNCIONES · 1. LOG, ENCABEZADO Y ARCHIVOS DE SALIDA
# ---------------------------------------------------------------------------
class Detener(Exception):
    """Error que detiene el script con un mensaje claro."""


def ahora():
    """Fecha y hora actual de Lima, con zona horaria (para el log)."""
    return datetime.now(ZONA_HORARIA).strftime("%Y-%m-%d %H:%M:%S %z")


def registrar(mensaje):
    """Muestra el mensaje en consola y lo agrega al log_ejecucion.txt (solo se agrega, nunca se borra)."""
    linea = f"{ahora()} | 04_analisis | {mensaje}"
    print(linea)
    with open(RUTA_LOG, "a", encoding="utf-8", newline="\n") as log:
        log.write(linea + "\n")


def verificar_encabezado():
    """Revisa las 4 líneas obligatorias del encabezado (numeral 2.4.2); se detiene si falta algo."""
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
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def guardar_tabla(tabla, nombre):
    """Guarda una tabla en salidas/ como CSV (UTF-8, saltos LF) y registra su SHA-256."""
    ruta = CARPETA_SALIDAS / f"{nombre}.csv"
    tabla.to_csv(ruta, index=False, encoding="utf-8", lineterminator="\n", float_format="%.4f")
    registrar(f"SALIDA | {ruta.relative_to(RAIZ).as_posix()} | {len(tabla)} filas | SHA-256 {sha256(ruta)}")


def guardar_figura(figura, nombre):
    """Guarda una figura en salidas/ como PNG (300 ppp, sin metadatos variables) y registra su SHA-256."""
    ruta = CARPETA_SALIDAS / f"{nombre}.png"
    figura.tight_layout()
    figura.savefig(ruta, dpi=300, metadata={"Software": None})
    plt.close(figura)
    registrar(f"SALIDA | {ruta.relative_to(RAIZ).as_posix()} | SHA-256 {sha256(ruta)}")


def estilo_figuras():
    """Estilo simple y uniforme: escala de grises, sin bordes superior ni derecho."""
    plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False})


def ejes_anio(ax, anios):
    """Eje horizontal con todos los años, girados para que se lean."""
    ax.set_xticks(anios)
    ax.tick_params(axis="x", labelrotation=45)
    ax.set_xlabel("Año")


# ---------------------------------------------------------------------------
# FUNCIONES · 2. BASE Y PANEL
# ---------------------------------------------------------------------------
def cargar_base():
    """
    Lee la base procesada y comprueba que sea la que generó el script 03
    (mismo SHA-256 y mismo tamaño). Si no lo es, se detiene: analizar otra
    base sería una mala práctica, porque las salidas no coincidirían con
    los datos entregados.
    """
    if not RUTA_BASE.exists():
        raise Detener(f"falta la base procesada {RUTA_BASE.relative_to(RAIZ).as_posix()} (ejecutar el script 03)")
    huella = sha256(RUTA_BASE)
    if huella != SHA_BASE:
        raise Detener(f"el SHA-256 de la base ({huella}) no coincide con el de la base del script 03 ({SHA_BASE})")
    base = pd.read_csv(RUTA_BASE, dtype={"codigo_smv": str})
    if base.shape != (FILAS_BASE, COLUMNAS_BASE):
        raise Detener(f"la base tiene {base.shape[0]} filas × {base.shape[1]} columnas; se esperaban "
                      f"{FILAS_BASE} × {COLUMNAS_BASE}")
    registrar(f"Base procesada leída | {RUTA_BASE.relative_to(RAIZ).as_posix()} | {base.shape[0]} filas × "
              f"{base.shape[1]} columnas | {base['codigo_smv'].nunique()} emisoras | SHA-256 {huella}")
    return base


def preparar_panel(base):
    """
    Agrega a la base, solo en memoria, lo que necesita el análisis:
      - año, trimestre del año y un índice de tiempo consecutivo;
      - variables de trimestre T2, T3 y T4 (T1 es la referencia);
      - rezagos t-1 de la tangibilidad, el endeudamiento y ln_activos, tomados
        del trimestre anterior de la misma emisora (si ese trimestre no está
        en la base, el rezago queda vacío y la fila sale de la regresión);
      - la marca de la muestra común (GAO y GAF válidos).
    """
    panel = base.copy()
    panel["anio"] = panel["periodo"].str[:4].astype(int)
    panel["trimestre"] = panel["periodo"].str[5].astype(int)
    panel["tiempo"] = panel["anio"] * 4 + panel["trimestre"] - 1
    panel = panel.sort_values(["codigo_smv", "tiempo"]).reset_index(drop=True)
    for q in (2, 3, 4):
        panel[f"T{q}"] = (panel["trimestre"] == q).astype(float)
    anterior = panel.groupby("codigo_smv")["tiempo"].shift(1)
    consecutivo = (panel["tiempo"] - anterior) == 1
    for columna in ("tangibilidad", "endeudamiento_fin", "ln_activos"):
        panel[f"{columna}_l1"] = panel.groupby("codigo_smv")[columna].shift(1).where(consecutivo)
    panel["valido_comun"] = (panel["estado_gao"] == "valido") & (panel["estado_gaf"] == "valido")
    registrar(f"Panel preparado | muestra común (GAO y GAF válidos): {int(panel['valido_comun'].sum())} filas | "
              f"filas con los rezagos completos: {int(panel[[c + '_l1' for c in ('tangibilidad', 'endeudamiento_fin', 'ln_activos')]].notna().all(axis=1).sum())}")
    return panel


def causa_no_valido(fila):
    """Causa por la que un trimestre no entra en la muestra común (primera que cumple, en este orden)."""
    if fila["valido_comun"]:
        return "Válido"
    if fila["utilidad_operativa"] <= 0:
        return "Pérdida operativa"
    if fila["estado_gaf"] == "gasto_fin_inconsistente":
        return "Gasto financiero positivo"
    if fila["estado_gaf"] == "utilidad_op_no_cubre_gasto_fin":
        return "UO no cubre el gasto financiero"
    return "GAO menor que 1"


# ---------------------------------------------------------------------------
# FUNCIONES · 3. PARTE DESCRIPTIVA (objetivo general): TABLAS 1 Y 2, FIGURAS 1 A 3
# ---------------------------------------------------------------------------
# Cada grado se describe con sus propios trimestres válidos: el GAO con
# estado_gao = «valido», el GAF con estado_gaf = «valido» y el GAT (y la parte
# operativa) con los dos a la vez (muestra común). La fórmula de punto pierde
# sentido con pérdidas o cerca del punto de equilibrio (Dudycz, 2024).
GRADOS = {"gao": ("GAO", "estado_gao"), "gaf": ("GAF", "estado_gaf"), "gat": ("GAT", None)}
PANDEMIA = (2020, 2021)


def validas(panel, grado):
    """Filas válidas para un grado: su estado = «valido» (el GAT, en la muestra común)."""
    estado = GRADOS[grado][1]
    return panel[panel["valido_comun"]] if estado is None else panel[panel[estado] == "valido"]


def franja_pandemia(ax):
    """Sombrea los años de la pandemia (2020-2021) en un eje de años."""
    ax.axvspan(PANDEMIA[0] - 0.5, PANDEMIA[1] + 0.5, color="0.9", zorder=0, label="Pandemia (2020-2021)")


def tabla_1_estadisticos_grados(panel):
    """
    Tabla 1: N, media, desviación estándar, mínimo, p25, mediana, p75 y máximo
    del GAO, el GAF y el GAT, cada uno con sus trimestres válidos, y la parte
    operativa del GAT = Σ ln(GAO) ÷ Σ ln(GAT) × 100 en la muestra común. Como
    ln(GAT) = ln(GAO) + ln(GAF), es la parte del apalancamiento total que
    viene de la operación (límite inferior, porque el costo de ventas incluye
    costos fijos de producción). Una media mucho mayor que la mediana indica
    trimestres con grados muy altos: por eso las figuras usan la mediana.
    """
    filas = []
    for grado, (etiqueta, _) in GRADOS.items():
        x = validas(panel, grado)[grado]
        filas.append({"Grado": f"{etiqueta} (veces)", "N": len(x), "Media": f"{x.mean():.2f}",
                      "Desv. est.": f"{x.std():.2f}", "Mín.": f"{x.min():.2f}", "P25": f"{x.quantile(0.25):.2f}",
                      "Mediana": f"{x.median():.2f}", "P75": f"{x.quantile(0.75):.2f}", "Máx.": f"{x.max():.2f}"})
    comun = validas(panel, "gat")
    parte = 100 * np.log(comun["gao"]).sum() / np.log(comun["gat"]).sum()
    filas.append({"Grado": "Parte operativa del GAT (%)", "N": len(comun), "Media": "—", "Desv. est.": "—",
                  "Mín.": "—", "P25": "—", "Mediana": f"{parte:.1f}", "P75": "—", "Máx.": "—"})
    guardar_tabla(pd.DataFrame(filas), "tabla_1_estadisticos_grados")
    registrar("TABLA 1 | " + " | ".join(f"{f['Grado']}: N {f['N']}, mediana {f['Mediana']}, media {f['Media']}"
                                        for f in filas))


# Estados de validez en el orden en que se prueban, con su condición
# (las mismas del diccionario de variables).
ESTADOS = {
    "estado_gao": [("valido", "Ganancia bruta ≥ utilidad operativa > 0 (GAO ≥ 1)"),
                   ("dato_faltante", "Falta la ganancia bruta o la utilidad operativa"),
                   ("utilidad_op_no_positiva", "Utilidad operativa ≤ 0"),
                   ("ganancia_bruta_no_positiva", "Utilidad operativa > 0 y ganancia bruta ≤ 0"),
                   ("utilidad_op_supera_ganancia_bruta", "Utilidad operativa > ganancia bruta > 0 (GAO entre 0 y 1)")],
    "estado_gaf": [("valido", "Utilidad operativa > gasto financiero ≥ 0"),
                   ("dato_faltante", "Falta la utilidad operativa o el gasto financiero"),
                   ("gasto_fin_inconsistente", "El gasto financiero viene positivo en la fuente"),
                   ("utilidad_op_no_positiva", "Utilidad operativa ≤ 0"),
                   ("utilidad_op_no_cubre_gasto_fin", "0 < utilidad operativa ≤ gasto financiero")],
}


def tabla_2_causas(panel):
    """
    Tabla 2: N y % de cada estado de validez, en un bloque para el GAO y otro
    para el GAF, con todas las filas de la base (cada bloque suma 1 088).
    Muestra en cuántos trimestres cada grado tiene sentido y por qué se
    excluyen los demás.
    """
    filas = []
    for columna, estados in ESTADOS.items():
        conteo = panel[columna].value_counts()
        for estado, condicion in estados:
            n = int(conteo.get(estado, 0))
            filas.append({"Grado": "GAO" if columna == "estado_gao" else "GAF", "Estado": estado,
                          "Condición": condicion, "N": n, "%": f"{100 * n / len(panel):.1f}"})
    guardar_tabla(pd.DataFrame(filas), "tabla_2_causas_no_validos")


def figura_1_grados(panel):
    """Figura 1: mediana anual del GAO, el GAF y el GAT (cada uno con sus trimestres válidos) y franja de la pandemia."""
    figura, ax = plt.subplots(figsize=(6.3, 3.4))
    franja_pandemia(ax)
    for (grado, (etiqueta, _)), linea in zip(GRADOS.items(), ("-", "--", ":")):
        mediana = validas(panel, grado).groupby("anio")[grado].median()
        ax.plot(mediana.index, mediana.values, linea, color="black", marker="o", ms=3, label=etiqueta)
        registrar(f"FIGURA 1 | mediana del {etiqueta} por año | " +
                  " | ".join(f"{a} {v:.2f}" for a, v in mediana.items()))
    ax.set_ylabel("Mediana (veces)")
    ejes_anio(ax, sorted(panel["anio"].unique()))
    ax.legend(frameon=False, ncol=4, fontsize=8)
    guardar_figura(figura, "figura_1_grados_por_anio")


def figura_2_validez(panel):
    """
    Figura 2: trimestres por año según la validez de los grados (barras
    apiladas). Cada trimestre se cuenta una sola vez, con la primera causa que
    cumple (causa_no_valido).
    """
    orden = ["Válido", "Pérdida operativa", "UO no cubre el gasto financiero", "GAO menor que 1",
             "Gasto financiero positivo"]
    grises = ["0.25", "0.55", "0.72", "0.86", "white"]
    causas = pd.crosstab(panel["anio"], panel.apply(causa_no_valido, axis=1)).reindex(columns=orden, fill_value=0)
    figura, ax = plt.subplots(figsize=(6.3, 3.8))
    acumulado = np.zeros(len(causas))
    for causa, gris in zip(orden, grises):
        ax.bar(causas.index, causas[causa], bottom=acumulado, color=gris, edgecolor="black", lw=0.4, label=causa)
        acumulado += causas[causa].values
    ax.set_ylabel("Trimestres emisora")
    ejes_anio(ax, causas.index)
    ax.legend(frameon=False, ncol=2, fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    guardar_figura(figura, "figura_2_validez_por_causa")
    for causa in orden:
        registrar(f"FIGURA 2 | {causa} por año | " + " | ".join(f"{a} {int(v)}" for a, v in causas[causa].items()))
    # Emisoras distintas con al menos un trimestre de pérdida operativa (utilidad operativa ≤ 0) en
    # cada año, sobre las emisoras presentes ese año (20 hasta 2021; 18 desde 2022). Distingue un
    # choque extendido entre empresas de uno concentrado en pocas (para la discusión del artículo).
    con_perdida = panel[panel["utilidad_operativa"] <= 0].groupby("anio")["codigo_smv"].nunique()
    presentes = panel.groupby("anio")["codigo_smv"].nunique()
    con_perdida = con_perdida.reindex(presentes.index, fill_value=0)
    registrar("FIGURA 2 | emisoras con al menos un trimestre de pérdida operativa por año | " +
              " | ".join(f"{a} {int(con_perdida[a])} de {int(presentes[a])}" for a in presentes.index))
    

def pbi_anual(panel):
    """Promedio anual de las 4 variaciones interanuales trimestrales del PBI manufacturero no primario."""
    return panel.drop_duplicates("periodo").groupby("anio")["pbi_manuf_var"].mean()


def figura_3_gao_pbi(panel):
    """Figura 3: mediana anual del GAO (trimestres válidos) y promedio anual de la variación del PBI manufacturero."""
    gao = validas(panel, "gao").groupby("anio")["gao"].median()
    pbi = pbi_anual(panel)
    figura, (ax1, ax2) = plt.subplots(2, 1, figsize=(6.3, 3.8), sharex=True)
    ax1.plot(gao.index, gao.values, "-o", color="black", ms=3)
    ax1.set_ylabel("GAO mediano\n(veces)", fontsize=9)
    ax2.plot(pbi.index, pbi.values, "-o", color="black", ms=3)
    ax2.axhline(0, color="0.5", lw=0.8)
    ax2.set_ylabel("PBI manuf. no\nprimario (var. %)", fontsize=9)
    ejes_anio(ax2, pbi.index)
    guardar_figura(figura, "figura_3_gao_pbi")
    registrar("FIGURA 3 | variación promedio del PBI manufacturero por año (%) | " +
              " | ".join(f"{a} {v:.2f}" for a, v in pbi.items()))


# ---------------------------------------------------------------------------
# FUNCIONES · 4. PRUEBAS PREVIAS A LA REGRESIÓN
# ---------------------------------------------------------------------------
def correlacion_spearman(panel):
    """Spearman entre cada proxy y su grado, con los trimestres válidos de ese grado (va en la nota de la Tabla 3)."""
    for proxy, grado in (("tangibilidad", "gao"), ("endeudamiento_fin", "gaf")):
        filas = validas(panel, grado)
        rho, p = stats.spearmanr(filas[proxy], filas[grado])
        registrar(f"SPEARMAN | {proxy} y {grado} | rho = {rho:.3f} | p-valor = {p:.4f} | N = {len(filas)}")


def niif16(panel):
    """Mediana del endeudamiento financiero antes y desde 2019 (frase de las limitaciones; NIIF 16)."""
    antes = panel.loc[panel["anio"] < ANIO_NIIF16, "endeudamiento_fin"].median()
    desde = panel.loc[panel["anio"] >= ANIO_NIIF16, "endeudamiento_fin"].median()
    registrar(f"NIIF 16 | mediana del endeudamiento financiero (%) | 2012-{ANIO_NIIF16 - 1}: {antes:.2f} | "
              f"{ANIO_NIIF16}-2025: {desde:.2f}")


def fisher_adf(panel, columna):
    """
    Prueba de raíz unitaria de Fisher (Maddala y Wu, 1999): aplica la prueba
    ADF (con constante y rezagos elegidos por el criterio de Akaike) a la
    serie de cada emisora y combina sus p-valores: P = −2 Σ ln(p), que sigue
    una χ² con 2 × (número de emisoras) grados de libertad. Hipótesis nula:
    todas las series tienen raíz unitaria. Las series constantes no admiten
    la prueba y se omiten (el log las cuenta).
    """
    p_valores, omitidas = [], 0
    for _, grupo in panel.sort_values("tiempo").groupby("codigo_smv"):
        serie = grupo[columna].dropna()
        if serie.nunique() < 3:
            omitidas += 1
            continue
        p_valores.append(max(adfuller(serie.values, regression="c", autolag="AIC")[1], 1e-12))
    estadistico = -2 * np.sum(np.log(p_valores))
    gl = 2 * len(p_valores)
    return estadistico, gl, stats.chi2.sf(estadistico, gl), omitidas


def tabla_a1_raiz_unitaria(panel, guardar=True):
    """
    Tabla A1: Fisher-ADF para las variables de cada emisora y ADF para el PBI
    (una sola serie trimestral). Hipótesis nula: raíz unitaria (tendencia
    que puede producir una regresión espuria). Las variables explicativas con
    raíz unitaria entran en primeras diferencias (regla 4 del docstring), y
    la tabla agrega la misma prueba sobre esa primera diferencia para mostrar
    que ya es estacionaria. La prueba se corre siempre antes de cualquier
    salida de la regresión y sus resultados van siempre al log; con
    guardar=False solo no se guarda el archivo de la Tabla A1.
    """
    def fila(etiqueta, prueba, estadistico, gl, p):
        return {"variable": etiqueta, "prueba": prueba, "estadistico": f"{estadistico:.3f}",
                "gl": "—" if pd.isna(gl) else str(int(gl)), "p_valor": f"{p:.4f}",
                "conclusion": "estacionaria" if p < ALFA else "con raíz unitaria"}

    filas, con_raiz = [], []
    variables = (("roa", "ROA"), ("tangibilidad", "Tangibilidad"), ("endeudamiento_fin", "Endeudamiento financiero"),
                 ("crec_ventas", "Crecimiento real de las ventas"), ("ln_activos", "ln(activo real)"))
    for columna, etiqueta in variables:
        estadistico, gl, p, omitidas = fisher_adf(panel, columna)
        filas.append(fila(etiqueta, "Fisher-ADF (panel)", estadistico, gl, p))
        registrar(f"RAIZ UNITARIA | {columna} | Fisher-ADF χ²({gl}) = {estadistico:.2f} | p-valor = {p:.4f} | "
                  f"series omitidas por ser constantes: {omitidas}")
        if p >= ALFA:
            con_raiz.append(columna)
    pbi = panel.drop_duplicates("periodo").sort_values("tiempo")["pbi_manuf_var"]
    adf = adfuller(pbi.values, regression="c", autolag="AIC")
    filas.append(fila("Variación del PBI manufacturero", "ADF (serie)", adf[0], np.nan, adf[1]))
    registrar(f"RAIZ UNITARIA | pbi_manuf_var | ADF τ = {adf[0]:.3f} | p-valor = {adf[1]:.4f} | {len(pbi)} trimestres")
    if adf[1] >= ALFA:
        con_raiz.append("pbi_manuf_var")
    if "roa" in con_raiz:
        registrar("AVISO | el ROA tiene raíz unitaria: se mantiene en niveles y se declara como limitación")
        con_raiz.remove("roa")

    # Comprobación: la primera diferencia de cada variable con raíz unitaria debe ser estacionaria.
    etiquetas = dict(variables) | {"pbi_manuf_var": "Variación del PBI manufacturero"}
    for columna in con_raiz:
        if columna == "pbi_manuf_var":
            adf_d = adfuller(np.diff(pbi.values), regression="c", autolag="AIC")
            estadistico, gl, p = adf_d[0], np.nan, adf_d[1]
            prueba = "ADF (serie)"
        else:
            diferencia = panel.sort_values("tiempo").assign(
                d=lambda t: t.groupby("codigo_smv")[columna].diff())
            estadistico, gl, p, _ = fisher_adf(diferencia, "d")
            prueba = "Fisher-ADF (panel)"
        filas.append(fila(f"Δ {etiquetas[columna]} (primera diferencia)", prueba, estadistico, gl, p))
        registrar(f"RAIZ UNITARIA | primera diferencia de {columna} | estadístico = {estadistico:.2f} | "
                  f"p-valor = {p:.4f} | {'estacionaria' if p < ALFA else 'sigue con raíz unitaria'}")
        if p >= ALFA:
            registrar(f"AVISO | la primera diferencia de {columna} sigue con raíz unitaria: se declara como limitación")
    if guardar:
        guardar_tabla(pd.DataFrame(filas), "tabla_A1_raiz_unitaria")
    registrar(f"RAIZ UNITARIA | variables explicativas que entran en primeras diferencias: {con_raiz or 'ninguna'}")
    return con_raiz


def muestra_regresion(panel, en_diferencias):
    """
    Muestra de la regresión: filas con todas las variables del modelo. Las
    variables con raíz unitaria se reemplazan por su primera diferencia
    dentro de la misma emisora (regla 4). Devuelve la muestra con índice
    (emisora, tiempo), como lo pide linearmodels, y las columnas usadas.
    """
    datos = panel.copy()
    columnas = list(VARIABLES)
    for base_columna in en_diferencias:
        for columna in [c for c in columnas if c == base_columna or c == f"{base_columna}_l1"]:
            datos[columna] = datos.groupby("codigo_smv")[columna].diff()
            if not VARIABLES[columna].startswith("Δ "):        # la etiqueta de las tablas lo indica, una sola vez
                VARIABLES[columna] = "Δ " + VARIABLES[columna]
            registrar(f"Primera diferencia aplicada a {columna}")
    datos = datos.dropna(subset=["roa"] + columnas)
    datos = datos.set_index(["codigo_smv", "tiempo"])
    return datos, columnas


def tabla_a2_vif(datos, columnas, guardar=True):
    """
    Tabla A2: VIF de cada variable explicativa, con constante y variables de
    trimestre en el cálculo. Devuelve las variables con VIF mayor que el
    umbral (regla 5 del docstring).
    """
    matriz = datos[columnas + TRIMESTRES].assign(const=1.0)[["const"] + columnas + TRIMESTRES].to_numpy(float)
    filas = [{"variable": VARIABLES[c], "vif": variance_inflation_factor(matriz, i + 1)}
             for i, c in enumerate(columnas)]
    tabla = pd.DataFrame(filas)
    altos = [columnas[i] for i, v in enumerate(tabla["vif"]) if v > UMBRAL_VIF]
    if not guardar:                      # solo se necesita saber si algún VIF supera el umbral
        return altos
    guardar_tabla(tabla, "tabla_A2_vif")
    registrar("VIF | " + " | ".join(f"{c} {v:.2f}" for c, v in zip(columnas, tabla["vif"])) +
              f" | mayores que {UMBRAL_VIF}: {altos or 'ninguno'}")
    return altos


def preparar_regresion(panel, guardar_a1=False, guardar_a2=False):
    """
    Pasos previos que necesita toda salida de la regresión: raíz unitaria
    (decide si alguna variable entra en diferencias), muestra de la
    regresión y VIF (decide si se agrega una columna). Las Tablas A1 y A2
    solo se guardan cuando se piden.
    """
    en_diferencias = tabla_a1_raiz_unitaria(panel, guardar=guardar_a1)
    datos, columnas = muestra_regresion(panel, en_diferencias)
    vif_altos = tabla_a2_vif(datos, columnas, guardar=guardar_a2)
    registrar(f"Muestra de la regresión | {len(datos)} filas | {datos.index.get_level_values(0).nunique()} emisoras")
    return datos, columnas, vif_altos


def tabla_3_estadisticos(datos, columnas):
    """
    Tabla 3: N, media, desviación estándar, mínimo, mediana y máximo de las
    variables del modelo (muestra de la regresión). Con 2 decimales; con 3
    las variables de valores pequeños (todas sus cifras menores que 1 en
    valor absoluto, como una primera diferencia de logaritmos), que con 2
    decimales saldrían en 0,00. Un −0 por redondeo se escribe 0.
    """
    etiquetas = {"roa": "ROA trimestral (%)", **VARIABLES}
    filas = []
    for c in ["roa"] + columnas:
        x = datos[c]
        decimales = 3 if x.abs().max() < 1 else 2
        cifra = lambda v: f"{round(v, decimales) + 0.0:.{decimales}f}"
        filas.append({"Variable": etiquetas[c], "N": int(x.count()), "Media": cifra(x.mean()),
                      "Desv. est.": cifra(x.std()), "Mín.": cifra(x.min()), "Mediana": cifra(x.median()),
                      "Máx.": cifra(x.max())})
    guardar_tabla(pd.DataFrame(filas), "tabla_3_estadisticos_modelo")


# ---------------------------------------------------------------------------
# FUNCIONES · 5. REGRESIÓN Y PRUEBAS DE ESPECIFICACIÓN
# ---------------------------------------------------------------------------
def estimar(datos, columnas, efectos_periodo=False, errores="clustered"):
    """
    Efecto fijo de emisora (y de periodo, si se pide) con linearmodels. Con
    efectos de periodo se quitan el PBI y las variables de trimestre, que
    son iguales para todas las emisoras en un trimestre y quedarían
    absorbidas. Errores agrupados por emisora, salvo que se pidan los
    clásicos («unadjusted») para las pruebas F y de Hausman.
    """
    regresoras = [c for c in columnas if not (efectos_periodo and c == "pbi_manuf_var")]
    if not efectos_periodo:
        regresoras += TRIMESTRES
    exog = datos[regresoras].assign(const=1.0)
    modelo = PanelOLS(datos["roa"], exog, entity_effects=True, time_effects=efectos_periodo)
    if errores == "clustered":
        return modelo.fit(cov_type="clustered", cluster_entity=True)
    return modelo.fit(cov_type="unadjusted")


def wald(resultado, nombres):
    """Prueba de Wald conjunta de que los coeficientes indicados valen 0, con la covarianza del resultado."""
    b = resultado.params[nombres].to_numpy()
    v = resultado.cov.loc[nombres, nombres].to_numpy()
    estadistico = float(b @ np.linalg.pinv(v) @ b)
    return estadistico, len(nombres), stats.chi2.sf(estadistico, len(nombres))


def prueba_hausman(datos, columnas, fijo_clasico):
    """
    Hausman (1978): compara los coeficientes del efecto fijo y del aleatorio,
    ambos con errores clásicos. H = d'(V_fijo − V_aleatorio)⁻¹d. Supone
    errores sin autocorrelación ni heterocedasticidad; por eso es
    referencial y decide la prueba de Mundlak.
    """
    regresoras = columnas + TRIMESTRES
    aleatorio = RandomEffects(datos["roa"], datos[regresoras].assign(const=1.0)).fit(cov_type="unadjusted")
    d = (fijo_clasico.params[regresoras] - aleatorio.params[regresoras]).to_numpy()
    v = (fijo_clasico.cov.loc[regresoras, regresoras] - aleatorio.cov.loc[regresoras, regresoras]).to_numpy()
    estadistico = float(d @ np.linalg.pinv(v) @ d)
    return estadistico, len(regresoras), stats.chi2.sf(estadistico, len(regresoras)) if estadistico >= 0 else np.nan


def prueba_mundlak(datos, columnas):
    """
    Mundlak (1978), versión robusta: regresión agrupada (MCO) que agrega la
    media de cada emisora de las variables que cambian entre emisoras; los
    errores se agrupan por emisora. Si las medias son conjuntamente
    significativas (Wald), las diferencias entre emisoras están relacionadas
    con las variables y el efecto aleatorio estaría sesgado: corresponde el
    efecto fijo.
    """
    propias = [c for c in columnas if c != "pbi_manuf_var"]
    medias = datos.groupby(level=0)[propias].transform("mean").add_prefix("media_")
    exog = pd.concat([datos[columnas + TRIMESTRES], medias], axis=1).assign(const=1.0)
    resultado = PooledOLS(datos["roa"], exog).fit(cov_type="clustered", cluster_entity=True)
    return wald(resultado, list(medias.columns))


def prueba_wooldridge(datos, columnas):
    """
    Autocorrelación de primer orden en paneles (Wooldridge, 2010): se estima
    el modelo en primeras diferencias (sin constante), y los residuos se
    regresan sobre su rezago. Sin autocorrelación, ese coeficiente es −0,5.
    Estadístico F(1, G − 1) de la hipótesis coeficiente = −0,5, con errores
    agrupados por emisora (G = número de emisoras).
    """
    regresoras = columnas + TRIMESTRES
    tabla = datos.reset_index().sort_values(["codigo_smv", "tiempo"])
    paso = tabla.groupby("codigo_smv")["tiempo"].diff() == 1
    dif = tabla.groupby("codigo_smv")[["roa"] + regresoras].diff()[paso]
    dif["codigo_smv"] = tabla.loc[paso, "codigo_smv"]
    dif["tiempo"] = tabla.loc[paso, "tiempo"]
    x, y = dif[regresoras].to_numpy(float), dif["roa"].to_numpy(float)
    dif["e"] = y - x @ np.linalg.lstsq(x, y, rcond=None)[0]
    dif["e_l1"] = dif.groupby("codigo_smv")["e"].shift(1).where(dif.groupby("codigo_smv")["tiempo"].diff() == 1)
    par = dif.dropna(subset=["e", "e_l1"])
    xx = (par["e_l1"] ** 2).sum()
    b = (par["e"] * par["e_l1"]).sum() / xx
    u = par["e"] - b * par["e_l1"]
    puntajes = (par["e_l1"] * u).groupby(par["codigo_smv"]).sum()
    g = len(puntajes)
    # Varianza agrupada por emisora con la corrección de muestra pequeña G/(G−1) (un solo regresor).
    varianza = (puntajes ** 2).sum() / xx ** 2 * g / (g - 1)
    estadistico = (b + 0.5) ** 2 / varianza
    return estadistico, (1, g - 1), stats.f.sf(estadistico, 1, g - 1)


def prueba_wald_modificada(fijo_clasico):
    """
    Heterocedasticidad entre emisoras (Wald modificada; Greene, 2018): con
    los residuos del efecto fijo, compara la varianza del error de cada
    emisora con la varianza común. W = Σ (σ²ᵢ − σ²)² / Vᵢ, con Vᵢ =
    Σₜ (e²ᵢₜ − σ²ᵢ)² / (Tᵢ (Tᵢ − 1)); sigue una χ² con G grados de libertad.
    """
    e2 = (fijo_clasico.idiosyncratic.squeeze() ** 2).rename("e2").reset_index()
    sigma2 = e2["e2"].mean()
    w = 0.0
    for _, grupo in e2.groupby(e2.columns[0]):
        t = len(grupo)
        s2 = grupo["e2"].mean()
        v = ((grupo["e2"] - s2) ** 2).sum() / (t * (t - 1))
        w += (s2 - sigma2) ** 2 / v
    g = e2[e2.columns[0]].nunique()
    return w, g, stats.chi2.sf(w, g)


def tabla_4_pruebas(datos, columnas):
    """Tabla 4: F de efectos fijos, Hausman, Mundlak, Wooldridge y Wald modificada, con su decisión."""
    fijo_clasico = estimar(datos, columnas, errores="unadjusted")
    filas = []

    def agregar(prueba, nula, nombre, estadistico, gl, p, si_rechaza, si_no):
        decision = "no definida" if pd.isna(p) else (si_rechaza if p < ALFA else si_no)
        filas.append({"prueba": prueba, "hipotesis_nula": nula, "estadistico": f"{nombre} = {estadistico:.3f}",
                      "gl": str(gl), "p_valor": p, "decision": decision})
        registrar(f"PRUEBA | {prueba} | {nombre} = {estadistico:.3f} | gl {gl} | p-valor = {p:.4f} | {decision}")

    f = fijo_clasico.f_pooled
    agregar("F de efectos fijos", "Todas las emisoras tienen la misma constante", "F", f.stat, (f.df, f.df_denom), f.pval,
            "Se requiere efecto fijo de emisora", "Bastaría una regresión común")
    agregar("Hausman", "El efecto aleatorio es consistente", "χ²", *prueba_hausman(datos, columnas, fijo_clasico),
            "Favorece el efecto fijo (referencial)", "No distingue entre efecto fijo y aleatorio (referencial)")
    agregar("Mundlak (robusta)", "Las medias por emisora no explican el ROA", "χ²", *prueba_mundlak(datos, columnas),
            "Corresponde el efecto fijo", "El efecto aleatorio sería aceptable")
    agregar("Wooldridge", "Sin autocorrelación de primer orden", "F", *prueba_wooldridge(datos, columnas),
            "Hay autocorrelación: errores agrupados por emisora", "Sin evidencia de autocorrelación")
    agregar("Wald modificada", "Varianza del error igual entre emisoras", "χ²", *prueba_wald_modificada(fijo_clasico),
            "Hay heterocedasticidad: errores agrupados por emisora", "Sin evidencia de heterocedasticidad")
    guardar_tabla(pd.DataFrame(filas), "tabla_4_pruebas_especificacion")


def estrellas(p):
    """Asteriscos de significancia: * 10 %, ** 5 %, *** 1 %."""
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""


def tabla_5_regresion(datos, columnas, vif_altos):
    """
    Tabla 5: (1) modelo principal; (2) efectos fijos de emisora y de periodo;
    (3) sin las emisoras con subsidiarias; y, si algún VIF supera el umbral,
    una columna sin esa variable (regla 5). Coeficiente con asteriscos y,
    debajo, el error estándar agrupado entre paréntesis. Registra en el log
    si cada coeficiente de interés es robusto (regla 3).
    """
    sin_subsidiarias = datos[~datos.index.get_level_values(0).isin(list(SUBSIDIARIAS))]
    modelos = {"(1) Principal": estimar(datos, columnas),
               "(2) Efectos de periodo": estimar(datos, columnas, efectos_periodo=True),
               "(3) Sin subsidiarias": estimar(sin_subsidiarias, columnas)}
    for variable in vif_altos:
        modelos[f"Sin {VARIABLES[variable]}"] = estimar(datos, [c for c in columnas if c != variable])
    filas = []
    for columna in columnas:
        coef = {"variable": VARIABLES[columna]}
        error = {"variable": ""}
        for nombre, r in modelos.items():
            if columna in r.params.index:
                coef[nombre] = f"{r.params[columna]:.4f}{estrellas(r.pvalues[columna])}"
                error[nombre] = f"({r.std_errors[columna]:.4f})"
            else:
                coef[nombre], error[nombre] = "—", ""
        filas += [coef, error]
    pie = {"Variables de trimestre (T2-T4)": {}, "Prueba conjunta de las variables de trimestre (p-valor)": {},
           "Efecto fijo de emisora": {}, "Efectos fijos de periodo": {}, "Emisoras": {}, "Observaciones": {},
           "R² dentro": {}}
    for nombre, r in modelos.items():
        con_trimestres = all(t in r.params.index for t in TRIMESTRES)
        pie["Variables de trimestre (T2-T4)"][nombre] = "Sí" if con_trimestres else "Absorbidas"
        pie["Prueba conjunta de las variables de trimestre (p-valor)"][nombre] = \
            f"{wald(r, TRIMESTRES)[2]:.4f}" if con_trimestres else "—"
        pie["Efecto fijo de emisora"][nombre] = "Sí"
        pie["Efectos fijos de periodo"][nombre] = "Sí" if nombre.startswith("(2)") else "No"
        pie["Emisoras"][nombre] = str(int(r.entity_info["total"]))
        pie["Observaciones"][nombre] = str(r.nobs)
        pie["R² dentro"][nombre] = f"{r.rsquared_within:.4f}"
    filas += [{"variable": k, **v} for k, v in pie.items()]
    guardar_tabla(pd.DataFrame(filas), "tabla_5_regresion_roa")

    principal = modelos["(1) Principal"]
    intervalo = principal.conf_int(level=0.95)
    for variable in INTERES:
        b0 = principal.params[variable]
        registrar(f"REGRESION | (1) Principal | {variable} | β = {b0:.4f} | EE = {principal.std_errors[variable]:.4f} | "
                  f"p-valor = {principal.pvalues[variable]:.4f} | IC 95 % [{intervalo.loc[variable, 'lower']:.4f}, "
                  f"{intervalo.loc[variable, 'upper']:.4f}]")
        for nombre, r in list(modelos.items())[1:]:
            if variable not in r.params.index:
                continue
            b = r.params[variable]
            robusto = np.sign(b) == np.sign(b0) and intervalo.loc[variable, "lower"] <= b <= intervalo.loc[variable, "upper"]
            registrar(f"ROBUSTEZ | {variable} | {nombre} | β = {b:.4f} | p-valor = {r.pvalues[variable]:.4f} | "
                      f"{'robusto' if robusto else 'sensible: se reporta y se discute'}")


# ---------------------------------------------------------------------------
# FUNCIONES · 6. FIGURAS DE LA PARTE DE REGRESIÓN (FIGURAS 4 A 7)
# ---------------------------------------------------------------------------
def figura_4_histograma_roa(panel):
    """
    Figura 4: histograma del ROA trimestral con todas las filas de la base
    (1 088), con una línea en la mediana. Muestra cómo se reparte la
    rentabilidad y cuántos trimestres tienen pérdida (no se excluyen).
    """
    roa = panel["roa"]
    figura, ax = plt.subplots(figsize=(6.3, 3.2))
    ax.hist(roa, bins=50, color="0.55", edgecolor="black", lw=0.4)
    ax.axvline(roa.median(), color="black", ls="--", lw=1, label=f"Mediana ({roa.median():.2f} %)")
    ax.set_xlabel("ROA trimestral (%)")
    ax.set_ylabel("Trimestres emisora")
    ax.legend(frameon=False, fontsize=8)
    guardar_figura(figura, "figura_4_histograma_roa")
    perdidas = panel[roa < 0].groupby("anio").size().reindex(sorted(panel["anio"].unique()), fill_value=0)
    registrar(f"FIGURA 4 | ROA trimestral | N {len(roa)} | mediana {roa.median():.2f} % | trimestres con pérdida "
              f"(ROA < 0): {int((roa < 0).sum())} ({100 * (roa < 0).mean():.1f} %)")
    registrar("FIGURA 4 | trimestres con pérdida por año | " + " | ".join(f"{a} {int(v)}" for a, v in perdidas.items()))
    # Emisoras a las que pertenecen los trimestres del grupo de la derecha (ROA entre 5 % y 10 %)
    grupo = panel[roa.between(5, 10)].groupby("emisora").size().sort_values(ascending=False)
    registrar(f"FIGURA 4 | trimestres con ROA entre 5 % y 10 %: {int(grupo.sum())} | " +
              " | ".join(f"{e} {int(n)}" for e, n in grupo.items()))

def emisora_anio(panel):
    """
    Una fila por emisora y año, solo con los años que tienen los 4 trimestres.
      - ROA anual = utilidad neta de los 4 trimestres ÷ activo total al cierre
        del cuarto trimestre × 100, todo en soles: la utilidad neta de cada
        trimestre en dólares se convierte con el tipo de cambio de ese
        trimestre (como el activo en activo_total_soles), para no mezclar
        monedas en Quimpac 2015.
      - Tangibilidad y endeudamiento financiero: los del cuarto trimestre
        (saldos al cierre del año).
    """
    datos = panel.assign(utilidad_neta_soles=np.where(panel["moneda_origen"] == "USD",
                                                      panel["utilidad_neta"] * panel["tipo_cambio"],
                                                      panel["utilidad_neta"]))
    completos = datos.groupby(["codigo_smv", "anio"]).filter(lambda g: len(g) == 4)
    suma = completos.groupby(["codigo_smv", "anio"])["utilidad_neta_soles"].sum()
    cierre = completos[completos["trimestre"] == 4].set_index(["codigo_smv", "anio"])
    anual = pd.DataFrame({"roa_anual": 100 * suma / cierre["activo_total_soles"],
                          "tangibilidad": cierre["tangibilidad"],
                          "endeudamiento_fin": cierre["endeudamiento_fin"]}).reset_index()
    return anual


def figura_5_paneles(panel):
    """
    Figura 5: por año, (a) ROA anual, (b) tangibilidad, (c) endeudamiento
    financiero y (d) variación del PBI manufacturero, con el mismo eje de años
    y la franja de la pandemia. En (a) a (c): mediana de las emisoras y, en
    líneas tenues, sus percentiles 25 y 75 (la franja entre ellas muestra las
    diferencias entre empresas). Solo en (a), una recta de tendencia
    descriptiva (mínimos cuadrados sobre las medianas anuales); se informa
    solo su dirección. Las cifras de cada año van al log.
    """
    anual = emisora_anio(panel)
    anios = sorted(anual["anio"].unique())
    figura, ejes = plt.subplots(4, 1, figsize=(6.3, 8.0), sharex=True)
    paneles = [("roa_anual", "(a) ROA anual (%)"), ("tangibilidad", "(b) Tangibilidad (%)"),
               ("endeudamiento_fin", "(c) Endeudamiento\nfinanciero (%)")]
    for ax, (columna, etiqueta) in zip(ejes, paneles):
        franja_pandemia(ax)
        grupos = anual.groupby("anio")[columna]
        mediana, p25, p75 = grupos.median(), grupos.quantile(0.25), grupos.quantile(0.75)
        ax.plot(mediana.index, mediana.values, "-o", color="black", ms=3, label="Mediana")
        ax.plot(p25.index, p25.values, color="0.6", lw=0.8, label="Percentiles 25 y 75")
        ax.plot(p75.index, p75.values, color="0.6", lw=0.8)
        ax.set_ylabel(etiqueta, fontsize=9)
        registrar(f"FIGURA 5 | {columna} por año | mediana (p25 – p75) | " +
                  " | ".join(f"{a} {mediana[a]:.2f} ({p25[a]:.2f} – {p75[a]:.2f})" for a in mediana.index))
        if columna == "roa_anual":
            pendiente, intercepto = np.polyfit(mediana.index, mediana.values, 1)
            ax.plot(mediana.index, intercepto + pendiente * np.array(mediana.index), ":", color="black", lw=1,
                    label="Tendencia")
            registrar(f"FIGURA 5 | tendencia del ROA anual mediano: {'creciente' if pendiente > 0 else 'decreciente'} "
                      f"(pendiente {pendiente:.3f} puntos porcentuales por año)")
            ax.legend(frameon=False, ncol=4, fontsize=7, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    franja_pandemia(ejes[3])
    pbi = pbi_anual(panel)
    ejes[3].plot(pbi.index, pbi.values, "-o", color="black", ms=3)
    ejes[3].axhline(0, color="0.5", lw=0.8)
    ejes[3].set_ylabel("(d) PBI manuf. no\nprimario (var. %)", fontsize=9)
    ejes_anio(ejes[3], anios)
    guardar_figura(figura, "figura_5_paneles_por_anio")
    registrar(f"FIGURA 5 | emisora-años con los 4 trimestres: {len(anual)}")


def figura_6_ventas_pbi(panel):
    """
    Figura 6: en un mismo eje (%), la mediana anual del crecimiento real de
    las ventas de las emisoras (variación interanual de cada trimestre) y el
    promedio anual de la variación del PBI manufacturero no primario. Las dos
    son tasas de variación comparables y responden si las ventas de las
    empresas siguen el ciclo de la industria. El ROA, la tangibilidad y el
    endeudamiento no se incluyen: tienen escalas muy distintas (el ROA ronda
    el 1 % trimestral y la tangibilidad el 50 %), por lo que en un mismo eje
    el ROA quedaría como una línea plana, y su evolución ya está en la
    Figura 5.
    """
    ventas = panel.groupby("anio")["crec_ventas"].median()
    pbi = pbi_anual(panel)
    figura, ax = plt.subplots(figsize=(6.3, 3.4))
    ax.plot(ventas.index, ventas.values, "-o", color="black", ms=3, label="Crecimiento real de las ventas (mediana)")
    ax.plot(pbi.index, pbi.values, "--s", color="0.4", ms=3, label="Variación del PBI manufacturero no primario")
    ax.axhline(0, color="0.6", lw=0.8)
    ax.set_ylabel("Variación interanual (%)")
    ejes_anio(ax, pbi.index)
    ax.legend(frameon=False, fontsize=8)
    guardar_figura(figura, "figura_6_ventas_pbi")
    registrar("FIGURA 6 | mediana del crecimiento real de las ventas por año (%) | " +
              " | ".join(f"{a} {v:.2f}" for a, v in ventas.items()))


def figura_7_regresion_parcial(datos, columnas):
    """
    Figura 7: regresión parcial (Frisch-Waugh-Lovell) de cada variable
    explicativa del modelo principal. En cada panel, el eje horizontal es la
    variable y el vertical el ROA trimestral, los dos después de quitarles
    las diferencias fijas entre emisoras (desviación respecto de la media de
    cada emisora) y el efecto de las demás variables y de las variables de
    trimestre. La pendiente de la recta es exactamente el β de la columna (1)
    de la Tabla 5; el log lo comprueba.
    """
    regresoras = columnas + TRIMESTRES
    centrado = datos[["roa"] + regresoras].groupby(level=0).transform(lambda s: s - s.mean())
    principal = estimar(datos, columnas)
    figura, ejes = plt.subplots(2, 3, figsize=(6.3, 4.6))
    for ax, variable in zip(ejes.flat, columnas):
        otras = centrado[[c for c in regresoras if c != variable]].to_numpy(float)
        proyectar = lambda v: v - otras @ np.linalg.lstsq(otras, v, rcond=None)[0]
        rx = proyectar(centrado[variable].to_numpy(float))
        ry = proyectar(centrado["roa"].to_numpy(float))
        pendiente = (rx @ ry) / (rx @ rx)
        ax.scatter(rx, ry, s=4, color="0.5")
        orden = np.sort(rx)
        ax.plot(orden, pendiente * orden, color="black", lw=1)
        ax.set_title(VARIABLES[variable], fontsize=7)
        ax.tick_params(labelsize=6)
        registrar(f"FIGURA 7 | {variable} | pendiente {pendiente:.6f} | β de la columna (1) "
                  f"{principal.params[variable]:.6f} | diferencia {abs(pendiente - principal.params[variable]):.1e}")
    for ax in list(ejes.flat)[len(columnas):]:
        ax.axis("off")
    figura.supylabel("ROA trimestral (residuo)", fontsize=8)
    guardar_figura(figura, "figura_7_regresion_parcial")

# ---------------------------------------------------------------------------
# EJECUCIÓN PRINCIPAL
# ---------------------------------------------------------------------------
# Cada salida del artículo se puede generar por separado (--salida), en el
# orden en que aparece en el artículo, o todas juntas (--salida todas).
# Las cifras de las notas (Spearman, NIIF 16) tienen su propio paso.
def pasos(panel):
    """Diccionario «nombre de la salida» → función que la genera."""
    def econometria(guardar_a1=False, guardar_a2=False):
        return preparar_regresion(panel, guardar_a1, guardar_a2)

    return {
        "tabla_1": lambda: tabla_1_estadisticos_grados(panel),
        "tabla_2": lambda: tabla_2_causas(panel),
        "figura_1": lambda: figura_1_grados(panel),
        "figura_2": lambda: figura_2_validez(panel),
        "figura_3": lambda: figura_3_gao_pbi(panel),
        "tabla_3": lambda: (correlacion_spearman(panel), tabla_3_estadisticos(*econometria()[:2])),
        "tabla_4": lambda: tabla_4_pruebas(*econometria()[:2]),
        "tabla_5": lambda: tabla_5_regresion(*econometria()),
        "figura_4": lambda: figura_4_histograma_roa(panel),
        "figura_5": lambda: figura_5_paneles(panel),
        "figura_6": lambda: figura_6_ventas_pbi(panel),
        "figura_7": lambda: figura_7_regresion_parcial(*econometria()[:2]),
        "niif16": lambda: niif16(panel),
        "tabla_A1": lambda: econometria(guardar_a1=True),
        "tabla_A2": lambda: econometria(guardar_a2=True),
    }


ORDEN = ["tabla_1", "tabla_2", "figura_1", "figura_2", "figura_3", "tabla_3", "tabla_4", "tabla_5",
         "figura_4", "figura_5", "figura_6", "figura_7", "niif16", "tabla_A1", "tabla_A2"]


def main():
    import argparse
    import linearmodels
    import statsmodels
    lector = argparse.ArgumentParser(description="Script 04: análisis y salidas del artículo")
    lector.add_argument("--salida", choices=ORDEN + ["todas"], default="todas",
                        help="salida que se genera (por defecto, todas en el orden del artículo)")
    salida = lector.parse_args().salida
    registrar("=" * 70)
    registrar(f"INICIO script 04 — análisis | salida: {salida}")
    registrar(f"Python {platform.python_version()} | pandas {pd.__version__} | numpy {np.__version__} | "
              f"statsmodels {statsmodels.__version__} | linearmodels {linearmodels.__version__} | "
              f"matplotlib {matplotlib.__version__}")
    try:
        verificar_encabezado()
        CARPETA_SALIDAS.mkdir(exist_ok=True)
        estilo_figuras()
        panel = preparar_panel(cargar_base())
        tabla_pasos = pasos(panel)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")      # avisos de las librerías; los resultados van al log
            for nombre in (ORDEN if salida == "todas" else [salida]):
                tabla_pasos[nombre]()
    except Detener as error:
        registrar(f"DETENIDO: {error}")
        registrar("=" * 70)
        raise SystemExit(1)
    registrar(f"FIN correcto | salida: {salida} | en {CARPETA_SALIDAS.relative_to(RAIZ).as_posix()}/ hay "
              f"{len(list(CARPETA_SALIDAS.glob('tabla_*.csv')))} tablas y "
              f"{len(list(CARPETA_SALIDAS.glob('figura_*.png')))} figuras")
    registrar("=" * 70)


if __name__ == "__main__":
    main()
