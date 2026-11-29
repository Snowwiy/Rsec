# CodeBench · Fase 03-E

**CODEBENCH COMPLETION PENDING.** Se añadió un carril optativo `--baseline-track code --baseline-only --budgeted-code --baseline-max-tokens 2048`. Calcula el prompt con la plantilla del servidor y su tokenizer, reserva 128 tokens, rechaza ventanas que dejan menos de 512 y conserva una solicitud por caso. Registra prompt, presupuesto asignado, stop nativo y salida cruda. Una finalización por longitud sigue separada de la compilación y de la corrección funcional. El protocolo nuevo pasó mocks y queda sin validar físicamente. [API llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md#post-apply-template-apply-chat-template-to-a-conversation)

La referencia histórica se conserva: 4/8 completos, 4 truncados, pass@1 50 % global y 100 % condicionado; ninguna puntuación nueva. Los ejercicios y su evaluación aislada siguen vigentes. El reintento requiere autorización y guardia. [Baseline](BASELINE_EVALUATION.md)

---

# Rsec-CodeBench · Fase 03-D

El diagnóstico vincula las terminaciones originales a cada predicción. Distingue truncamiento, formato inválido, error de compilación aislada y fallo funcional. El denominador del pass@1 global es de ocho casos Python. El pass@1 condicionado cuenta solo respuestas completas con código. Los casos, referencias y pruebas se conservaron.

Al reproducir la captura de Fase 03-C en Bubblewrap, se confirmaron 4 truncamientos, 4 respuestas completas, 0 errores de compilación, 0 fallos funcionales, pass@1 global de 50 % y pass@1 condicionado de 100 %. La primera captura nueva con F16 y presupuesto 1 024 se interrumpió por compromiso de Windows antes de guardar una suite completa.

La alternativa mapeada con KV Q8_0 se detuvo durante la carga. Se retiró dicha ruta del probe y se defendió la entrada con presupuesto de memoria, carga directa y microbatch 128. En el último control no había reserva suficiente para otro ensayo. **CODEBENCH COMPLETION BLOCKED para la captura 03-D.** Las cifras de 50 % y 100 % corresponden a las predicciones conservadas de 03-C. [Presión de memoria](MEMORY_PRESSURE_REPORT.md)

---

# Rsec-CodeBench · Fase 03-C

Rsec-CodeBench tiene 12 casos bilingües de desarrollo, con ocho ejercicios Python y cuatro diseños. La captura usa el mismo protocolo congelado que la línea base, una predicción por caso y verificación estática con AST. Los cuatro diseños necesitan una revisión de rúbrica. Una muestra por caso permite calcular pass@1 y deja pendientes pass@2 y pass@5. [Protocolo](BASELINE_EVALUATION.md) · [Suite](src/rsec/datasets/software.py)

El evaluador dinámico vincula caso, predicción y versión exacta del harness a cada resultado. Separa los casos funcionales en procesos Linux con Bubblewrap. La comprobación previa verificó UID no privilegiado, red aislada, ausencia de disco de Windows y de sockets de Docker, entorno libre de un canario y límites de CPU, memoria, procesos y almacenamiento temporal. La raíz solo contiene el runtime y los archivos mínimos de prueba de lectura. La salida tiene tamaño y tiempo acotados. Si falla el preflight, la ejecución queda bloqueada. [Evaluador](scripts/codebench_sandbox.py) · [Bubblewrap](https://manpages.ubuntu.com/manpages/noble/man1/bwrap.1.html)

## Condiciones de captura

La primera captura, con 32K, KV Q8_0 y 320 tokens de salida, terminó por límite de longitud en los 12 casos. Produjo 0/12 JSON utilizables y 0/32 aserciones aprobadas por falta de programas analizables. Se conservó esta evidencia como fallo del perfil de generación. La segunda captura usa una instancia 4K con KV F16, el presupuesto 640, el campo de código primero y una explicación breve. El cambio de condiciones se registra por separado.

**CODEBENCH BASELINE: PASS WITH CONDITIONS.** En la segunda captura, 8/12 respuestas tuvieron JSON válido y 4/8 ejercicios entregaron Python analizable. Se aprobaron 16/32 aserciones en Bubblewrap y 4/8 casos completos, equivalentes a pass@1 de 50 %. Cuatro respuestas funcionales siguieron truncándose. El control positivo aislado ejecutó una función fija y devolvió el valor esperado. Las cuatro respuestas de diseño quedaron disponibles para adjudicación. Pass@2, pass@5, calidad de diseño y otros lenguajes quedan pendientes.
