# Informes de campo

[English](field-reports.md) · **Español** · [Português](field-reports.pt-BR.md)

Un informe de campo es un enlace observado entre dos puntos: dónde estaban ambas antenas, a qué altura, con qué
ajustes de radio y si los paquetes llegaron. ridgehop compara su predicción para cada informe con lo que pasó, así
que los enlaces que fallaron importan tanto como los que funcionaron.

Cada informe es un archivo JSON en [`data/field-reports/`](../data/field-reports/), revisado contra
[`schema.json`](../data/field-reports/schema.json).

## Agregar un informe

1. Copia un archivo existente, por ejemplo
   [`meshtastic-254km-hailstone-west-butte.json`](../data/field-reports/meshtastic-254km-hailstone-west-butte.json),
   y cámbiale el nombre. El nombre del archivo (sin `.json`) debe ser igual a su `id`: letras minúsculas, dígitos y
   guiones.
2. Completa los campos de abajo.
3. Corre `uv run python scripts/validate_reports.py` y abre un PR. CI corre la misma revisión en cada archivo.

`ridgehop evaluate data/field-reports` compara cada informe con la predicción de ridgehop (descarga terreno). El
[informe de precisión](accuracy-report.md) es su salida; un flujo nocturno revisa que esté al día.

¿Sin git? Abre un [issue de informe de campo](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml)
y un mantenedor lo convierte en archivo.

## Importar un Range Test de Meshtastic

Para tus propias mediciones de enlace directo, usa un `rangetest.csv` de un ESP32
[Range Test](https://meshtastic.org/docs/configuration/module/range-test/) por receptor, en orden de registro. Da el
preset real y las alturas de antena en metros sobre el suelo (`rx elevation` es la altitud, no la altura de la
antena). Elige un slug de campaña único y un directorio nuevo:

```bash
uv run python scripts/rangetest_to_reports.py rangetest.csv --out reports --campaign hill-test \
  --preset meshtastic/US/LONG_FAST --sender-height 3 --rx-height 1.5
uv run python scripts/validate_reports.py reports
```

Cada fila se une al primer enlace cuyo **emisor y receptor** estén cada uno a menos de `evaluate.SAME_SITE_M` (500 m)
de las primeras posiciones registradas de ese enlace. Si no, empieza un enlace nuevo. Las posiciones `(0, 0)`
faltantes se saltan con un aviso. Cada informe cuenta los paquetes recibidos y da la mediana de RSSI y SNR. Para
cada nodo `from`, `seq 10` y luego `seq 12` en la misma parada cuentan como tres enviados. Un cambio de enlace
empieza una cuenta nueva, incluso al volver. Las secuencias faltantes, repetidas o decrecientes dentro de una visita
dejan `packets_sent` fuera de ese informe.

El registro solo muestra éxitos. Agrega aparte los enlaces fallidos que conozcas. Revisa las coordenadas antes de
compartir los archivos JSON como `own-measurement`; pueden revelar ubicaciones privadas.

## Campos

| Campo | Requerido | Significado |
|---|---|---|
| `id` | sí | Igual al nombre del archivo. |
| `a`, `b` | sí | `lat`, `lon` en grados decimales, `height_m` sobre el suelo, `name` opcional. |
| `radio.preset` | sí | Un nombre de `ridgehop presets`. Otros campos de `radio` reemplazan el preset: `frequency_mhz`, `tx_power_dbm`, `antenna_gain_a_dbi`, `antenna_gain_b_dbi`, `cable_loss_db`, `sensitivity_dbm`. |
| `observed.worked` | sí | `true` si al menos un paquete se decodificó por el enlace directo, sin relevo en medio. |
| `observed.*` | no | `direction` (`a_to_b`, `b_to_a`, `both`), `packets_sent`, `packets_received`, `rssi_dbm`, `snr_db`. |
| `source.url`, `source.license` | sí | De dónde vienen los datos y la licencia de esa página. |
| `source.archive_url`, `source.attribution` | no | Una copia archivada y a quién dar crédito. |
| `date`, `campaign`, `estimated`, `notes` | no | Ver abajo. |

El validador también revisa que `a` y `b` sean distintos, que `packets_received ≤ packets_sent`, que `worked`
concuerde con `packets_received`, que un enlace fallido no tenga RSSI ni SNR, que el preset exista, que la fecha no
sea futura y que el mismo enlace no se informe dos veces (mismos extremos, fecha y preset, con A→B y B→A contados
como el mismo enlace).

## Reglas

- **Solo hechos.** Coordenadas, alturas, ajustes, resultado y lecturas. No copies texto, fotos ni mapas de la
  fuente; `notes` es para una línea corta en tus propias palabras.
- **Cita y licencia cada informe.** `source.license` es el id SPDX de la licencia de la fuente (`CC-BY-4.0`, …),
  `not-stated` cuando la página no da ninguna, u `own-measurement` para tus propios datos, que entonces se publican
  bajo la licencia de este repositorio. `source.url` es requerido salvo que los datos sean tu propia medición.
- **Di qué estimaste.** Si un valor no lo dice la fuente (una altura leída de una foto, una posición puesta en un
  mapa), ponlo en `estimated`, por ejemplo `["a.height_m", "radio.tx_power_dbm"]`. Los campos que dejas fuera de
  `radio` toman el valor del preset. Un informe con una posición estimada (`a.lat`, `a.lon`, `b.lat` o `b.lon`) aparece
  en el informe de precisión, pero no cuenta en sus números hasta que se confirme la posición.
- **Un archivo por enlace.** Los informes de la misma campaña o red comparten un slug de `campaign`.

## Fuentes en el conjunto de datos

| Campaña | Informes | Licencia | Cómo se eligieron |
|---|---|---|---|
| Récord de alcance Meshtastic, Alberta–Montana | 1 | no indicada | El récord listado en la documentación de range test de Meshtastic. Las alturas son estimadas. |
| [Funchal, Madeira](https://doi.org/10.17632/79vh7wnwhg.2) (Azevedo y Mendonça, Universidade da Madeira) | 15 | CC BY 4.0 | [`scripts/import_funchal.py`](../scripts/import_funchal.py): por gateway, las ubicaciones de subida en los percentiles de distancia 10, 30, 50, 70 y 90. |

Los enlaces de Funchal usan SF12 a 125 kHz, así que toman el preset `lorawan/AU915/DR0` (mismo factor de dispersión
y ancho de banda) con la frecuencia de la campaña y 14 dBm de potencia; ridgehop aún no tiene preset EU868 (#49).
Los informes son una muestra fija de la campaña, convertida a este formato; cada enlace de gateway cuenta 8 paquetes
y RSSI y SNR son las medianas de los paquetes recibidos.
