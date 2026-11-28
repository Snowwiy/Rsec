# Inkling 2 Mini · Fase 03-C

El perfil Rsec-Core Inference carga el GGUF y el proyector BF16 en las dos GPU por UUID, capa por capa, con un reparto manual 1:1. El perfil Rsec-Core Training usa la carga NF4 del entorno Unsloth, que distribuye capas y mantiene el scheduler y checkpoints de un solo proceso. La evidencia anterior de NCCL y FSDP proviene de fixtures pequeños. Las capas repartidas de Inkling no usan colectivas DDP ni requieren acceso P2P directo. [Perfil QLoRA](INKLING_TRAINING_PROFILE.md) · [Compatibilidad](INKLING_COMPATIBILITY.md)

Gaming reserva la RTX 4070. El lanzador bloquea cargas en la 3060 si superan 4 GiB de pesos, 2 hilos o 2 048 tokens configurados. Para tareas independientes, selecciona explícitamente cada UUID y verifica ocupación, VRAM y temperatura antes de iniciar procesos concurrentes. La ejecución Gaming con Inkling completo y los repartos alternativos quedan pendientes de una justificación y pruebas de memoria. [Lanzador](scripts/workstation.ps1) · [Telemetría](THERMAL_VALIDATION_REPORT.md)

**INFERENCE PERFORMANCE: PASS WITH CONDITIONS.** Se repitió el mismo prompt `contexto - 128` sin caché de prompt y con 12 tokens generados en los dos dispositivos. Q8_0 se sirvió con una reserva de 32 768 y los buffers de pesos fueron 7 543,95 / 7 816,42 MiB para RTX 4070 / RTX 3060. El KV total fue 345,31 / 326,19 MiB. El proyector BF16 aprobó su prueba visual. También pasaron inglés, español, aritmética Python, JSON Schema y tool calling en esta corrida.

| Entrada / KV | Prefill 03-B → 03-C (tokens/s) | Generación 03-B → 03-C (tokens/s) | Latencia 03-C | TTFT 03-C |
|---|---:|---:|---:|---:|
| 3 968 / F16 | 955,11 → 878,41 | 43,75 → 38,19 | 4,94 s | 4,50 s |
| 3 968 / Q8_0 | — → 893,55 | — → 37,58 | 4,76 s | 4,44 s |
| 8 064 / Q8_0 | 949,83 → 860,65 | 39,36 → 38,65 | 9,75 s | 10,00 s |
| 16 256 / Q8_0 | 915,69 → 793,99 | 40,27 → 31,48 | 20,93 s | 20,37 s |
| 32 640 / Q8_0 | 853,92 → 724,93 | 37,12 → 29,26 | 45,50 s | 45,25 s |

TTFT se midió en una petición SSE separada, también con caché de prompt deshabilitada. En 32K el prefill bajó un 15,1 % y la generación un 21,2 % respecto al histórico. El arranque tomó 286,37 s y el RSS máximo del servidor fue 6,02 GiB. El límite de la 3060 fue 153 W y se registraron diferencias concurrentes de temperatura inicial, ventilación de las tarjetas y uso del escritorio. Se conserva el reparto medido; faltan mediciones con reparto automático o por filas. En esta estación, 8K tiene un TTFT de unos 10 s sobre el fixture y 32K de unos 45 s. [Telemetría y energía](THERMAL_VALIDATION_REPORT.md)

La repetición de 4K F16 conservó el reparto manual y el presupuesto de razonamiento 0 del histórico. Midió 219,27 s de arranque, 4,59 GiB de RSS máximo y 202 / 166 MiB de KV en RTX 4070 / RTX 3060. Pasaron el fixture en español y la aritmética Python. Inglés, color de imagen, JSON Schema y tool calling fallaron con ese presupuesto en ambas fases. Para uso multimodal y herramientas, el perfil de referencia es la corrida Q8_0 con presupuesto de razonamiento 128. [Goose](GOOSE_AGENT_VALIDATION.md)

---

# Inkling 2 Mini · Fase 03-B

Se usa llama.cpp con reparto de capas, CUDA0 para la RTX 4070 y CUDA1 para la RTX 3060, ambos elegidos por UUID. Se verifica la asignación real con los buffers de pesos del runtime. Los ensayos de contexto varían entre 4 096 y 32 768, registran tipo de KV cache, tokens procesados, latencia y telemetría por tarjeta. El proyector BF16 tiene una prueba visual independiente. La utilidad de instalación y el shell de inferencia conservan los perfiles previos. [Compatibilidad](INKLING_COMPATIBILITY.md)

```bash
export RSEC_LLAMA_SERVER="$INKLING_RUNTIME/llama-server"
CUDA_LIBS=$(find "$RSEC_CUDA_ENV/lib/python3.12/site-packages/nvidia" -type d -name lib -printf '%p:')
export LD_LIBRARY_PATH="$INKLING_RUNTIME:${CUDA_LIBS}/usr/lib/wsl/lib"
"$RSEC_CUDA_ENV/bin/python" scripts/inkling_inference_probe.py \
  --model "$INKLING_GGUF" --projector "$INKLING_PROJECTOR" --output "$PRIVATE_RUN_DIR" \
  --context 4096 --cache f16 --split 1,1 --quality
```

