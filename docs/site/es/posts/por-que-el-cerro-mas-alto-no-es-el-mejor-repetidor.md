---
title: Por qué el cerro más alto no es el mejor sitio para un repetidor
description: "Comparación medida con Longley-Rice (ITM) sobre terreno Copernicus GLO-30: por qué una cumbre de 2.726 m falla y una ladera de 1.523 m entrega +40.7 dB."
---

# Por qué el cerro más alto no es el mejor sitio para un repetidor

*Un enlace con repetidor es tan fuerte como su salto más débil. En terreno real, la cumbre más alta del sector suele fallar por completo mientras una ladera 1.100 m más baja despeja ambos extremos con +41 dB.*

*Also available in [English](../../posts/why-highest-hill-is-not-best-repeater.md). Todas las cifras provienen de corridas medidas sobre Copernicus GLO-30 guardadas en [`docs/launch/runs/article-highest-hill.json`](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/article-highest-hill.json).*

---

## 1. El enlace directo que falla

Tomemos un caso real en Santiago de Chile: conectar **Providencia** (`-33.4261,-70.6106`) con **Lo Barnechea** (`-33.3497,-70.5178`) usando `meshtastic/ANZ/LONG_FAST` (921.5 MHz, 22 dBm TX, sensibilidad −131.0 dBm, antenas a 2 m):

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
```

- Distancia: **12.10 km**
- Pérdida ITM: **175.2 dB** (vs 113.4 dB en espacio libre)
- Margen: **−20.1 dB** (**unreachable**)

Hace falta un repetidor. El instinto dice: subir al cerro más alto y poner el nodo solar ahí. Midámoslo sobre el terreno real.

## 2. Cinco sitios candidatos, ordenados por el salto más débil

Corremos `ridgehop repeater` con radio de búsqueda de 10 km alrededor del punto medio y comparamos sus mejores candidatos contra el punto más alto del mismo cuadrante, contra el **Cerro Manquehue** y contra el **Cerro Calán**:

```bash
ridgehop repeater -33.4261,-70.6106 -33.3497,-70.5178 \
  --preset meshtastic/ANZ/LONG_FAST --radius 10
```

```bash
# Verificar cada salto a 2 m uniformes (como en la tabla),
# o pasar --height-b 5 / --height-a 5 para igualar el mástil de 5 m por defecto de `ridgehop repeater`:
ridgehop check -33.4261,-70.6106 <lat>,<lon> --preset meshtastic/ANZ/LONG_FAST --height-b 5
ridgehop check <lat>,<lon> -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --height-a 5
```

| Sitio candidato | Coordenadas | Altitud | Salto A → R | Salto R → B | Salto más débil | Veredicto |
|---|---|---:|---:|---:|---:|---|
| Punto más alto en radio de 10 km | `-33.47773, -70.45661` | **2.726 m** | −38.4 dB (bloqueado) | +39.5 dB (despejado) | **−38.4 dB** | **unreachable** |
| Cerro Manquehue | `-33.35060, -70.58310` | **1.595 m** | +44.4 dB (despejado) | −32.2 dB (bloqueado) | **−32.2 dB** | **unreachable** |
| Cerro Calán (cerro urbano) | `-33.39610, -70.53690` | **861 m** | +45.6 dB (despejado) | +0.9 dB (bloqueado) | **+0.9 dB** | **marginal** |
| Ridgehop puesto #4 | `-33.39349, -70.47260` | **1.523 m** | +40.7 dB (despejado) | +47.1 dB (despejado) | **+40.7 dB** | **reachable** |
| Ridgehop puesto #1 | `-33.41577, -70.48042` | **1.637 m** | +41.5 dB (despejado) | +45.1 dB (despejado) | **+41.5 dB** | **reachable** |

Lo que muestran los datos:

1. **La cumbre más alta (2.726 m) pierde por 79.9 dB** frente a un sitio 1.089 m más bajo. Un contrafuerte intermedio le tapa la vista hacia Providencia (−38.4 dB), aunque vea perfecto a Lo Barnechea (+39.5 dB).
2. **El Cerro Manquehue (1.595 m) falla al revés.** Providencia lo ve despejado (+44.4 dB), pero su propia ladera oriental bloquea Lo Barnechea (−32.2 dB).
3. **Un cerro urbano bajo (Cerro Calán, 861 m) supera a ambas cumbres por más de 33 dB** en el salto más débil (+0.9 dB frente a −32.2 y −38.4 dB), simplemente por estar mejor ubicado respecto de ambos puntos.
4. **El puesto #4 de Ridgehop (1.523 m) es 72 m más bajo que el Manquehue** y logra **+40.7 dB** en el salto más débil: **+72.9 dB** de mejora solo por elegir una ladera con vista a ambos valles.

## 3. Por qué las cumbres altas engañan

Tres factores reales castigan la regla de "subir lo más alto posible":

- **Autosombra (el hombro del cerro):** las cumbres altas suelen tener laderas anchas o contrafuertes. Un nodo en el valle cerca de la base queda bajo el ángulo muerto de la propia montaña.
- **Asimetría de dos saltos:** un repetidor depende de `min(margen_A_a_R, margen_R_a_B)`, nunca del promedio. Tener +44 dB en un lado y −32 dB en el otro sigue siendo un enlace muerto.
- **Ruido y congestión en canales compartidos (más allá del terreno):** incluso cuando un pico de 2.700 m sí ve ambos extremos, también escucha cientos de nodos de toda la cuenca. En canales LoRa compartidos (como `LONG_FAST` en Meshtastic), la altura excesiva aumenta colisiones sin mejorar el salto local.

## 4. Flujo reproducible para elegir un sitio

1. Corre `ridgehop repeater A B --preset <preset> --radius <km>` para ordenar candidatos por el **margen del salto más débil**, no por altitud.
2. Revisa los 3 a 5 mejores puestos, no solo el #1. El puesto #4 (`1.523 m`, +40.7 dB) está a 0.8 dB del #1 (`1.637 m`, +41.5 dB) y puede tener acceso o mantención mucho más simples.
3. Valida cada salto con `ridgehop check` y verifica en terreno el acceso, edificios y árboles: ITM modela terreno desnudo (Copernicus GLO-30), no azoteas ni permisos.
