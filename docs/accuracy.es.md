# Precisión frente a enlaces Meshtastic documentados

> Traducción de [accuracy.md](accuracy.md). Si hay alguna diferencia, manda la versión en inglés. | [Português](accuracy.pt-BR.md)

ridgehop implementa el modelo Longley-Rice / ITM por su cuenta (itmlogic, ejecutado con las
convenciones de SPLAT!) y se comprueba frente al motor del
[Meshtastic Site Planner](https://site.meshtastic.org) (el `point_to_point_ITM` de SPLAT!).
Esta página comprueba dos cosas en enlaces reales y documentados públicamente:

1. **Coincidencia con el motor del Site Planner:** ridgehop y SPLAT! dan la misma pérdida de
   trayecto sobre el mismo perfil de terreno.
2. **Coincidencia con el campo:** estos enlaces funcionaron en la realidad, así que ridgehop
   no debe llamarlos `unreachable`.

Los tres enlaces son los récords tierra-tierra que figuran en la página oficial de Meshtastic
[Range Tests](https://meshtastic.org/docs/overview/range-tests/)
([fuente](https://github.com/meshtastic/meshtastic/blob/master/docs/about/overview/range-test.mdx)).
La comprobación automática es [`tests/test_accuracy.py`](../tests/test_accuracy.py). Los
perfiles están guardados en
[`tests/reference/field_links.json`](../tests/reference/field_links.json) y se regeneran con
`uv run python tests/reference/make_reference.py field`.

## Resultados

| Récord | Documentado | Distancia de ridgehop | Pérdida ITM de ridgehop | Pérdida ITM de SPLAT! | Diferencia | Margen de ridgehop | Veredicto | Realidad |
|---|---|---|---|---|---|---|---|---|
| XARC (Apeninos, IT) → Snežnik (SI), 868 MHz SF12/62.5 kHz | 331 km | 330.5 km | 157.8 dB | 157.9 dB | -0.05 dB | +5.7 dB | marginal | funcionó |
| Hailstone Butte (AB, CA) → West Butte (MT, US), 915 MHz LongFast | 254 km | 253.6 km | 154.5 dB | 154.2 dB | +0.21 dB | +4.4 dB | marginal | funcionó |
| laderas de Karioi → laderas de Taranaki (NZ), 868 MHz SF12/125 kHz | 166 km | 166.5 km | 140.0 dB | 139.9 dB | +0.15 dB | +27.5 dB | reachable | funcionó |

Los tres difieren de SPLAT! en **≤ 0.21 dB**, muy por debajo de la tolerancia de 6 dB. Las tres
predicciones son positivas (ningún falso «unreachable»). Los dos récords más largos salen
`marginal`: solo unos pocos dB por encima de la sensibilidad. Eso encaja con enlaces que
fueron intentos de récord al límite de lo que funciona.

## GLO-30 frente a SRTM: ¿cuánto cambia la respuesta solo por la fuente de terreno?

El Site Planner obtiene su terreno de SRTM (AWS Terrain Tiles), mientras que ridgehop usa
Copernicus GLO-30. La sección anterior pasa el mismo perfil GLO-30 a cada motor, así que
valida el modelo de propagación, no la fuente de terreno. Esta sección cambia solo el arreglo
de elevaciones: mismos puntos de círculo máximo, mismos parámetros ITM, misma radio y alturas
de antena.

**Método** ([`tests/reference/compare_terrain_sources.py`](../tests/reference/compare_terrain_sources.py)):

1. Los perfiles GLO-30 son los arreglos guardados en
   [`reference.json`](../tests/reference/reference.json) (los cinco enlaces de Santiago) y
   [`field_links.json`](../tests/reference/field_links.json) (los tres récords).
2. SRTM se muestrea en exactamente los mismos puntos desde la capa PNG «terrarium» de AWS
   Terrain Tiles, `https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png`
   (zoom 12, ~30 m, interpolación bilineal; la elevación es `(R·256 + G + B/256) − 32768` m).
   Los tiles se guardan en caché en `~/.cache/ridgehop/terrarium`.
3. Ambos perfiles pasan por `ridgehop.itm.path_loss` con los valores por defecto del Site
   Planner. Los enlaces de Santiago usan 915 MHz y sus alturas de antena guardadas; los
   márgenes usan la radio LongFast de EE. UU. por defecto. Los récords usan la radio guardada
   en `field_links.json` (potencia TX, ganancias, pérdida del cable, sensibilidad), como en la
   tabla de arriba.
4. Se reproduce con `uv run python tests/reference/compare_terrain_sources.py` (hace falta red;
   **no** forma parte de la ejecución de pytest). `--zoom 13` repite el muestreo a ~15 m,
   `--out results.json` guarda los números.

**Resultados (zoom 12, 2026-12-11):**

| Enlace | km | Pérdida GLO-30 | Pérdida SRTM | Δ pérdida | Margen GLO-30 | Margen SRTM |
|---|---:|---:|---:|---:|---:|---:|
| san_cristobal_manquehue | 9.5 | 111.3 dB | 111.3 dB | +0.0 | +43.7 dB | +43.7 dB |
| providencia_lo_barnechea | 12.1 | 175.0 dB | 175.5 dB | +0.5 | −20.0 dB | −20.5 dB |
| san_cristobal_calan | 9.5 | 111.3 dB | 111.3 dB | +0.0 | +43.7 dB | +43.7 dB |
| manquehue_el_plomo | 36.5 | 162.7 dB | 186.4 dB | **+23.7** | −7.7 dB | −31.4 dB |
| san_cristobal_valparaiso | 101.8 | 221.7 dB | 221.8 dB | +0.1 | −66.7 dB | −66.8 dB |
| record_331km_xarc_sneznik | 330.5 | 157.8 dB | 157.8 dB | −0.0 | +5.7 dB | +5.7 dB |
| record_254km_hailstone_westbutte | 253.6 | 154.5 dB | 155.0 dB | +0.6 | +4.4 dB | +3.8 dB |
| record_166km_karioi_taranaki | 166.5 | 140.0 dB | 140.9 dB | +0.8 | +27.5 dB | +26.7 dB |

**Qué muestra esto:**

- En 7 de los 8 enlaces, la fuente de terreno cambia la pérdida en **≤ 0.8 dB**, y ningún
  veredicto cambia. En estos trayectos, GLO-30 y SRTM coinciden lo bastante bien como para que
  la elección del terreno no explique una discrepancia entre el Site Planner y ridgehop.
- `manquehue_el_plomo` es la excepción: **+23.7 dB**. Su antena está en la cumbre de El Plomo,
  y SRTM pone el extremo ~12 m más alto que GLO-30. Con una antena de 2 m y la obstrucción
  justo en el receptor, la difracción ITM es extremadamente sensible a esos metros (el mismo
  efecto que la lección sobre la ubicación del sitio de más abajo). El zoom 13 da +22.6 dB, así
  que no es un artefacto de la resolución de los tiles.
- La diferencia media absoluta de terreno es de 1–8 m por enlace (máx. 36 m). Alrededor de
  Santiago, SRTM sale ~6 m más alto en promedio (los dos DEM usan referencias verticales
  distintas y GLO-30 es un DSM con vegetación/edificios); en los récords largos, el sesgo es
  inferior a 1.5 m.

**Salvedades:** terrarium es un mosaico global (SRTM más otras fuentes fuera de su cobertura),
y el Site Planner reduce SRTM a 90 m por defecto antes de que SPLAT! lo vea, así que su terreno
es más suave que los ~30 m muestreados aquí. Esta comparación aísla la fuente de terreno; no
reproduce todo el pipeline del Site Planner.

## Cómo se ubicaron los sitios

Las páginas de los récords dan nombres de lugares e imágenes de mapas, no coordenadas. Cada
extremo se ubicó así:

- **331 km:** el mapa del récord (`MartinR7-map.webp`) etiqueta los extremos como «XARC», en la
  cresta de los Apeninos junto al Monte Cimone / Lago di Pratignano, y «Snežnik» (Eslovenia).
  Cada extremo es el punto GLO-30 más alto en un radio de ~400 m del punto etiquetado. Los
  330.5 km resultantes coinciden con los 331 km documentados. El perfil oficial de Radio
  Mobile (`MartinR7-path.webp`) muestra línea de vista, y ridgehop también.
- **254 km:** el mapa (`kboxlabs_map.webp`) nombra Hailstone Butte y West Butte. Sus cumbres se
  encuentran de la misma manera (253.6 km frente a los 254 km documentados).
- **166 km:** la captura de heywhatsthat (`topographical_map.webp`) imprime el extremo lejano
  (39.269758 S, 174.095919 E, 944 m; GLO-30 da 937 m), el rumbo (201°) y la distancia (166 km).
  El extremo cercano es el punto en ese rumbo y a esa distancia cuya elevación coincide con el
  inicio del perfil (~375 m).

**Supuesto, porque los récords no lo dicen:**

- Alturas de antena de 2 m.
- Potencia TX de 22 dBm (el máximo del RAK4631 / SX1262).
- 2 dBi cuando no se da la ganancia de la antena.
- 2 dB de pérdida del cable.

Las ganancias de antena documentadas se usan tal como se dan (5.8/2, 5/6 dBi). La sensibilidad
sigue la fórmula habitual de ridgehop para el SF y el ancho de banda documentados.

## Qué aprendimos: la ubicación del sitio importa más que el modelo

En una primera pasada, el extremo de los 331 km se ajustó al punto más alto de una rejilla de
~50 m. Eso dejó la «antena» en una ladera con un punto 12 m más alto a solo 80 m, y el enlace
salió **unreachable con −52 dB**. Moverlo ~60 m hasta la cumbre real (una rejilla de 10 m) da
+5.7 dB. ITM es muy sensible a los obstáculos justo al lado de una antena baja, así que unas
pocas decenas de metros de error de posición pueden cambiar el resultado en decenas de dB.

Conclusión para los usuarios: hay que dar las coordenadas reales de la antena. Si la obstrucción
principal está a menos de ~100 m de un extremo, conviene revisar las coordenadas antes de
fiarse del veredicto. `link_check` avisa de este caso
([#28](https://github.com/Joaquincuevas/ridgehop/issues/28)).

## Límites de esta comprobación

- Son tres enlaces, todos ellos éxitos. Eso muestra que ridgehop no se pierde enlaces que se
  sabe que funcionan; no puede mostrar que una predicción `reachable` nunca se equivoque. Lo
  que hace falta ahora son datos de enlaces que fallaron (y SNR/RSSI)
  ([issue de calibración](https://github.com/Joaquincuevas/ridgehop/issues/25)).
- A ridgehop y a SPLAT! se les pasa el mismo perfil GLO-30, así que la comparación aísla el
  modelo de propagación. El efecto de la fuente de terreno (GLO-30 frente al SRTM del Site
  Planner) se mide por separado más arriba y es ≤ 0.8 dB salvo en un enlace de cumbre a cumbre.
