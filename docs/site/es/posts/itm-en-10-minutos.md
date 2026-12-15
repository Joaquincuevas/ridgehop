---
title: "ITM en 10 minutos"
description: "Cómo el Irregular Terrain Model (Longley-Rice) convierte un perfil de elevación en pérdida y margen, con corridas reproducibles en ridgehop."
---

# ITM en 10 minutos

*Diciembre 2026 · Joaquín Cuevas · [English](../../posts/itm-in-10-minutes.md)*

La pérdida en espacio libre dice cuánta señal se pierde en el vacío. Sobre terreno real, un solo cerro puede sumar más
pérdida que 100 km de distancia. El **Irregular Terrain Model (ITM)**, también llamado **Longley-Rice**, es el modelo
estándar de NTIA/ITS para predecir pérdida dependiente del terreno entre 20 MHz y 20 GHz.

Cada número de esta guía sale de una corrida medida de `ridgehop` sobre Copernicus GLO-30 (30 m), guardada en
[`docs/launch/runs/article-itm-10-minutes.json`](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/article-itm-10-minutes.json).

## 1. Qué recibe ITM como entrada

ITM necesita dos cosas:

1. **Un perfil de elevación** muestreado sobre el círculo máximo entre A y B (ridgehop muestrea Copernicus GLO-30 cada
   ~30 m con interpolación bilineal).
2. **Parámetros de radio y ambiente:** frecuencia (MHz), alturas de antena sobre el suelo (m), polarización, constantes
   del suelo, refractividad superficial (`N0 = 301`), clima y confiabilidad (`time = 90%`, `situation = 50%`, igual que
   SPLAT! y el Meshtastic Site Planner).

Con ese perfil, ITM calcula la curvatura efectiva de la Tierra (k = 4/3), los horizontes de radio, la irregularidad
del terreno Δh y el mecanismo dominante: línea de vista, difracción o dispersión troposférica.

## 2. Tres enlaces reales, tres pérdidas muy distintas

Corre estos tres comandos entre Santiago y Valparaíso con `meshtastic/ANZ/LONG_FAST` (921.5 MHz, 22 dBm TX,
sensibilidad −131.0 dBm, antenas a 2 m):

```bash
# Línea de vista despejada entre dos cerros
ridgehop check -33.4253,-70.6331 -33.3961,-70.5369 --preset meshtastic/ANZ/LONG_FAST

# Tramo urbano bloqueado por un cordón de 157 m
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST

# 102 km cruzando la Cordillera de la Costa
ridgehop check -33.4253,-70.6331 -33.0425,-71.6278 --preset meshtastic/ANZ/LONG_FAST
```

| Enlace | Distancia | Espacio libre | Pérdida ITM | Exceso por terreno | Margen | Veredicto |
|---|---:|---:|---:|---:|---:|---|
| San Cristóbal → Cerro Calán | 9.50 km | 111.3 dB | 111.3 dB | 0.0 dB | +43.7 dB | **reachable** |
| Providencia → Lo Barnechea | 12.10 km | 113.4 dB | 175.2 dB | +61.8 dB | −20.1 dB | **unreachable** |
| Santiago → Valparaíso | 101.84 km | 131.9 dB | 213.1 dB | +81.2 dB | −58.1 dB | **unreachable** |

Entre las dos primeras filas hay solo 2.6 km de diferencia, pero **61.8 dB** de pérdida extra porque un cordón sobresale
157 m sobre la línea de vista a los 8.95 km. Un detalle sutil de ITM: en Providencia → Lo Barnechea reporta modo
`line of sight` porque la suma de horizontes de radio supera la distancia, aunque geométricamente esté bloqueado. Revisa
siempre el margen y la lista de obstrucciones.

## 3. Cómo pasa ITM a un veredicto

ITM devuelve la **pérdida de trayectoria** `L_ITM` en dB. El presupuesto del enlace es una suma directa:

```text
P_rx   = P_tx + G_a + G_b - L_cable - L_ITM
margen = P_rx - S_rx
```

En `meshtastic/ANZ/LONG_FAST`, `P_tx = 22 dBm`, `G_a = G_b = 2 dBi`, `L_cable = 2 dB` y `S_rx = -131.0 dBm`, lo que da
**155.0 dB** de presupuesto. Restas 111.3 dB y quedan +43.7 dB; restas 175.2 dB y quedas en −20.1 dB.

## 4. La frecuencia pesa más sobre cerros que en espacio libre

En el mismo tramo bloqueado de 12.10 km (misma potencia de 22 dBm y misma sensibilidad de −131.0 dBm), cambiando solo la
frecuencia:

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --freq 433.92
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --freq 2441.75
```

| Frecuencia | Espacio libre | Pérdida ITM | Exceso por terreno | Margen |
|---|---:|---:|---:|---:|
| 433.92 MHz | 106.9 dB | 162.0 dB | +55.1 dB | −6.9 dB |
| 921.50 MHz | 113.4 dB | 175.2 dB | +61.8 dB | −20.1 dB |
| 2441.75 MHz | 121.9 dB | 192.0 dB | +70.1 dB | −37.0 dB |

Bajar de 921.5 MHz a 433.9 MHz ahorra 6.5 dB en espacio libre y **6.7 dB adicionales** en difracción sobre el cordón
(+13.2 dB en total). Subir a 2.4 GHz cuesta 16.9 dB más: las longitudes de onda mayores difractan mejor.

## 5. Qué arregla — y qué no arregla — un mástil más alto

En el mismo tramo de 12.10 km a 921.5 MHz, subiendo ambas antenas de 2 m a 10 m y 30 m:

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --height-a 10 --height-b 10
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --height-a 30 --height-b 30
```

| Altura de ambas antenas | Pérdida ITM | Margen | Veredicto |
|---|---:|---:|---|
| 2 m | 175.2 dB | −20.1 dB | unreachable |
| 10 m | 169.4 dB | −14.3 dB | unreachable |
| 30 m | 166.2 dB | −11.1 dB | unreachable |

Subir a 10 m recupera **+5.8 dB** y 30 m suma **+3.2 dB**, pero ninguno supera un cerro de 157 m. Cuando el terreno
bloquea por decenas de metros, un repetidor en un filo rinde mucho más que un mástil más alto.

## 6. Qué no modela ITM

- **Modelo de superficie sin clutter:** Copernicus GLO-30 es un DSM de 30 m. ITM no agrega pérdida separada por follaje,
  muros interiores ni ruido RF local.
- **Precisión de coordenadas:** con antenas bajas, correrse 50 m de una cumbre puede cambiar la pérdida en decenas de dB
  ([docs/accuracy.md](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/accuracy.md)).
- **Umbrales:** el umbral de 10 dB para `reachable` es una regla práctica, no una calibración de campo. Confirma los
  enlaces marginales con una prueba real.
