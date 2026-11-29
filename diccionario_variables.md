# Diccionario de variables

**Archivo:** `datos_procesados/datos_procesados_2024200498D.csv`, generado por `codigo/03_limpieza_datos.py` (etapa `limpieza`).
**Contenido:** 1 088 filas × 29 columnas. Cada fila es una emisora en un trimestre (panel 2012T1-2025T4).
**Emisoras:** 20 empresas manufactureras no primarias con estados financieros individuales en los 60 trimestres de 2011T1-2025T4 en la SMV. UNACEM Corp (45) y Compañía Universal Textil (57255) tienen 40 trimestres, porque salen de la base desde 2022T1: su costo de ventas está en 0 desde 2022T1 (ver `incidencias_fuente.md`). Las otras 18 tienen 56.
**Formato:** CSV separado por comas, codificación UTF-8, saltos de línea LF. Los decimales se escriben con punto y hasta 6 cifras.
**SHA-256:** `b760bcf8bd4f2d79bbb26528fb01ff23470dad7e40b3ae3a995661b1a344ec65`

## Fuentes

| Abreviatura | Fuente |
|---|---|
| SMV | Superintendencia del Mercado de Valores, Información financiera de emisores (SIMV): estados financieros intermedios individuales, descargados por `codigo/02_scraping_web.py` |
| BCRP | Banco Central de Reserva del Perú, BCRPData: series mensuales PN01764AM, PN38705PM y PN01207PM, descargadas por `codigo/01_extraccion_api.py` |
| Cálculo | Columna calculada por `codigo/03_limpieza_datos.py` con las columnas indicadas |

## Llaves
- **Emisora:** `codigo_smv` (código de la emisora en la SMV).
- **Fila del panel:** `codigo_smv` + `periodo`. No hay filas repetidas; el script lo comprueba.
- **Unión SMV-BCRP:** `periodo`. El PBI, el IPC y el tipo de cambio son iguales para todas las emisoras en un mismo trimestre.

## Columnas

### Identificación

| N.º | Columna | Tipo | Descripción | Fuente | Frecuencia | URL o endpoint |
|---|---|---|---|---|---|---|
| 1 | `codigo_smv` | texto | Código de la emisora en la SMV (lista de empresas del formulario de Información Financiera) | SMV | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 2 | `emisora` | texto | Denominación social de la emisora, tal como aparece en la SMV | SMV | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 3 | `periodo` | texto | Año y trimestre, con el formato `AAAATn` (2012T1 a 2025T4) | SMV | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |

### Montos de los estados financieros (miles, en la moneda de origen)

Se copian del crudo sin cambios: misma moneda (`moneda_origen`) y mismo signo. En la SMV, los montos negativos aparecen entre paréntesis y aquí se guardan con signo menos. El estado de resultados usa la columna «Específico», que corresponde solo al trimestre y no al acumulado del año. El balance usa el saldo al cierre del trimestre.

| N.º | Columna | Tipo | Unidad | Partida en la SMV | Estado | Frecuencia | URL o endpoint |
|---|---|---|---|---|---|---|---|
| 4 | `ingresos` | entero | miles de S/ o US$, ver `moneda_origen` | «Ingresos de Actividades Ordinarias». En 2011-2012 esa línea es un encabezado en 0 y el monto está en «Total de Ingresos de Actividades Ordinarias», que es la que se lee | Resultados | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 5 | `costo_ventas` | entero | miles de S/ o US$, ver `moneda_origen` | «Costo de Ventas». Negativo, como en la fuente | Resultados | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 6 | `ganancia_bruta` | entero | miles de S/ o US$, ver `moneda_origen` | «Ganancia (Pérdida) Bruta». Se cumple `ingresos + costo_ventas = ganancia_bruta` en las 1 088 filas | Resultados | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 7 | `utilidad_operativa` | entero | miles de S/ o US$, ver `moneda_origen` | «Ganancia (Pérdida) Operativa» (en 2013-2016: «Ganancia (Pérdida) por actividades de operación») | Resultados | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 8 | `gasto_financiero` | entero | miles de S/ o US$, ver `moneda_origen` | «Gastos Financieros». Negativo, como en la fuente; 7 trimestres vienen positivos (ver `estado_gaf`) | Resultados | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 9 | `utilidad_neta` | entero | miles de S/ o US$, ver `moneda_origen` | «Ganancia (Pérdida) Neta del Ejercicio» (incluye operaciones discontinuadas) | Resultados | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 10 | `activo_total` | entero | miles de S/ o US$, ver `moneda_origen` | «TOTAL DE ACTIVOS» | Balance | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 11 | `ppe_neto` | entero | miles de S/ o US$, ver `moneda_origen` | «Propiedades, Planta y Equipo» (en 2011-2016: «Propiedades, Planta y Equipo (neto)»). Es el valor neto de depreciación | Balance | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 12 | `otros_pas_fin_corr` | entero | miles de S/ o US$, ver `moneda_origen` | «Otros Pasivos Financieros» del pasivo corriente | Balance | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 13 | `otros_pas_fin_nocorr` | entero | miles de S/ o US$, ver `moneda_origen` | «Otros Pasivos Financieros» del pasivo no corriente | Balance | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |

