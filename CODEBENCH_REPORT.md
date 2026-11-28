# Rsec-CodeBench · Fase 03-C

Rsec-CodeBench tiene 12 casos bilingües de desarrollo, con ocho ejercicios Python y cuatro diseños. La captura usa el mismo protocolo congelado que la línea base, una predicción por caso y verificación estática con AST. Los cuatro diseños necesitan una revisión de rúbrica. Una muestra por caso permite calcular pass@1 y deja pendientes pass@2 y pass@5. [Protocolo](BASELINE_EVALUATION.md) · [Suite](src/rsec/datasets/software.py)

El evaluador dinámico vincula caso, predicción y versión exacta del harness a cada resultado. Separa los casos funcionales en procesos Linux con Bubblewrap. La comprobación previa verificó UID no privilegiado, red aislada, ausencia de disco de Windows y de sockets de Docker, entorno libre de un canario y límites de CPU, memoria, procesos y almacenamiento temporal. La raíz solo contiene el runtime y los archivos mínimos de prueba de lectura. La salida tiene tamaño y tiempo acotados. Si falla el preflight, la ejecución queda bloqueada. [Evaluador](scripts/codebench_sandbox.py) · [Bubblewrap](https://manpages.ubuntu.com/manpages/noble/man1/bwrap.1.html)

## Condiciones de captura

La primera captura, con 32K, KV Q8_0 y 320 tokens de salida, terminó por límite de longitud en los 12 casos. Produjo 0/12 JSON utilizables y 0/32 aserciones aprobadas por falta de programas analizables. Se conservó esta evidencia como fallo del perfil de generación. La segunda captura usa una instancia 4K con KV F16, el presupuesto 640, el campo de código primero y una explicación breve. El cambio de condiciones se registra por separado.

**CODEBENCH BASELINE: PASS WITH CONDITIONS.** En la segunda captura, 8/12 respuestas tuvieron JSON válido y 4/8 ejercicios entregaron Python analizable. Se aprobaron 16/32 aserciones en Bubblewrap y 4/8 casos completos, equivalentes a pass@1 de 50 %. Cuatro respuestas funcionales siguieron truncándose. El control positivo aislado ejecutó una función fija y devolvió el valor esperado. Las cuatro respuestas de diseño quedaron disponibles para adjudicación. Pass@2, pass@5, calidad de diseño y otros lenguajes quedan pendientes.
