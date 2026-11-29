# Monitorización térmica · Fase 03-D

Se verificaron los límites efectivos de 153 W de la RTX 3060 y 215 W de la RTX 4070. Se mantuvieron aviso a 80 °C y detención a 85 °C, pérdida de telemetría, throttling o presión de memoria. El primer intento QLoRA se detuvo por compromiso de Windows durante la carga, con telemetría GPU disponible. [Informe de memoria](MEMORY_PRESSURE_REPORT.md)

| GPU | VRAM máxima en la carga NF4 | Temperatura máxima en la carga NF4 |
|---|---:|---:|
| RTX 4070 | 9 525 MiB | 37,0 °C |
| RTX 3060 | 8 507 MiB | 41,9 °C |

Las tres corridas NF4 integraron 12,46 Wh de placa y tuvieron cero muestras de throttling. Fueron cargas y preparación de datos interrumpidas antes del optimizador. La estabilidad térmica con secuencias representativas continúa pendiente.

---

# Monitorización térmica · Fase 03-C

**POWER LIMIT VALIDATION: PASS. THERMAL STABILITY: PASS WITH CONDITIONS.** Windows y WSL2 observaron en la RTX 3060 153 W solicitados y efectivos frente a 170 W de fábrica. Los registros históricos de inferencia de la Fase 03-B midieron 187 W efectivos en la 3060. La RTX 4070 mantuvo 215 W en ambas fases. Los ajustes de 80 °C de temperatura, frecuencias de fábrica y ventiladores automáticos de la 3060 son los indicados por el propietario. La interfaz NVIDIA usada no expone el hotspot ni los tres ajustes de Afterburner en forma independiente. También devuelve `N/A` para temperatura de memoria.

| QLoRA | RTX 4070 | RTX 3060 |
|---|---:|---:|
| Fase 03-B, máximo histórico de 2 pasos con expertos | 44,4 °C | 70,8 °C |
| Fase 03-C, máximo pasos 1–5 | 37,7 °C | 46,4 °C |
| Fase 03-C, máximo sesión de recuperación hasta 50 | 41,7 °C | 54,9 °C |
| Fase 03-C, temperatura inicial / media de sesión hasta 50 | 33,4 / 35,0 °C | 40,5 / 42,9 °C |
| Potencia media / máxima de sesión hasta 50 | 56,05 / 100,68 W | 47,51 / 84,60 W |
| Energía de placa pasos 1–5 | 4,53 Wh | 3,95 Wh |
| Energía de placa recuperación hasta 50 | 7,13 Wh | 6,04 Wh |
| Utilización GPU máxima en recuperación | 81 % | 87 % |
| Ventilador máximo reportado en recuperación | 86 % | 74 % |
| Reloj SM máximo en recuperación | 2 820 MHz | 1 927 MHz |

Se tomaron 297 y 418 muestras de QLoRA, sin throttling térmico activo observado. La energía de placa se integra por trapecios y cubre también la carga, esperas y retirada del modelo. Se midieron 21,64 Wh para ambas GPU a lo largo de ambas sesiones. El sensor no mide el consumo total de la estación. El fixture anterior entrenaba atención y expertos, con 202,55 millones de parámetros LoRA. El nuevo usa solo atención con 4,37 millones. La diferencia térmica es observacional. Los datos actuales sustentan esta carga moderada y dejan pendiente un equilibrio térmico de una sesión de especialización o de juego simultáneo. [QLoRA](QLORA_VALIDATION_REPORT.md) · [Inferencia comparable](MULTI_GPU_VALIDATION.md)

## Inferencia 32K Q8_0 antes y después

| Indicador de sesión | RTX 4070, 03-B → 03-C | RTX 3060, 03-B → 03-C |
|---|---:|---:|
| Temperatura inicial | 42,6 → 36,3 °C | 54,6 → 41,4 °C |
| Temperatura media | 43,6 → 42,1 °C | 61,9 → 52,3 °C |
| Temperatura máxima | 54,8 → 52,3 °C | 79,4 → 65,3 °C |
| Límite efectivo | 215 → 215 W | 187 → 153 W |
| Potencia máxima | 111,10 → 107,47 W | 120,57 → 111,80 W |
| Energía de placa | 5,71 → 14,60 Wh | 5,86 → 14,43 Wh |
| VRAM máxima del dispositivo | 10 590 → 11 659 MiB | 9 462 → 9 559 MiB |

La sesión nueva duró 729 s y recogió 874 muestras sin throttling térmico. Añadió TTFT, cuatro tamaños de entrada, benchmarks de desarrollo y Goose avanzado. El histórico recogió 412 muestras en 341 s. La energía de sesión cubre trabajos de duración y alcance diferentes. Para la petición de 32K actual, 55 muestras cubrieron 45,03 de 45,50 s: 2,45 Wh en ambas placas, alrededor de 3,7 tokens/J, incluidos 32 640 tokens de entrada y 12 de salida. El histórico conserva energía total de sesión. La mejora de pico de 14,1 °C en la 3060 incluye la diferencia inicial de 13,2 °C y el comportamiento observado de los ventiladores; no se aisló una causa única.

La sesión de 4K F16 con la segunda captura de CodeBench tomó 374 s, con un pico de 48,6 °C en la RTX 4070 y 63,1 °C en la RTX 3060. Los picos históricos fueron 46,5 y 74,0 °C, respectivamente. Se integraron 12,93 Wh para ambas placas a lo largo de la sesión nueva. La repetición añadió carga de evaluación y recogió 448 muestras sin throttling térmico. [Resultados de inferencia](MULTI_GPU_VALIDATION.md)

---

# Monitorización térmica · v0.3.0-alpha.2

**PASS WITH CONDITIONS.** Ambas GPU se observaron durante las cargas CUDA de la fase. Los máximos fueron 54.3 °C en la 4070 y 66.8 °C en la 3060. Se observaron cero avisos a 80 °C y cero muestras de limitación térmica activa. Las ventanas de cálculo fueron breves. La estabilidad sostenida con un videojuego simultáneo queda pendiente.

El supervisor CUDA toma una muestra por segundo más la latencia de NVIDIA. Registra núcleo, utilización, frecuencia SM, VRAM, potencia, límite efectivo, ventilador, PCIe y razones térmicas cuando están disponibles. El hotspot no aparece en los campos expuestos por el runtime. La prueba de inferencia registró la misma telemetría con un intervalo objetivo de medio segundo. Los picos breves entre muestras pueden quedar fuera del registro. [Mediciones por ejecución](MULTI_GPU_BENCHMARK.md)

Se advierte a 80 °C. A 85 °C, ante throttling térmico, pérdida de sensor, fallo de proceso o límite de tiempo se detiene el proceso propio. Los registros completos permanecen en almacenamiento privado. Las pruebas moderadas no modificaron límites, frecuencias ni ventiladores.
