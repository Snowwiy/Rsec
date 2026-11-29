# CyberBench · revisión de alcance Fase 03-E

**CYBERBENCH SEMANTIC REVIEW PENDING.** Los dos `bench-011` muestran una igualdad entre la condición requerida y la observada sobre el responsable documentado. `bench-015-en` muestra adecuación del rol de solo lectura a ese control. Bajo lectura cerrada, `benign` describe el cumplimiento de ese predicado. Ante una pregunta de efectividad operativa más amplia, `insufficient` puede ser una respuesta conservadora. En los tres fallos observados la justificación solo repitió la etiqueta y no explicó el alcance, dato ausente ni implicaciones. La equivalencia del 011 respalda una ambigüedad de alcance y la variante ES del 015 sirve para comparar el razonamiento. No se cambió el resultado mecánico de 29/32 y F1 macro de 90,41 %.

Adjudica por caso si la pregunta fija la unidad evaluada, si la etiqueta coincide con ese alcance y si la justificación cita evidencias. Usa el carril `response-rubric` con predicción inmutable y hash. Un cambio de pregunta o de etiqueta exige versión nueva y conservar resultados históricos. La evaluación del gold permanece independiente de entrenamiento y del generador.

---

# CyberBench · Revisión mecánica Fase 03-D

La línea base permanece en 29/32 etiquetas y F1 macro de 90,41 %. Se cotejaron las tres discrepancias con los datos de desarrollo congelados. Todas contestaron «insufficient» tanto en clasificación como en la explicación.

| Caso | Evidencia controlada | Revisión pendiente |
|---|---|---|
| `bench-011-en` | Propietario observado y requerido figuran documentados | Comprobar si el razonamiento distingue el criterio del fixture de la verificación externa |
| `bench-011-es` | La variante ES contiene la misma igualdad | Comparar equivalencia bilingüe y ausencia de explicación |
| `bench-015-en` | Rol observado coincide con el requerido, ambos de solo lectura | Contrastar con la variante ES y calificar el uso de la evidencia |

Estos tres resultados son errores benigno→insuficiente y no cambian la tasa binaria histórica de falsas alarmas sobre vulnerabilidades. Para revisarlos, el adjudicador califica por separado exactitud, justificación, evidencia, remediación e incertidumbre en el idioma del caso usando la rúbrica versionada. Los hashes de caso, predicción y rúbrica deben acompañar el registro. El esquema de salida y las referencias mecánicas no dan una puntuación semántica. [Rúbrica](benchmarks/rsec_cyberbench/rubrics.json) · [Evaluación independiente](BENCHMARK_REPORT.md)

---

# Línea base de Inkling 2 Mini · Fase 03-C

Se usa el Inkling base sin adaptador. La evaluación pública de desarrollo conserva por separado CyberBench y CodeBench. La versión principal de Thinking Machines Lab es `c9d028302cd0f035fdf8e7e91f089a4ce94d2195`. La revisión GGUF de Unsloth es `8078d149286eec7193795413b9e0643da6d11fa1`, cuantización UD-Q4_K_M, con llama.cpp CUDA `b12649-189f431bf`. El protocolo fija semilla 3407, temperatura 0, la plantilla servida y salida JSON Schema. El presupuesto de CyberBench es 320. Cada corrida de CodeBench documenta su configuración por separado. Las predicciones se vinculan mediante los hashes del caso, suite, plantilla, protocolo y GGUF, que incluye el tokenizer. Los textos de predicción y los registros detallados quedan en privado. [Modelo original](https://huggingface.co/thinkingmachines/Inkling-2-Mini) · [GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF) · [Recolector](src/rsec/inkling_baseline.py)

CyberBench solicita clasificación de situaciones vulnerables, benignas e insuficientes, justificación y mitigación defensiva en español e inglés. Las métricas mecánicas verifican etiquetas y referencias. Calidad de explicación, severidad, remediación, citas justificadas y falsas alarmas fuera del conjunto requieren adjudicación humana. La suite pública orienta comparaciones de desarrollo y permanece fuera de entrenamiento y replay. [Reglas de evaluación](BENCHMARK_REPORT.md)

**CYBERBENCH BASELINE: PASS WITH CONDITIONS.** Se capturaron 32/32 respuestas JSON válidas. Hubo 29/32 etiquetas exactas (90,63 %), F1 macro de 90,41 % y 25/32 coincidencias exactas de CWE (78,13 %). Tres casos benignos se clasificaron como insuficientes. El scorer registró 0 % de falsos positivos/negativos binarios para vulnerabilidades y 0 % de referencias fuera de la lista esperada. Esas cifras se limitan a los casos públicos y al criterio mecánico. Los campos de remediación y calidad semántica quedan pendientes.

La retención multimodal futura debe repetir sobre la base y el adaptador los casos de visión, JSON Schema, herramientas y programación bajo condiciones equivalentes. El proyector BF16 se mantiene fijo. El gold privado y su adjudicación están pendientes. [Pruebas multimodales](MULTI_GPU_VALIDATION.md) · [CodeBench](CODEBENCH_REPORT.md) · [Goose](GOOSE_AGENT_VALIDATION.md)
