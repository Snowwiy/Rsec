# Perfil técnico · Fase 03-E

**VALIDACIÓN FÍSICA SUSPENDIDA por el propietario.** El máximo CUDA comprobado sigue siendo 33 tokens en 03-C. Conserva NF4, doble cuantización, LoRA de atención rank 8, microbatch 1, acumulación 1, atención eager y heurísticas MoE. El siguiente perfil, sin validar físicamente, usa pread, carga secuencial y un solo proceso para tokenización y máscaras. Usa el lanzador de Windows con `--authorize-physical` únicamente tras recibir autorización. El guardia transmite el marcador y latido al worker por WSLENV.

Una vez autorizado, registra WHEA de reposo, confirma límites y recursos y realiza una carga inicial controlada. Mide 128, 256 y 512 efectivos con un único modelo cargado y contabiliza labels sin máscara. 1 024 y 2 048 dependen de memoria y estabilidad verificadas en la banda anterior. Aplica 80/85 °C y detención por inestabilidad, falta de telemetría o compromiso proyectado. [Estabilidad](HOST_STABILITY_REPORT.md) · [Guardia](MEMORY_PRESSURE_REPORT.md)

---

# Perfil técnico de Inkling 2 Mini · Fase 03-D

El ensayo de longitudes usa el checkpoint local NF4 y la configuración conservadora de atención rank 8, batch 1, acumulación 1, atención eager y heurísticas MoE. Genera dos conversaciones de aritmética por banda, EN y ES, con preguntas y respuestas extensas de forma controlada. Tokeniza con la plantilla nativa y verifica los tokens de entrada y las etiquetas de pérdida ya en cada microbatch. Los hitos guardan checkpoint y comprueban el margen antes de subir de 128 a 256, 512 o 1 024. 2 048 se reserva a un ensayo posterior con margen medido. La acumulación 2 agrupa dos microbatches de la misma banda y requiere su propia medición para una comparación.

En Windows, ejecuta mediante `scripts/inkling_host_guard.py` y el supervisor WSL2. Selecciona primero el dispositivo con el margen mayor. La prueba de esta estación colocó la RTX 3060 como CUDA0 y la RTX 4070 como CUDA1 para distribuir la carga. El lector alternativo `--pread` se aplica solo a los shards verificados durante la carga.

La comprobación CPU con el tokenizer local obtuvo 115/116, 250/251, 505/506, 1 015/1 016 y 2 035/2 036 tokens, respectivamente. La capacidad CUDA y los tokens objetivo se comprueban en el microbatch. La tokenización del fixture usa un solo proceso para evitar el incremento de compromiso observado al abrir el pool de trabajadores con el modelo cargado.

```bash
python -m rsec.cli inkling "$INKLING_NF4_DIR" \
  --uuid "$RTX3060_UUID" --uuid "$RTX4070_UUID" \
  --attention-only --representative 128 256 512 1024 --pread \
  --smoke-output "$PRIVATE_RUN"
```

Para un piloto real, conéctalo primero a una release autorizada y firmada con train/eval/test y replay separados. Congela la evaluación independiente. Mide por separado mezcla de ejemplos y de tokens objetivo. Mezcla inicial experimental 45 % defensa, 30 % programación, 15 % ingeniería/DevSecOps, 10 % razonamiento. Replica las condiciones del perfil físico que pasó. El lote inicial de 16 sirve para ensayar el flujo de release. [Guardas del host](MEMORY_PRESSURE_REPORT.md) · [Estado del piloto](TRAINING_READINESS.md)

---

# Perfil técnico de Inkling 2 Mini · Fase 03-C

El checkpoint NF4 con doble cuantización carga por capas en dos dispositivos CUDA mediante un solo proceso de Unsloth. Usa el entorno aislado existente, la revisión `22035f8bf3fd71a588d78591f8b3ec45c0994524` y dos ejemplos sintéticos bilingües de aritmética. El perfil conservador usa LoRA solo en atención. Midió 4 374 528 parámetros entrenables y conservó la precisión original de los gates. [Compatibilidad](INKLING_COMPATIBILITY.md)

| Ajuste | Perfil conservador |
|---|---|
| CUDA | RTX 4070 y RTX 3060, seleccionadas mediante sus UUID locales |
| Cómputo | BF16 disponible en ambas GPU. Aritmética de atención eager y heurísticas MoE |
| Longitud configurada | 512 tokens, con las longitudes efectivas registradas por separado |
| LoRA | Rank 8, alpha 8, dropout 0, solo atención |
| Batch y acumulación | 1 / 1 |
| Optimizador | `adamw_8bit`, tasa base `2e-4`, semilla 3407 |
| Scheduler | Lineal, con 5 pasos iniciales de calentamiento observados, horizonte 50 |
| Preparación de datos | Máscara en las respuestas, sin packing. Dos entradas de 29 y 33 tokens válidos |
| Activaciones | Gradient checkpointing mediante Unsloth |
| Progresión | 5, 10, 25 y 50. Condición de avance de 75 °C en cada hito |

## Ejecución y recuperación

Usa el Python del entorno Inkling y las variables locales que contienen las dos GPU y el directorio de pesos. Define `FIRST_RUN` y `RESUME_RUN` como destinos privados nuevos. Los parámetros de la recuperación deben coincidir con el manifiesto del checkpoint, incluido el horizonte del scheduler.

```bash
"$RSEC_INKLING_ENV/bin/python" -m rsec.cli inkling "$INKLING_NF4_DIR" \
  --uuid "$RTX4070_UUID" --uuid "$RTX3060_UUID" --attention-only \
  --stages 5 10 25 50 --stop-after 5 --smoke-output "$FIRST_RUN"

"$RSEC_INKLING_ENV/bin/python" -m rsec.cli inkling "$INKLING_NF4_DIR" \
  --uuid "$RTX4070_UUID" --uuid "$RTX3060_UUID" --attention-only \
  --stages 5 10 25 50 --smoke-output "$RESUME_RUN" \
  --resume "$FIRST_RUN/fixture/trainer/checkpoint-5"
```

Antes del arranque se revisan las cargas activas de ambas GPU. El supervisor avisa a 80 °C y detiene el proceso propio a 85 °C, ante pérdida de telemetría o throttling. Los checkpoints contienen Safetensors, el estado del optimizador, scheduler, RNG y Trainer. Los hashes del manifiesto detectan cambios. La recuperación acepta exclusivamente checkpoints locales de confianza creados para este fixture. Conserva los checkpoints, logs y UUID en el área privada.

La ruta valida el mecanismo para este hardware y esta carga sintética. Los escenarios de 1K–4K, rank 16 y una corrida de 100 pasos tienen criterios de memoria y temperatura propios. La especialización depende de una release autorizada, revisiones humanas, evaluación de base y gold independiente. [QLoRA](QLORA_VALIDATION_REPORT.md) · [Preparación del entrenamiento](TRAINING_READINESS.md)
