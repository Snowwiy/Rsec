# Guardia y presión de memoria · Fase 03-E

**MEMORY GUARD READINESS PASS WITH CONDITIONS. HOST MEMORY OPTIMIZATION PENDING.** La fase auditó en frío las trazas del host y añadió verificación antes de CUDA, carga NF4/GGUF, LoRA, tokenización, optimizador, entrenamiento, inferencia y checkpoints del fixture. El supervisor exige autorización explícita e inicia una sola carga propia. Publica un latido de Windows para WSL2 y los puntos de asignación fallan ante datos vencidos, ausentes o insuficientes. Se mantiene la reserva absoluta de RAM y el máximo de 4 GiB o 10 % de compromiso, además del presupuesto de la siguiente asignación. Aviso a 85 % y detención tras 3 s sostenidos a 92 % si la reserva absoluta no obligó a detener antes.

Windows registra compromiso, RAM, archivo de paginación y memoria privada del lanzador cuando es accesible. WSL2 registra disponible, caché, RSS, memoria anónima y swap del worker; la telemetría GPU permanece por dispositivo. El cierre señala al grupo propio con gracia acotada y finalización forzada si sigue vivo. El muestreo no predice saltos instantáneos. Los presupuestos son estimaciones preventivas y requieren validación física.

El perfil prospectivo de 32 GiB usa pread, desactiva carga asíncrona de Transformers en el fixture, y limita tokenización y máscaras a un proceso. Se conserva la separación temporal de NF4 y GGUF, y se descartó el mapeo GGUF del probe. Precarga secuencial, pretokenización y reutilización de batches requieren comparar hashes de plantilla, tokenizer y etiquetas de pérdida antes de adoptarse. Los perfiles de 64/128 GiB siguen siendo escenarios. No se presume que resolverán el MCE. [Estabilidad](HOST_STABILITY_REPORT.md)

---

# Presión de memoria de Inkling · Fase 03-D

Windows y WSL2 siguieron usando el mismo almacenamiento, controladores y límites. El supervisor de Windows lee RAM disponible, memoria comprometida, límite, caché y el uso del archivo de paginación cuando el contador responde. WSL2 registra memoria disponible, caché, RSS del worker y swap. Los archivos de telemetría permanecen en el área privada.

## Primera carga QLoRA con mmap

| Muestra | Inicio | Detención |
|---|---:|---:|
| Windows, memoria comprometida | 24 623 MiB | 48 609 MiB |
| Windows, límite de memoria comprometida | 53 990 MiB | 53 990 MiB |
| Windows, RAM disponible | 20 610 MiB | 16 415 MiB |
| WSL2, memoria disponible | 15 110 MiB | 13 861 MiB |
| WSL2, caché | 1 275 MiB | 6 557 MiB |
| WSL2, RSS del worker | — | 4 549 MiB |

La guarda detuvo el proceso QLoRA al quedar 5 381 MiB de compromiso, después de unos 88 s. El cargador iba al 12 %. El swap WSL2 permaneció sin uso. El comportamiento se distingue de un agotamiento de RAM física del invitado. Los valores históricos de 31,4 GiB ocupados y 56,1 GiB comprometidos fueron comunicados por el propietario. La instrumentación de esta fase no capturó esos picos históricos.

La ruta Linux de Transformers 5.24.0 mapea los Safetensors al abrir los shards. La ruta Windows elige el lector posicional `pread` y documenta la reserva de copia en escritura de Windows como un riesgo de `mmap`. El entorno WSL2 identifica Linux incluso al acceder a pesos en DrvFS. Esta es una hipótesis concreta para parte de la diferencia de compromiso. WSL2, caché y buffers CUDA también contribuyen. Cargar todos los shards con `disable_mmap=True` puede materializar los pesos juntos en RAM. El ensayo alternativo aplica `pread` solo a los shards verificados, durante la llamada de carga y dentro del proceso de prueba. [Perfil y reproducción](INKLING_TRAINING_PROFILE.md)

## Lectura posicional y tokenización

`pread` cargó los 1 115 tensores en 257,5 s. Windows registró 49 000 MiB comprometidos y 13 939 MiB de RAM disponible cuando Unsloth tokenizaba ocho ejemplos con seis procesos. La guarda volvió a detener la sesión. La repetición fija explícitamente un único proceso de tokenización. La causa exacta del compromiso se infiere por etapa, ya que los contadores del host no clasifican cada reserva por driver o caché.

Con un solo proceso de tokenización y la reserva preventiva, el siguiente intento partió de 25 041 MiB comprometidos. Llegó a 48 675 de 53 990 MiB en unos 149 s y se detuvo durante la carga. El worker WSL2 tenía 1 708 MiB de RSS y el invitado aún tenía unos 13 300 MiB disponibles. El cambio del pool mitiga la reserva en la etapa posterior de tokenización. El tercer intento no alcanzó esa etapa para medir su efecto.

## Comparativa de carga GGUF

| Perfil | Pico comprometido | RAM física máxima usada | Margen mínimo de compromiso |
|---|---:|---:|---:|
| Lectura directa, 4K F16 | 48 647 MiB | 16 375 MiB | 5 343 MiB |
| Lectura mapeada, 4K Q8_0 | 57 654 MiB | 28 218 MiB | 488 MiB |

El ensayo mapeado reservó 15 395 MiB adicionales entre dos muestras consecutivas. El límite registrado subió de 53 990 a 58 142 MiB durante la carga y regresó al valor anterior tras la retirada del worker. La guarda reaccionó al cruce, pero un sondeo periódico no puede prevenir una reserva del kernel de ese tamaño. La opción experimental de mapeo se retiró del probe. La comprobación preventiva ahora exige un presupuesto de carga además de la reserva. [CodeBench](CODEBENCH_REPORT.md)

## Perfiles de memoria

| RAM del host | Presupuesto operativo |
|---|---|
| 32 GiB actuales | Una carga de pesos a la vez. Antes de iniciar, ≥10 GiB disponibles en Windows, al menos 21 GiB de presupuesto de compromiso más reserva y ≥14 GiB disponibles en WSL2 para QLoRA. Durante la corrida, ≥2 GiB disponibles en Windows y ≥4 GiB o 10 % libre de compromiso, lo que sea mayor. Detención si WSL2 baja de 512 MiB o crece su swap más de 1 GiB |
| 64 GiB hipotéticos | Mantener las guardas iniciales y caracterizar memoria real antes de repetir perfiles altos o cargas simultáneas |
| 128 GiB hipotéticos | Mantener las guardas y medir conversión por shards y uso simultáneo en pruebas dedicadas. La VRAM de cada GPU sigue siendo un límite independiente |

El supervisor envía una señal por archivo solo al proceso local supervisado. Cambios de buffers, VRAM o paginación se prueban dentro del proceso y con los límites térmicos de 80 °C de aviso y 85 °C de detención.