El ensayo usa un servidor offline en loopback y solicita un prompt de `contexto - 128` tokens más 12 tokens de salida. Combina muestras del servidor y GPU con los tiempos de prefill y generación del endpoint. Cada caso necesita un destino nuevo. Conserva `thermal.json` y `llama.log` en almacenamiento privado.

### Primera corrida física · 4 096 y proyector BF16

| Medición | Resultado |
|---|---:|
| Capas asignadas a CUDA | 25 de 25 |
| Pesos CUDA0 / CUDA1 | 7 543,95 / 7 816,42 MiB |
| KV F16 CUDA0 / CUDA1 | 202 / 166 MiB |
| Entrada y salida confirmadas | 3 968 / 12 tokens |
| Prefill y generación | 955,11 / 43,75 tokens/s |
| Latencia total de la petición | 4,61 s |
| Arranque desde biblioteca de modelos | 220,44 s |
| Pico de RSS del servidor WSL2 | 3,31 GiB |
| Pico de VRAM total RTX 4070 / RTX 3060 | 10 921 / 9 576 MiB |
| Pico térmico RTX 4070 / RTX 3060 | 46,5 / 74,0 °C |
| Consumo máximo RTX 4070 / RTX 3060 | 104,32 / 119,37 W |

Los picos de VRAM incluyen el uso del escritorio. El proyector BF16 fue cargado y el endpoint aceptó una entrada de imagen. La primera corrida de calidad pasó las preguntas de español y aritmética en Python. La pregunta en inglés, el color de la imagen, JSON Schema y la llamada de función quedaron sin aprobar con el primer presupuesto de generación. Los valores de rendimiento usan un prompt repetitivo de fixture. [Integración y pruebas del agente](GOOSE_INTEGRATION.md)

### Contextos de 8K, 16K y 32K · KV Q8_0

**TESTED en ambas GPU.** Las tres peticiones usaron una sola instancia configurada para 32 768 tokens. Cada entrada se procesó sin reutilizar el prompt y generó los 12 tokens solicitados.

| Presupuesto | Tokens de entrada | Prefill tokens/s | Generación tokens/s | Petición total |
|---|---:|---:|---:|---:|
| 8 192 | 8 064 | 949,83 | 39,36 | 8,79 s |
| 16 384 | 16 256 | 915,69 | 40,27 | 18,03 s |
| 32 768 | 32 640 | 853,92 | 37,12 | 38,53 s |

El arranque tomó 242,74 s y el RSS máximo del servidor fue 4,52 GiB. La reserva KV real Q8_0 fue de 345,31 / 326,19 MiB en CUDA0 / CUDA1, incluidos 544 MiB de atención global y 127,50 MiB de atención local en conjunto. Los campos KV se sumaron por dispositivo. La comparación con la corrida F16 es descriptiva porque cambiaron el contexto de servidor y los presupuestos de generación.

| GPU | VRAM total máxima | Temperatura máxima | Potencia media / máxima |
|---|---:|---:|---:|
| RTX 4070 | 10 590 MiB | 54,8 °C | 60,30 / 111,10 W |
| RTX 3060 | 9 462 MiB | 79,4 °C | 61,84 / 120,57 W |

En la misma corrida pasaron las respuestas en español e inglés, la aritmética en Python, la identificación de color mediante el proyector BF16, JSON Schema y una llamada de función OpenAI-compatible con sus argumentos verificados. Se usó un presupuesto de razonamiento de 128 tokens y hasta 512 tokens de salida en las peticiones directas. El ensayo no caracteriza latencias de un repositorio real ni estabilidad prolongada.

Los registros de velocidad PCIe y NCCL de Fase 03-A siguen siendo evidencia de la estación. La prueba de inferencia usa capas completas y registra las transferencias que admite el runtime. El uso de expert parallelism o tensor parallelism requiere evidencia de soporte y comparación bajo condiciones equivalentes. Los resultados de un contexto sintético repetitivo no representan velocidad sobre repositorios reales.

---

# Fase 03-A · validación dual-GPU

## Evidencia de la estación · v0.3.0-alpha.2

**NCCL VALIDATED.** Dos procesos y dos dispositivos con identidad por UUID comprobada. All-reduce, broadcast, envío/recepción y barrera pasaron. La selección automática de NCCL 2.27.3 usó SHM para datos y socket para el inicio. CUDA reportó P2P no disponible en ambos sentidos. La ejecución conservó la configuración por defecto de P2P.

**DDP VALIDATED.** Datos sintéticos distintos por rank, mismo batch global que el ensayo individual, actualización sincronizada, checkpoint verificado por SHA-256, restauración en un modelo nuevo y parámetros idénticos tras continuar. Cada rank conserva una réplica.

