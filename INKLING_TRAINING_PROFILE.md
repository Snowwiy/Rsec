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
