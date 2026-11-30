# Apalancamiento operativo y financiero en la industria manufacturera peruana

**Autora:** Vania Adriana Egas Araujo · **Código de matrícula:** 2024200498D\
**Curso:** Finanzas I (055D), Unidad II · Universidad Nacional del Centro del Perú, Facultad de Economía · 2026-II\
**Tema 82 del temario:** Apalancamiento operativo y financiero en la industria manufacturera peruana\
**Repositorio:** https://github.com/EgasAraujoVaniaAdriana/finanzas-unidad2-tema82_Apalancamiento-Manufactura

Este repositorio contiene la Carpeta N.º 3 (base de datos y código) del trabajo: los scripts de extracción, limpieza y análisis, los datos tal como salen de la fuente, la base procesada, las tablas y figuras del artículo y la documentación para reproducirlos.

## Estructura

```
codigo/
  01_extraccion_api.py      API del BCRP (PBI manufacturero no primario, IPC y tipo de cambio)
  02_scraping_web.py        Estados financieros individuales de la SMV (formulario del SIMV)
  03_limpieza_datos.py      Lectura de los crudos, controles y base procesada
  04_analisis.py            Tablas, figuras, pruebas y regresión del artículo
datos_crudos/
  bcrp/                     3 archivos JSON, tal como los entrega la API
  smv/                      1 200 archivos HTML (20 emisoras × 60 trimestres), tal como los entrega el portal
datos_procesados/
  datos_procesados_2024200498D.csv
salidas/                    7 tablas (CSV) y 7 figuras (PNG) del artículo
evidencias/                 Captura citada en incidencias_fuente.md
diccionario_variables.md    Descripción, unidad, fuente y endpoint de las 29 columnas de la base
incidencias_fuente.md       Comportamiento del portal de la SMV y particularidades de los estados publicados
log_ejecucion.txt           Salida de consola de todas las ejecuciones (fecha y hora, URL, HTTP, filas, SHA-256)
requirements.txt            Versiones exactas de las librerías
.env.example                Plantilla de variables de entorno (ver «Requisitos»)
```

Cada archivo de `codigo/` empieza con las cuatro líneas obligatorias (nombres y apellidos, código de matrícula, tema y fecha de extracción) y explica en su docstring qué hace, sus reglas y sus salidas.

## Fuentes de datos

- Banco Central de Reserva del Perú. (2026). *BCRPData: series PN01764AM, PN38705PM y PN01207PM* [Conjunto de datos]. Recuperado el 23 y el 28 de noviembre de 2026, de https://estadisticas.bcrp.gob.pe/estadisticas/series/api
  - Endpoint usado por el 01: `https://estadisticas.bcrp.gob.pe/estadisticas/series/api/{serie}/json/2011-1/2025-12/esp`
  - PN01764AM: PBI manufactura no primaria (índice 2007 = 100), mensual.
  - PN38705PM: IPC de Lima Metropolitana (índice dic. 2021 = 100), mensual.
  - PN01207PM: tipo de cambio interbancario, promedio del periodo (S/ por US$), mensual.
- Superintendencia del Mercado de Valores [SMV]. (2026). *Información financiera de emisores: estados financieros intermedios individuales* [Conjunto de datos, Portal del Mercado de Valores, SIMV]. Recuperado el 26 de noviembre de 2026, de https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12
  - Formulario usado por el 02 (envío del formulario con los campos de búsqueda y apertura del detalle de cada estado en la misma sesión): la misma URL.

La vía API es el script 01 (BCRPData no pide clave). La vía scraping es el script 02: envía el formulario de la SMV con sus campos, recorre la paginación, hace una pausa de 2 s entre solicitudes y de 10 s entre emisoras, usa un User-Agent identificable y consulta el `robots.txt` en cada ejecución. El portal no publica reglas en su `robots.txt` (ver `incidencias_fuente.md`, incidencia 1, y la captura en `evidencias/`). No hubo bloqueos ni sustitución de fuente.