Los títulos de algunas partidas cambian entre años según la versión de la taxonomía de la SMV. El script 03 reúne los equivalentes en la constante `TITULOS`.

### Moneda

| N.º | Columna | Tipo | Unidad | Descripción | Fuente | Frecuencia | URL o endpoint |
|---|---|---|---|---|---|---|---|
| 14 | `moneda_origen` | texto | PEN o USD | Moneda del estado, leída del título de cada crudo («En miles de soles» o «En miles de dólares»). Hay 97 filas en USD: Indeco (330), todo el periodo, y Quimpac (30011), desde 2015T4. En Alicorp 2025T4 el título dice dólares, pero las cifras están en soles (su columna comparativa coincide con el cierre en soles de 2024T4): se registra PEN | SMV | trimestral | https://www.smv.gob.pe/simv/Frm_InformacionFinanciera?data=A70181B60967D74090DCD93C4920AA1D769614EC12 |
| 15 | `tipo_cambio` | decimal | S/ por US$ | Promedio simple de los 3 meses del trimestre de la serie PN01207PM (tipo de cambio promedio del periodo, interbancario, promedio). Está en todas las filas, pero solo se usa en las que están en USD | BCRP | mensual en la fuente, promedio trimestral | https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN01207PM/json/2011-1/2025-12/esp |
| 16 | `activo_total_soles` | decimal | miles de S/ | `activo_total × tipo_cambio` si `moneda_origen` = USD; igual a `activo_total` si es PEN | Cálculo | trimestral | — |
| 17 | `ingresos_soles` | decimal | miles de S/ | `ingresos × tipo_cambio` si `moneda_origen` = USD; igual a `ingresos` si es PEN | Cálculo | trimestral | — |

Solo se convierten el activo total y los ingresos, porque son los únicos montos que se usan en nivel (`ln_activos`) o comparando dos trimestres (`crec_ventas`). Los demás indicadores son cocientes de un mismo trimestre, en los que la moneda se cancela. **Limitación:** el activo es un saldo y se convierte con el tipo de cambio promedio del trimestre, no con el de cierre.

### Series del BCRP

| N.º | Columna | Tipo | Unidad | Descripción | Fuente | Frecuencia | URL o endpoint |
|---|---|---|---|---|---|---|---|
| 18 | `pbi_manuf_var` | decimal | % | Variación interanual del PBI manufacturero no primario: `(PBI_t ÷ PBI_t-4 − 1) × 100`, donde PBI es el promedio simple de los 3 meses del trimestre de la serie PN01764AM (índice 2007 = 100) | BCRP | mensual en la fuente, promedio trimestral | https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN01764AM/json/2011-1/2025-12/esp |
| 19 | `ipc` | decimal | índice (dic. 2021 = 100) | Promedio simple de los 3 meses del trimestre de la serie PN38705PM (IPC de Lima Metropolitana). Se usa para deflactar `crec_ventas` y `ln_activos` | BCRP | mensual en la fuente, promedio trimestral | https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN38705PM/json/2011-1/2025-12/esp |

### Grados de apalancamiento (veces)

Se calculan en todas las filas. **Solo tienen sentido cuando su estado es `valido`** (columnas 28 y 29): la fórmula de punto se dispara cerca del punto de equilibrio y pierde sentido con pérdidas (Dudycz, 2024). Por eso el script 04 usa solo las filas válidas.

| N.º | Columna | Tipo | Fórmula | Fuente | Frecuencia | URL o endpoint |
|---|---|---|---|---|---|---|
| 20 | `gao` | decimal | `ganancia_bruta ÷ utilidad_operativa`. La ganancia bruta aproxima el margen de contribución, porque trata el costo de ventas como costo variable | Cálculo | trimestral | — |
| 21 | `gaf` | decimal | `utilidad_operativa ÷ (utilidad_operativa − GF)`, con `GF = −gasto_financiero` (el gasto con signo cambiado, porque la fuente lo trae negativo) | Cálculo | trimestral | — |
| 22 | `gat` | decimal | `gao × gaf` | Cálculo | trimestral | — |

### Variables del modelo

| N.º | Columna | Tipo | Unidad | Fórmula | Fuente | Frecuencia | URL o endpoint |
|---|---|---|---|---|---|---|---|
| 23 | `roa` | decimal | % | `utilidad_neta ÷ activo_total × 100`. Es trimestral (sin anualizar) y usa el activo al cierre del trimestre | Cálculo | trimestral | — |
| 24 | `tangibilidad` | decimal | % | `ppe_neto ÷ activo_total × 100` | Cálculo | trimestral | — |
| 25 | `endeudamiento_fin` | decimal | % | `(otros_pas_fin_corr + otros_pas_fin_nocorr) ÷ activo_total × 100` | Cálculo | trimestral | — |
| 26 | `crec_ventas` | decimal | % | Crecimiento real interanual de los ingresos: `[(ingresos_soles_t ÷ ipc_t) ÷ (ingresos_soles_t-4 ÷ ipc_t-4) − 1] × 100`. El trimestre t-4 es el mismo trimestre del año anterior de la misma emisora; para 2012 se usan los estados de 2011. Queda vacía si las ventas de t-4 faltan o no son positivas (no hubo ningún caso) | Cálculo | trimestral | — |
| 27 | `ln_activos` | decimal | logaritmo natural | `ln(activo_total_soles ÷ ipc)`: tamaño de la emisora, medido por su activo real (en soles constantes de dic. 2021, miles) | Cálculo | trimestral | — |

