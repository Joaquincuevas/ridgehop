---
title: Mitos del alcance LoRa frente al terreno
description: Cuatro mitos habituales de LoRa y Meshtastic puestos a prueba con corridas medidas Longley-Rice (ITM) sobre terreno Copernicus GLO-30.
---

# Mitos del alcance LoRa frente al terreno

*Las fichas técnicas prometen un solo número ("¡15 km!"). Los foros sugieren subir la potencia a 1 W, cambiar a `LONG_SLOW` o instalar antenas de 9 dBi. Esto es lo que pasa cuando pruebas las cuatro afirmaciones contra terreno real de 30 m.*

*Also available in [English](../../posts/lora-range-myths-vs-terrain.md). Todas las cifras salen de corridas medidas sobre Copernicus GLO-30 guardadas en [`docs/launch/runs/article-lora-range-myths.json`](https://github.com/Joaquincuevas/ridgehop/blob/main/docs/launch/runs/article-lora-range-myths.json).*

---

## Mito 1: "LoRa alcanza 15–20 km"

El alcance no es una propiedad de la radio; es una propiedad del **despeje del terreno**. Compara tres enlaces reales con el mismo módem `LONG_FAST` (22 dBm TX, sensibilidad −131.0 dBm, antenas de 2 dBi):

```bash
# 9.5 km de cerro a cerro (Santiago)
ridgehop check -33.4253,-70.6331 -33.3961,-70.5369 --preset meshtastic/ANZ/LONG_FAST

# 12.1 km cruzando un cordón de 157 m (Santiago)
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST

# 253.6 km récord documentado de Meshtastic (Hailstone Butte, AB -> West Butte, MT)
ridgehop check 50.1986,-114.4575 48.9316,-111.5325 --preset meshtastic/US/LONG_FAST
```

| Enlace | Distancia | Espacio libre | Pérdida ITM | Margen | Veredicto |
|---|---:|---:|---:|---:|---|
| San Cristóbal → Cerro Calán | 9.50 km | 111.3 dB | 111.3 dB | +43.7 dB | **reachable** |
| Providencia → Lo Barnechea | 12.10 km | 113.4 dB | 175.2 dB | −20.1 dB | **unreachable** |
| Hailstone Butte → West Butte | 253.64 km | 139.8 dB | 154.5 dB | +0.6 dB | **marginal** |

El récord de 253.6 km entre cumbres tiene **20.7 dB menos de pérdida** que el enlace urbano de 12.1 km — a **21 veces la distancia** — simplemente porque despeja el terreno.

## Mito 2: "Sube la potencia a 1 W (30 dBm)"

En el enlace bloqueado de 12.1 km (Providencia → Lo Barnechea), barremos potencia TX de 14 dBm (25 mW) a 22 dBm (158 mW) y 30 dBm (1.000 mW, 6.3× más potencia que ANZ por defecto):

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --power 14
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --power 22
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --power 30
```

| Potencia TX | Watts | Pérdida ITM | Margen | Veredicto |
|---:|---:|---:|---:|---|
| 14 dBm | 0.025 W | 175.2 dB | −28.1 dB | **unreachable** |
| 22 dBm | 0.158 W | 175.2 dB | −20.1 dB | **unreachable** |
| 30 dBm | 1.000 W | 175.2 dB | −12.1 dB | **unreachable** |

Subir de 158 mW a 1 W aporta **+8.0 dB**. El cordón de 157 m agrega **+61.8 dB** de pérdida por terreno. Además, amplificar consume más batería y solo ayuda en una dirección salvo que ambos extremos suban potencia.

## Mito 3: "Cambia a LONG_SLOW para atravesar cerros"

Factores de dispersión más lentos bajan la sensibilidad del receptor y ayudan mucho en enlaces **marginales** con línea de vista, pero veamos los cuatro presets sobre el mismo tramo bloqueado de 12.1 km:

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/SHORT_TURBO
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/SHORT_FAST
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_SLOW
```

| Preset | Sensibilidad | Margen | Veredicto |
|---|---:|---:|---|
| `SHORT_TURBO` | −118.0 dBm | −33.1 dB | **unreachable** |
| `SHORT_FAST` | −121.0 dBm | −30.1 dB | **unreachable** |
| `LONG_FAST` | −131.0 dBm | −20.1 dB | **unreachable** |
| `LONG_SLOW` | −136.5 dBm | −14.6 dB | **unreachable** |

Pasar de `LONG_FAST` a `LONG_SLOW` gana **+5.5 dB** de sensibilidad a costa de mucho más tiempo al aire (y menor capacidad de red), pero sigue faltando 14.6 dB para cruzar el cordón.

## Mito 4: "Pon antenas de 9 dBi en ambos extremos"

Cambiar las antenas de serie de 2 dBi por colineales de 6 dBi o 9 dBi en ambos lados suma dB reales, pero sigue perdiendo contra la roca:

```bash
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --gain-a 6 --gain-b 6
ridgehop check -33.4261,-70.6106 -33.3497,-70.5178 --preset meshtastic/ANZ/LONG_FAST --gain-a 9 --gain-b 9
```

| Antenas (ambos extremos) | Ganancia extra | Margen | Veredicto |
|---|---:|---:|---|
| 2 dBi + 2 dBi | 0 dB | −20.1 dB | **unreachable** |
| 6 dBi + 6 dBi | +8 dB | −12.1 dB | **unreachable** |
| 9 dBi + 9 dBi | +14 dB | −6.1 dB | **unreachable** |

En terreno real, además, las omnidireccionales de 9 dBi estrechan el lóbulo vertical, de modo que un enlace con mucha diferencia de altura entre cerro y valle puede empeorar si el haz pasa por encima.

## Conclusión

Antes de gastar en amplificadores de 1 W, antenas de 9 dBi o presets más lentos, revisa primero el perfil de terreno. En un tramo bloqueado, **+8 dB de hardware no borran 60 dB de roca**; en cambio, mover un extremo o sumar un repetidor bien ubicado cambia la pérdida en más de 60 dB con antenas comunes de 2 dBi.