## Requisitos

- Python 3.13 (las ejecuciones registradas usan Python 3.13.18, en Google Colab).
- Librerías: `pip install -r requirements.txt`.
- **No se necesitan claves ni variables de entorno:** BCRPData y el formulario de la SMV son públicos, y ningún script lee variables de entorno. Por eso `.env.example` no tiene claves; se incluye porque lo exige la consigna.

## Orden de ejecución

Desde la carpeta raíz del repositorio:

```
python codigo/01_extraccion_api.py
python codigo/02_scraping_web.py --etapa lista
python codigo/02_scraping_web.py --etapa verificacion
python codigo/02_scraping_web.py --etapa descarga --lote 1     # lotes 1 a 9
python codigo/03_limpieza_datos.py --etapa diagnostico
python codigo/03_limpieza_datos.py --etapa limpieza
python codigo/04_analisis.py --salida todas
```

- **01:** descarga las tres series del BCRP a `datos_crudos/bcrp/`. Si un crudo ya existe, no lo vuelve a pedir.
- **02:** `lista` y `verificacion` solo escriben en el log (emisoras y trimestres disponibles). `descarga` evalúa las 44 emisoras candidatas por lotes de 5, aplica la regla de selección y guarda un HTML por emisora y trimestre en `datos_crudos/smv/`.
- **03:** `diagnostico` revisa los crudos sin crear archivos; `limpieza` crea la base procesada.
- **04:** genera las 7 tablas y las 7 figuras en `salidas/`. Con `--salida tabla_5` (u otro nombre) genera solo una.

**Para verificar los resultados no hace falta volver a descargar:** los crudos están en `datos_crudos/`, así que basta correr el 03 (`--etapa limpieza`) y el 04. Una nueva descarga no reproduciría exactamente los crudos, porque el BCRP revisa el PBI y la SMV puede recibir nuevas presentaciones.

## Muestra

- **Periodo:** 2012T1-2025T4 (56 trimestres). Se descarga desde 2011 porque el crecimiento real de las ventas compara cada trimestre con el mismo trimestre del año anterior.
- **Fecha de inicio:** 2012T1. **Fecha de corte:** 2025T4. Ambas están declaradas como constantes (`FECHA_INICIO` y `FECHA_CORTE`) en el 01, el 02 y el 03.
- **Fecha de extracción:** del 23 al 28 de noviembre de 2026 (BCRP: 23 y 28 de noviembre; SMV: 26 de noviembre, después de la lista y la verificación de emisoras del 25 de noviembre). Cada script la declara en la cuarta línea de su encabezado.
- **Selección (por código, en el 02):** de 44 emisoras manufactureras no primarias evaluadas, se incluyen las que tienen estados financieros **individuales** en los 60 trimestres de 2011T1-2025T4. Resultado: 20 incluidas y 24 excluidas, con su conteo en las líneas `SELECCION` y `RESUMEN SELECCION` del log.
- **Exclusiones (en el 03):** UNACEM Corp (45) y Compañía Universal Textil (57255) desde 2022T1, porque su costo de ventas está en 0 desde ese trimestre (32 filas). El script comprueba esa condición y la registra en el log.
- **Base final:** 1 088 filas × 29 columnas (18 emisoras × 56 trimestres + 2 × 40).

| Código SMV | Emisora | Código SMV | Emisora |
|---|---|---|---|
| 73 | Alicorp | 330 | Indeco |
| 74470 | Cementos Pacasmayo | 112860 | Laive |
| 49 | Cervecería San Juan | 117 | Leche Gloria |
| 47 | Backus | 84522 | Michell y Cía. |
| 43173 | Aceros Arequipa | 30011 | Quimpac |
| 75981 | Siderperú | 45 | UNACEM Corp |
| 198 | Creditex | 33862 | Yura |
| 101 | Etna | 57255 | Universal Textil |
| 102 | Eternit | 162 | Metales y Aluminio Record |
| 108 | Filamentos Industriales | 119 | Hidrostal |