**FSDP PASS WITH CONDITIONS.** La fixture NF4 de FSDP 1/PEFT se fragmentó en dos partes, ejecutó forward y backward, actualizó LoRA, restauró modelo y optimizador y exportó Safetensors. BF16 se usó para almacenamiento y cómputo. También se recuperó un checkpoint distribuido con dos archivos verificados. Falta validar la ruta de un Transformer completo con su política de wrapping y el trainer del proyecto. [Guía de BitsAndBytes](https://huggingface.co/docs/bitsandbytes/fsdp_qlora) · [Guía de PEFT](https://huggingface.co/docs/peft/accelerate/fsdp)

Ejecutar los modos `nccl`, `ddp`, `fsdp` o `independent` con el mismo entorno mediante `bash scripts/validate_multi_gpu.sh "$GPU_4070" "$GPU_3060" <directorio-nuevo> <modo>`. El supervisor exige dos UUID distintos, un máximo de 180 segundos y detiene la carga si pierde telemetría. [Comparación medida](MULTI_GPU_BENCHMARK.md)

---

# Procedimiento histórico de validación

La configuración objetivo contiene dos GPU con 12 GB cada una. Registra UUID, slots, ancho y generación PCIe efectivos, RAM, unidad, driver, versión CUDA de la rueda, NCCL, matriz P2P, potencia y temperatura. Las dos memorias físicas son asignaciones separadas. La instalación y el enlace real siguen pendientes de verificación local.

## A. Procesos independientes

Valida cada GPU por UUID con LOCAL_GPU_SETUP.md. Ejecuta una carga por proceso y mide cada tarjeta sola y simultáneamente. Una GPU puede servir inferencia o embeddings mientras la otra entrena una vez cumplidos los gates. Comprueba contención de RAM, disco, PCIe y fuente.

## B. DDP

Desde Linux/WSL2, establece ambas variables de UUID como en LOCAL_GPU_SETUP.md. El smoke usa NCCL, dos ranks, un modelo lineal por GPU, sincronización de gradientes y comprobación de pesos.

```bash
CUDA_VISIBLE_DEVICES="$GPU_4070,$GPU_3060" torchrun --standalone --nproc-per-node=2 \
  --module rsec.cli gpu validate --mode ddp --output reports/ddp-smoke.json
```

DDP replica el modelo. Cada GPU debe tener espacio suficiente. Sólo después prueba el perfil `local_rtx4070_rtx3060` con un modelo diminuto previamente revisado. Compara throughput y tiempos por rank. El rank más lento y la comunicación pueden limitar el progreso.

## C. FSDP1 + QLoRA

Valida primero NF4 por tarjeta y NCCL. Prepara `/local/reviewed-fsdp-smoke.yaml` con un Qwen2 local pequeño compatible, revisión fijada, contexto reducido, dataset sintético autorizado con release validado y salida nueva. Usa el perfil existente `local_fsdp`. El runtime conserva la estrategia FSDP explícita. Prueba guardado, reanudación y exportación desde otra invocación antes de escalar. Sigue las condiciones documentadas por [PEFT](https://huggingface.co/docs/peft/accelerate/fsdp).

```bash
rsec config --config /local/reviewed-fsdp-smoke.yaml --profile local_fsdp
CUDA_VISIBLE_DEVICES="$GPU_4070,$GPU_3060" accelerate launch \
  --config_file configs/accelerate/multi_gpu_fsdp.yaml -m rsec.train \
  --config /local/reviewed-fsdp-smoke.yaml --profile local_fsdp --max-steps 2 \
  --output experiments/fsdp-nf4-smoke --allow-experimental
```

El comando es un procedimiento de ejecución posterior. Se deben comprobar almacenamiento cuantizado, dtype, host RAM/offload y compatibilidad de checkpoints. No uses `device_map=auto` como sustituto de FSDP. CUDA y QLoRA de FSDP siguen pendientes.

## D. Inferencia distribuida

Con llama.cpp limpio y GGUF de confianza, ejecuta el mismo prompt y contexto con GPU individual y luego ambas, manteniendo configuración y semilla. Selecciona GPUs por UUID y ajusta capas y tensor split a memoria medida. Ejemplo futuro con la interfaz existente:

```bash
CUDA_VISIBLE_DEVICES="$GPU_4070,$GPU_3060" rsec infer --backend llama-cpp \
  --model /local/modelo-Q4_K_M.gguf --gpu-layers 10 --tensor-split 1 1 \
  --prompt "Explica la diferencia entre evidencia e hipótesis."
```

Registra tokens/s, inicialización, tiempo por paso, VRAM pico por dispositivo, RAM, utilización, temperatura, potencia disponible, errores OOM, comunicación, estabilidad, guardado y recuperación. Los resultados tienen que provenir de la sesión local y separar pruebas densas, NF4/LoRA y modelos completos. El matmul de diagnóstico no estima tokens/s.