Las variables de trimestre (T2, T3 y T4) y los rezagos (t-1) no son columnas de la base: el script 04 los construye a partir de `periodo`.

### Estados de validez

Las condiciones se prueban en el orden de la tabla: cada fila recibe el primer estado que cumple.

**28. `estado_gao`** (texto) · Fuente: Cálculo · Frecuencia: trimestral · URL o endpoint: —

| Valor | Condición | Filas |
|---|---|---|
| `dato_faltante` | Falta la ganancia bruta o la utilidad operativa | 0 |
| `utilidad_op_no_positiva` | Utilidad operativa ≤ 0 | 121 |
| `ganancia_bruta_no_positiva` | Utilidad operativa > 0 y ganancia bruta ≤ 0 | 1 |
| `utilidad_op_supera_ganancia_bruta` | Utilidad operativa > ganancia bruta > 0 (GAO entre 0 y 1) | 21 |
| `valido` | Ganancia bruta ≥ utilidad operativa > 0 (GAO ≥ 1) | 945 |

**29. `estado_gaf`** (texto) · Fuente: Cálculo · Frecuencia: trimestral · URL o endpoint: —

| Valor | Condición | Filas |
|---|---|---|
| `dato_faltante` | Falta la utilidad operativa o el gasto financiero | 0 |
| `gasto_fin_inconsistente` | El gasto financiero viene positivo en la fuente (la línea registró un ingreso o una reversión) | 7 |
| `utilidad_op_no_positiva` | Utilidad operativa ≤ 0 | 120 |
| `utilidad_op_no_cubre_gasto_fin` | 0 < utilidad operativa ≤ GF | 33 |
| `valido` | Utilidad operativa > GF ≥ 0 (con GF = 0, el GAF es 1) | 928 |

El GAT es válido cuando los dos estados son `valido`, lo que ocurre en 908 filas (la muestra común).

## Tratamiento de datos faltantes y casos especiales

| Caso | Tratamiento | Justificación |
|---|---|---|
| Celdas vacías | No hay ninguna en las 29 columnas (el log registra el conteo por columna) | Las 10 partidas se encontraron con valor en los 1 200 estados descargados |
| Rellenar o imputar | No se rellena ni se imputa ningún valor | Un valor inventado no estaría en la fuente |
| Gasto financiero positivo (7 trimestres) | Se conserva como en la fuente; `estado_gaf` = `gasto_fin_inconsistente` | Cambiarle el signo o usar su valor absoluto inventaría un gasto que la empresa no tuvo |
| Gasto financiero en 0 (5 trimestres) | Se conserva; GAF = 1 | Es un dato real (trimestre sin gasto financiero) |
| PPE en 0 (Aceros Arequipa 2012T1 y 2012T2, Laive 2014T3) | Se conserva; tangibilidad = 0 % | Así lo publicó la empresa; mover montos entre partidas sería editar la fuente. Se declara como limitación |
| UNACEM y Universal Textil desde 2022T1 (32 filas) | Salen de la base (constante `EXCLUSIONES` del script 03) | Costo de ventas en 0 desde 2022T1 (el script lo comprueba en cada trimestre excluido). Evidencia en `incidencias_fuente.md` |
| Título en dólares con cifras en soles (Alicorp 2025T4) | Se registra como PEN | La columna comparativa coincide con el cierre en soles de 2024T4 |

## Limitaciones de las variables
- **Estados individuales:** en las emisoras con subsidiarias, el activo incluye la inversión en ellas y la utilidad neta incluye sus resultados. Por eso la tangibilidad puede subestimarse y el ROA no refleja solo la operación propia.
- **Arrendamientos (NIIF 16, desde 2019):** los balances no tienen líneas propias de arrendamientos. El pasivo por arrendamiento estaría dentro de «Otros Pasivos Financieros» y el derecho de uso dentro de la PPE, lo que puede elevar el endeudamiento financiero y la tangibilidad desde 2019.
- **Costo de ventas como costo variable:** el costo de ventas incluye costos fijos de producción, así que el GAO calculado tiende a subestimar el apalancamiento operativo.
- **Operaciones discontinuadas:** `utilidad_neta` las incluye; en 40 trimestres de los estados descargados son distintas de 0.
- **IPC como deflactor:** mide precios al consumidor, no los precios de venta de cada empresa, así que `crec_ventas` real es una aproximación.