**Moneda:** Indeco presenta sus estados en dólares en todo el periodo y Quimpac desde 2015T4. Los montos se guardan en su moneda de origen (`moneda_origen`). El activo total y los ingresos, que se usan en nivel o comparando trimestres, se convierten a soles con el tipo de cambio promedio de cada trimestre (PN01207PM). En Alicorp 2025T4 el título del estado dice dólares, pero las cifras están en soles: se registra en soles (ver `incidencias_fuente.md`).

Las fórmulas de todas las variables (GAO, GAF, GAT, ROA, tangibilidad, endeudamiento financiero, crecimiento real de las ventas, tamaño) y los estados de validez de cada grado están en `diccionario_variables.md`.

## Integridad y reproducibilidad

**SHA-256 de la base procesada** (`datos_procesados/datos_procesados_2024200498D.csv`):

```
b760bcf8bd4f2d79bbb26528fb01ff23470dad7e40b3ae3a995661b1a344ec65
```

Para comprobarlo: `sha256sum datos_procesados/datos_procesados_2024200498D.csv` (Linux o macOS) o `Get-FileHash datos_procesados\datos_procesados_2024200498D.csv -Algorithm SHA256` (Windows, PowerShell).

**Prueba en carpeta limpia (30-nov-2026):** se clonó el repositorio en una carpeta nueva, se borraron la base y las 14 salidas, y se ejecutaron el 03 (`--etapa limpieza`) y el 04 (`--salida todas`). La base volvió a tener el SHA-256 de arriba y las 14 salidas tuvieron los mismos SHA-256 que las del repositorio:

| Salida | SHA-256 |
|---|---|
| tabla_1_estadisticos_grados.csv | `4af7edf035ceb86f15372f2c99ad4f92599e0721dc8d3a9868a5906c5f3bdc12` |
| tabla_2_causas_no_validos.csv | `798c443c887e3e62c1e12ecf62f0abd74406905ba37fd7b91f8747a9828bca25` |
| tabla_3_estadisticos_modelo.csv | `606a64eead982303c65cd7e7cc714d19999eef56abd4eeaa01ad27bcec76cd39` |
| tabla_4_pruebas_especificacion.csv | `148747136ece9f0b30a61ee107d90fc14555ca24fca8cc8574410ab48b7b9bfb` |
| tabla_5_regresion_roa.csv | `160c9c8cd63fe0212891411d0f2887e499b7ae0e5c2fb7ca87c13e1051c5b673` |
| tabla_A1_raiz_unitaria.csv | `48d0865eabe53084489a83df4517c469c241ae9d2754badd176e825dd0538243` |
| tabla_A2_vif.csv | `fee7df3064169d3bb211995df334c97388f41daa27c797c8eb1b0fcd69e3f800` |
| figura_1_grados_por_anio.png | `55a2bd37b2c47ad32af57c0b6f5191a6df643b3c98b69d8a27f441717738fe34` |
| figura_2_validez_por_causa.png | `3448a927dd8b687a849ffc15bf0d3f6c359c6dde44a322cf91bcd8100d988e89` |
| figura_3_gao_pbi.png | `eba564615c151a51bc08cae7bb41e6ae81462b2449fe619b61e0084a9aeefa99` |
| figura_4_histograma_roa.png | `43f65c30a2d3c7bea078e4bb1004fdd494ee13b0138223822989d7593a83ca2f` |
| figura_5_paneles_por_anio.png | `cc18a200b82e1a3ed1c9604dfd5209cfa8d7cc1d06e3059fb93762f940ae6871` |
| figura_6_ventas_pbi.png | `329b826e0873887c7c4fd6f03a2e3e3ef7bdb046ac5e9d330d0576209a6c26d0` |
| figura_7_regresion_parcial.png | `440b9a8c78433fbd2aeb384c0ccb195b8a52a0cd2ed41a425f321c225aba7cdf` |

El 04 verifica el SHA-256 y las dimensiones de la base antes de empezar y se detiene si no coinciden. El SHA-256 de cada crudo y de cada salida también queda en `log_ejecucion.txt`.

**Sobre el log:** `log_ejecucion.txt` solo agrega líneas y nunca se edita a mano. Por eso conserva también las corridas con error o repetidas; las que tuvieron un error de lectura del portal se explican en `incidencias_fuente.md`. En cada script, etapa o lote, la corrida válida es la última que termina en «FIN correcto».

## Salidas del análisis (`salidas/`)

| Archivo | Contenido |
|---|---|
| tabla_1_estadisticos_grados.csv | Estadísticos del GAO, el GAF y el GAT, cada uno con sus trimestres válidos |
| tabla_2_causas_no_validos.csv | Trimestres válidos y causas de los no válidos de cada grado |
| tabla_3_estadisticos_modelo.csv | Estadísticos de las variables de la regresión |
| tabla_4_pruebas_especificacion.csv | Pruebas F, Hausman, Mundlak, Wooldridge y Wald modificada |
| tabla_5_regresion_roa.csv | Regresión del ROA trimestral con efecto fijo de emisora y dos columnas de robustez |
| tabla_A1_raiz_unitaria.csv | Pruebas de raíz unitaria (Fisher-ADF y ADF) |
| tabla_A2_vif.csv | Factores de inflación de la varianza |
| figura_1_grados_por_anio.png | Mediana anual del GAO, el GAF y el GAT |
| figura_2_validez_por_causa.png | Trimestres válidos y no válidos por año y causa |
| figura_3_gao_pbi.png | GAO mediano y variación del PBI manufacturero por año |
| figura_4_histograma_roa.png | Distribución del ROA trimestral |
| figura_5_paneles_por_anio.png | ROA anual, tangibilidad, endeudamiento financiero y PBI por año |
| figura_6_ventas_pbi.png | Crecimiento real de las ventas y variación del PBI manufacturero |
| figura_7_regresion_parcial.png | Regresión parcial de cada variable del modelo principal |

Las cifras que el artículo cita de estas salidas, y otras que no caben en una tabla, quedan en las líneas `TABLA`, `FIGURA`, `PRUEBA`, `REGRESION` y `ROBUSTEZ` del log.

## Limitaciones de los datos

- **Estados individuales:** no incluyen a las subsidiarias. Por eso la regresión tiene una columna de robustez sin las 6 emisoras cuyas subsidiarias pesan 20 % o más de su activo.
- **Gasto financiero positivo:** 7 trimestres lo traen positivo en la fuente. Se conservan como en la fuente, sin cambiar el signo ni usar el valor absoluto, y no se usan en el GAF (`estado_gaf` = `gasto_fin_inconsistente`).
- **Utilidad neta del ejercicio:** incluye las operaciones discontinuadas, que aparecen en 40 trimestres. Solo afecta al ROA.
- **Propiedades, planta y equipo en 0:** en 3 trimestres (Aceros Arequipa 2012T1 y 2012T2; Laive 2014T3). Se conservan como en la fuente.
- **Tipo de cambio:** el activo es un saldo de cierre, pero se convierte con el tipo de cambio promedio del trimestre.
- **IPC como deflactor:** mide precios al consumidor, no los precios de venta de cada empresa.
- **NIIF 16:** desde 2019 los arrendamientos se registran como pasivos; el 04 compara el endeudamiento financiero antes y después de 2019 (línea `NIIF 16` del log).

## Uso de inteligencia artificial

Se usó un asistente de inteligencia artificial (Claude, de Anthropic) como apoyo para escribir y revisar el código, los comentarios y esta documentación. Las decisiones de diseño, la selección de fuentes y emisoras, la ejecución de los scripts y la verificación de cada resultado son de la autora. El docstring de cada script declara este uso.
