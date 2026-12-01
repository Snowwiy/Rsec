# Hotfix 04-C · sesión del revisor y lanzador de Windows

| Control | Resultado |
|---|---|
| Reproducción en navegadores | Firefox 161.0 y Edge 158.0.4370.45 enviaron `Origin: null` en un formulario nativo con `Referrer-Policy: no-referrer`. El alta respondió HTTP 403 antes de generar Ed25519. |
| Firefox y Edge con el hotfix | Ambos completaron bootstrap, alta Ed25519 con consentimiento, apertura del documento completo, firma individual, recuperación autorizada, revocación, bloqueo, desbloqueo, reinicio y cierre. Ambos rechazaron un formulario originado en otro puerto de loopback y un CSRF inválido. |
| Regresión de seguridad HTTP | Bootstrap de un solo uso, cookie `HttpOnly` con `SameSite=Strict`, origen exacto, rechazo de orígenes nulos, ausentes y duplicados, confirmación explícita, vínculo con la bóveda indexada, expiración y rotación de cookie y CSRF. |
| Lanzador Windows | PowerShell 7.6.9 abrió el dashboard en un perfil Firefox desechable. Windows PowerShell 5.1 arrancó el dashboard y cerró el servidor por HTTP. Ambas rutas arrancaron con una política heredada `Restricted` y aplicaron `Bypass` solo al proceso lanzado. Las políticas de Windows coincidieron antes y después. |
| Suite CPU en Windows | 254 aprobadas, 7 omitidas por plataforma y 11 ML deseleccionadas. La regresión del lanzador pasó en ambas ediciones de PowerShell. |
| Suite CPU en WSL2 | 261 aprobadas y 11 ML deseleccionadas. Se construyeron el wheel y el sdist `0.4.0a3`. |

La validación del revisor utilizó únicamente identidades Ed25519 y notas sintéticas en almacenamiento local ignorado por Git. CUDA y las cargas de modelos quedaron desactivadas. [Custodia](REVIEWER_SECURITY.md) · [Guía operativa](KNOWLEDGE_REVIEW_GUIDE.md)

---

# Evidencia · Fase 04-C · v0.4.0-alpha.3

| Control | Resultado |
|---|---|
| Windows CPU | 254 aprobadas, 7 omitidas por plataforma y 11 ML deseleccionadas |
| WSL2 offline con CUDA oculto | 272 aprobadas. Las comprobaciones ML de la suite usan fixtures diminutos de CPU |
| Distribución | Wheel y sdist `0.4.0a3` |
| Alta y revisión | Ed25519 desechable en la prueba HTTP. Consentimiento, bloqueo y reapertura, vista completa obligatoria, revocación, cierre y rechazo de Origin ajeno |
| Custodia en Windows | ACL verificada con `icacls` y correspondencia de clave pública en un perfil desechable |
| Visor | Markdown completo y vista previa, tablas, callouts, JSON, wikilinks admitidos y HTML escapado |
| Recuperación | Precisión devuelta de 73,7 % en desarrollo y 100 % en el segundo conjunto. Recall@3 de 1,00 en ambos |
| Goose | Cliente real con proveedor simulado en loopback. Cinco métodos anunciados, consulta de Vue y respuesta final. Proveedor externo rechazado para modo privado |
| Memoria | Hasta 39 MiB residentes en las lecturas deterministas de conocimiento, y 35 MiB en las fixtures de recuperación |

Se ejecutó trabajo con CPU, CUDA oculto, baja prioridad o concurrencia acotada. Los pesos de la biblioteca local quedaron fuera de las ejecuciones. Las aprobaciones de las pruebas son fixtures y quedan fuera de los manifiestos reales. [Activación](KNOWLEDGE_ACTIVATION_REPORT.md) · [Recuperación](KNOWLEDGE_RETRIEVAL_REPORT.md)

---


# Evidencia · Fase 04-B · v0.4.0-alpha.2

| Control | Resultado |
|---|---|
| Windows CPU | 249 aprobadas, 7 omitidas por plataforma, 11 ML deseleccionadas |
| WSL2 offline con CUDA oculto | 267 aprobadas, incluidas ML en CPU |
| Construcción | Wheel y sdist `0.4.0a2` |
| Revisión firmada | Ed25519 con llaves efímeras en fixtures y revocación por SHA-256 |
| UI real de loopback | Siete prioritarias visibles, cuatro vistas comprobadas y 403 sin sesión o sin firma |
| Bóveda | 486 registros sin cambios y 72 notas auditadas en cuarentena |
| Recuperación | 13/14 en primer lugar, Recall@3 de 1,00 y 0/3 negativos con resultados |
| Goose 1.54.0 | Cinco métodos de consulta anunciados con opt-in y llamada de contexto a proveedor simulado |

La batería verifica derechos independientes, copia sanitizada, revisión de borradores, referencias obsoletas, límite de contexto, ausencia de despacho y fichas de software. Los fixtures firmados permanecen separados de las decisiones reales. [Activación](KNOWLEDGE_ACTIVATION_REPORT.md) · [Evaluación](KNOWLEDGE_RETRIEVAL_REPORT.md)

---

# Evidencia · Fase 04-A · v0.4.0-alpha.1

| Control | Resultado |
|---|---|
| Windows CPU | 244 aprobadas, 7 omitidas por plataforma, 11 ML deseleccionadas. OpenSSL local habilitó las comprobaciones Ed25519 |
| WSL2 offline con CUDA oculto | 262 aprobadas, incluidas ML en CPU |
| Construcción WSL2 | Wheel y sdist `0.4.0a1` generados |
| Obsidian real | 292 Markdown, 196 Python y 486 hashes sin cambios en la repetición |
| SQLite sintético | 6/6 primeras posiciones y 6/6 citas verificadas. Mediana 0,347 ms |
| Skills | 818 metadatos externos y 5/5 selecciones de referencia en posición 1 |
| UI de loopback | Sesión 403/200, búsqueda y revisión del corpus 200 |
| Goose 1.54.0 | Llamada MCP real con proveedor de loopback simulado y respuesta final |
| Hardware | 153 W efectivos en Windows y WSL2, objetivo 80 °C en Windows |

Las nuevas regresiones cubren YAML y vínculos, derechos por hash, cita e integridad, ZIP traversal y enlaces, cuarentena, deduplicación, análisis AST, enrutamiento, inyección en contenido, límites y rollback por telemetría. Los perfiles de Inkling pesado, QLoRA y embeddings permanecen suspendidos. [Inventario](KNOWLEDGE_INVENTORY.md) · [Recuperación](KNOWLEDGE_RETRIEVAL_REPORT.md) · [Estado](REVIEW_BEFORE_MERGE.md)

---

# Evidencia · Fase 03-E · v0.3.0-alpha.6

Windows core obtuvo 235 aprobadas, 7 omitidas por plataforma y 11 ML fuera de selección. Las regresiones cubren telemetría obsoleta, reserva de compromiso, detención del lanzador propio, retención SFT, hashes de propuestas, motivo obligatorio, firma y presupuesto de CodeBench. Los tests de trayectoria positiva del puente SFT usan atestaciones de prueba y una política de prueba delimitada. Una regresión separada comprueba el bloqueo de exportación sobre el corpus real.

WSL2 obtuvo 253 aprobadas con CUDA oculto, modo offline y presupuesto de un hilo para las bibliotecas numéricas. Se generaron wheel y sdist `0.3.0a6`. Windows verificó que el guardia rechaza un segundo proceso supervisado y que un comando sin autorización se detiene antes de lanzar el worker.

La integridad de Git, el checkpoint y el bundle de 64 pasó comprobaciones acotadas. La fase usó CPU, metadatos y mocks. El resultado de `pip check` sigue siendo dos conflictos declarados en el entorno Inkling. [Estabilidad](HOST_STABILITY_REPORT.md) · [Veredictos](REVIEW_BEFORE_MERGE.md)

---

# Evidencia · Fase 03-D · v0.3.0-alpha.5

| Control | Resultado observado |
|---|---|
| Windows, suite core offline | 229 aprobadas, 7 omitidas por plataforma, 11 ML fuera de selección |
| WSL2, suite offline con CUDA oculto | 247 aprobadas |
| Ruff, verificador del repositorio y Gitleaks | Aprobaron con la configuración vigente |
| Builds Windows y WSL2 | Wheel y sdist `0.3.0a5` |
| Auditoría del lock CPU | Sin vulnerabilidades conocidas en paquetes auditables. PyPI omitió el wheel de PyTorch CPU |
| Interfaz en Edge | HTTP 200, CSS local y navegación EN/ES del lote 1. Prueba de origen, CSRF, una decisión por candidato y firma con una clave efímera de test |
| Longitudes Inkling | Cinco bandas tokenizadas en CPU. Cero actualizaciones CUDA en las sesiones 03-D |
| CodeBench | Se reprodujo el puntaje histórico en Bubblewrap. Las capturas nuevas se interrumpieron |
| Procedencia del lote | 64 registros regenerados de forma idéntica al archivo congelado |

[Mediciones de memoria](MEMORY_PRESSURE_REPORT.md) · [Revisión](DATASET_REVIEW_GUIDE.md)

---

# Evidencia · Fase 03-C · v0.3.0-alpha.4

| Entorno o control | Resultado observado |
|---|---|
| Windows aislado, Python 3.12.16, `pytest -m 'not ml'` | 226 aprobadas, 7 omitidas por plataforma, 11 fuera de selección |
| WSL2, Python 3.12.3, suite offline completa con CUDA oculto | 244 aprobadas, incluidas 11 ML en CPU |
| Windows, lanzador de revisión | HTTP 200 por loopback, lote 1 accesible |
| Build Windows y WSL2 | Wheel y sdist `0.3.0a4` |
| Ruff y verificador del repositorio | Aprobados |
| `pip-audit` sobre el lock CPU | Sin vulnerabilidades conocidas en los paquetes auditables. El wheel `torch 2.8.0+cpu` se omite porque vive en el índice oficial de PyTorch |
| Gitleaks sobre el índice del PR | Aprobado, con redacción y reglas vigentes |
| CUDA por GPU | FP16, BF16, NF4 con doble cuantización y recuperación comprobados por UUID en la RTX 4070 y la RTX 3060 |
| Inkling físico | 50 pasos QLoRA, recuperación en proceso nuevo y 4 tokens generados con adaptador recuperado |
| Inferencia física Q8_0 | Cuatro entradas, hasta 32 640 tokens; visión, JSON Schema y tool calling aprobados |
| Inferencia física 4K F16 | 3 968 tokens de entrada, TTFT 4,50 s. Fallos con presupuesto de razonamiento 0 detallados en la comparación |
| Goose aislado | Plan, tres lecturas, recuperación del error y regresión `1 → 0` |
| CodeBench | Preflight y control positivo Bubblewrap aprobados; 16/32 aserciones y pass@1 de 50 % en el segundo perfil |

Windows omitió cuatro casos de enlaces simbólicos cuando su creación devolvió `winerror 1314` y tres verificaciones específicas de POSIX. El equipo conserva su política de privilegios. WSL2 ejecutó todas las verificaciones. La suite local WSL2 usa la instalación cu128 preexistente con CUDA oculto. CI usa el wheel CPU congelado. También se añadió un caso de regresión que comprueba que los truncamientos de CodeBench y la configuración de un segundo intento quedan registrados.

[QLoRA](QLORA_VALIDATION_REPORT.md) · [Inferencia física](MULTI_GPU_VALIDATION.md) · [CodeBench](CODEBENCH_REPORT.md) · [Goose](GOOSE_AGENT_VALIDATION.md) · [Revisión](REVIEW_BEFORE_MERGE.md)

---

# Evidencia · Fase 03-B · Inkling 2 Mini

| Control | Resultado |
|---|---|
| Windows Python 3.12.16 · suite CPU | 220 pasaron y 7 se omitieron. Cuatro casos de symlink devolvieron Windows 1314 en la corrida completa anterior y se excluyeron de la repetición. Los mismos casos pasaron en WSL2 |
| WSL2 · CPU y ML offline | 242 pasaron con dispositivos CUDA ocultos en el entorno existente. La suite de GitHub ejecuta por separado la integración offline con la rueda oficial de PyTorch CPU |
| Lanzador Goose en Windows con catálogo y ejecutable simulados | Seleccionó los directorios independientes para el perfil previo y el perfil Inkling |
| Validación del repositorio y Ruff | Pasaron |
| Wheel y sdist en WSL2 | Se construyeron con la versión del paquete 0.3.0a2 |
| Auditoría del lock CPU | Sin vulnerabilidades conocidas en las entradas auditadas. La rueda oficial `torch==2.8.0+cpu` se omitió porque ese build no se publica en PyPI |
| `pip check` del entorno Inkling | Dos conflictos declarados con Transformers 5.24.0, en Unsloth y Unsloth Zoo. El entorno CUDA de Fase 03-A conserva sus versiones |
| GGUF físico en ambas GPU | 4K, 8K, 16K y 32K. Visión, JSON Schema y tool calling pasaron con el presupuesto medido |
| Integración Goose real | Lectura, fallo reproducido, edición controlada, prueba aprobada y JSON válido |
| QLoRA físico con el checkpoint completo | Dos pasos, pérdida finita, cambios de LoRA y recuperación verificada de Safetensors con heurísticas MoE y atención eager |

Las pruebas unitarias verifican la arquitectura nativa, la exclusión de gates, los bancos de expertos, el índice de shards y los límites del fixture. El ensayo de shell de llama.cpp usa un ejecutable de prueba. El estado de los runtimes y cualquier resultado físico están en [compatibilidad](INKLING_COMPATIBILITY.md), [dual-GPU](MULTI_GPU_VALIDATION.md), [QLoRA](QLORA_VALIDATION_REPORT.md) y [Goose](GOOSE_INTEGRATION.md).

---

# Evidencia · Fase 03-A · v0.3.0-alpha.2

## Validación dual-GPU · 2026-11-27

| Tipo de prueba | Resultado |
|---|---|
| CPU en Windows | 216 aprobadas, 7 saltadas, 15 excluidas. Cuatro casos de enlaces simbólicos se validaron en WSL2 |
| CPU en WSL2 | 227 aprobadas, 11 ML excluidas. CUDA oculta |
| Controles de repositorio | Ruff check y formato, validación de repositorio y sintaxis Bash pasaron |
| Lanzador PowerShell | Arranque desde un checkout vacío, preservación de cambios y rechazo simulado de una GPU ausente en el runtime antes de cargar pesos |
| Seguridad | Gitleaks 8.24.3 aprobó historial y controles positivo/negativo con reglas vigentes |
| Empaquetado | Wheel y sdist 0.3.0a2 construidos. `pip check` pasó. La auditoría del lock CPU no reportó hallazgos sobre entradas disponibles en PyPI. Torch CPU quedó fuera de ese índice |
| Regresiones simuladas | Parada por throttling en la tarjeta observada y vacía de cálculo propio. El lanzador Bash usa el flag de lectura directa admitido por b11552. Se conservan los controles de telemetría perdida, umbrales y UUID duplicado |
| CUDA física individual | RTX 4070 y RTX 3060 aprobaron comprobaciones FP16/BF16, NF4 doble, LoRA, hashes, recuperación y un paso adicional |
| Distribuida física | NCCL por SHM, DDP y FSDP 1 aprobaron. FSDP recuperó checkpoint completo y dos archivos por rank y exportó el adaptador |
| Goose real | Respuesta desde Windows por loopback a llama.cpp en la RTX 3060 en WSL2. El endpoint también aprobó un caso JSON Schema y una llamada de herramienta sin ejecución |
| Inferencia física | Comparación del GGUF pequeño en ambas tarjetas y del 14B solo en 4070 y en los repartos 2:1 y 1:1. Las primeras pruebas detectaron falta de visibilidad CUDA en Windows para la 3060 y un límite de inicio en WSL2 |

Los detalles de las fixtures y la telemetría se publican en [benchmark](MULTI_GPU_BENCHMARK.md). Las pruebas de integración ML en la rueda CPU congelada se delegan al workflow previamente configurado. El entorno cu128 existente se reutilizó para las cargas físicas.

---

# Evidencia histórica · Fase 03-A · v0.3.0-alpha.1

## Estación física · 2026-11-27

| Comprobación local | Resultado |
|---|---|
| Windows, Python 3.12.16 | Core y desarrollo instalados. `pip check`, CLI, inventario y comprobación del repositorio pasaron |
| Ubuntu 24.04 WSL2, Python 3.12.3 | Importación de PyTorch 2.8.0+cu128 y dependencias ML con CUDA oculta. PyTorch reportó NCCL disponible en su build. `pip check` pasó |
| Regresión Windows | 214 aprobadas, 6 saltadas y 15 excluidas. Cuatro casos requieren privilegio para crear enlaces simbólicos. Se corrigieron un cero en la medición del sondeo y la codificación de una fixture |
| Regresión WSL2 | 224 aprobadas, 11 ML excluidas. La ejecución final usó una caché pytest en ext4 |
| Lanzadores | PowerShell y Bash parseados. El test Windows clonó en un directorio vacío, comprobó el inventario y conservó el cambio local de la fixture |
| Perfiles Accelerate | Single, DDP y FSDP se cargaron con Accelerate 1.16.0. Queda pendiente su ejecución distribuida |
| Build y lock CPU | Wheel y sdist generados. Auditoría del lock sin hallazgos en las entradas consultadas. PyPI no cubrió la entrada Torch CPU |
| Revisión local | Piloto de 64 candidatos preparado, cero aprobados. La interfaz respondió HTTP 200 en loopback |
| Inferencia local y Goose | llama.cpp respondió desde CPU con un solo hilo y sin offload. Goose 1.54.0 recibió el dígito solicitado mediante OpenAI-compatible en loopback y sin extensiones |
| GPU y distribución | GPU VALIDATION PENDING. Detección NVIDIA y puente WSL observados. FP16/BF16, NF4/LoRA, checkpoints, NCCL/DDP y FSDP bajo carga siguen pendientes |

Inventario detallado, UUID, configuraciones, logs y modelos permanecen en almacenamiento privado.

## Revalidación histórica de la transición a Windows

Base dev 63d14f7. En el ejecutor Linux aislado, `HF_HUB_OFFLINE=1 .venv/bin/pytest -q --cov=rsec --cov-report=json:reports/transition-cov.json` produjo 235 aprobadas, 2 advertencias y 85.79 % de cobertura. Pasaron git fsck --full --no-dangling, pip check, Ruff y la comprobación del repositorio. El diagnóstico observó Torch 2.8.0+cpu, cero dispositivos CUDA y NCCL no disponible. La invocación real de `rsec gpu validate --device 0` terminó con código 2 y no creó artefactos. Quedan sin medir driver, WSL, precisión, NF4, checkpoints, distribución, temperatura y VRAM de la estación. La prueba Windows del PR incluye checkout de dev y preservación de cambios locales.

| Ejecución | Resultado observado en Linux |
|---|---|
| `HF_HUB_OFFLINE=1 .venv/bin/pytest -q --cov=rsec --cov-report=json:reports/03a-release.json` | 235 aprobadas, 2 advertencias SWIG. 3,024 de 3,525 sentencias, 85.79 % |
| `../core-check/bin/python -m pytest -q -m 'not ml and not gpu and not multigpu'` | 224 aprobadas, 11 excluidas, entorno sin Torch |
| Ruff check y format, build sin aislamiento, pip check, validación del repo y sintaxis Bash | Aprobados |
| Gitleaks historial, configuración y controles negativos | Aprobados, sin ampliar excepciones |
| llama-server CPU y GET/POST de loopback | Fixture GGUF existente, ocho tokens. Servidor detenido después |
| UI de revisión del piloto | GET 200 en loopback. Persistencia y firmas bajo identidades de fixture en regresión |
| PowerShell del propietario, 4070/NF4, DDP/NCCL, Goose | Pendientes de acceso a la estación |

Las 220 pruebas de Fase 02-B se conservaron. Las 15 adicionales cubren inventario, formato de cabeceras, API, controles térmicos, selección de dispositivos, restauración de entorno, rutas con espacios y límites del proveedor. En CI se añadió un job nativo Windows con setup y carpetas de prueba privadas. El resultado de ese job se consulta en el PR.

La cobertura de 02-A fue 94.02 % (138 sin cubrir de 2,306); en 02-B, 85.71 % (473 de 3,310). GPU aportó 134 líneas sin ejecutar y la UI 117; entrenamiento mantuvo 35 en ambas mediciones. Las dos categorías explican 251 de las 335 líneas adicionales sin cubrir. El descenso incluye rutas de software comprobables en CPU. Por sí solo no prueba un fallo funcional. La nueva medición conserva las exclusiones originales.

---

# Validación · Fase 02-B · 2026-11-26

Implementación inicial publicada en `b34bf571f5896af83dfd3a674a32084f32793c35`. Los recuentos incluyen el endurecimiento final de claves Ed25519. Linux, Python 3.12.14 y PyTorch 2.8.0+cpu. Pasaron **220 pruebas**, con 2 advertencias deprecadas de SWIG. Core sin Torch: **209 aprobadas y 11 ML excluidas**. Cobertura local de sentencias **85.71 % (2,837/3,310)**, frente a **94.02 %** de la Fase 02-A. La base se amplió y los caminos CUDA, NCCL y algunos errores de UI y evaluación no se ejecutaron. Se conservaron las 200 pruebas previas, sin añadir exclusiones para subir el porcentaje.

| Comando o verificación | Resultado |
|---|---|
| `HF_HUB_OFFLINE=1 .venv/bin/pytest -q --cov=rsec --cov-report=json:reports/phase02b-coverage-final.json --junitxml=reports/phase02b-tests-final.xml` | 220 aprobadas |
| `../core-check/bin/python -m pytest -q -m 'not ml and not gpu and not multigpu'` | 209 aprobadas, 11 excluidas |
| `ruff check .`, `ruff format --check .`, `python scripts/check_repository.py` | Pasaron |
| `python -m pip check`, `python -m build --no-isolation` | Sin dependencias rotas y wheel/sdist 0.2.1a0 construidos |
| `python scripts/check_gitleaks_scope.py ../gitleaks-bin`, `gitleaks git --redact --exit-code 1` | Controles positivos y negativos aprobaron y el historial quedó limpio |
| `rsec data preaudit --input data/pilot/candidates.jsonl benchmarks/rsec_cyberbench/development.jsonl --output reports/phase02b-preaudit.jsonl` | 96 preauditorías, 0 decisiones |
| `rsec data download --registered --config configs/software_sources.yaml` | Caché verificada tras adquisición real por conector, 12,269 bytes y 0 solicitudes HTTP adicionales |
| `rsec benchmark code-validate`, `rsec benchmark contamination-check --input data/pilot/candidates.jsonl` | 12 CodeBench, 54 reservas, ninguna coincidencia del piloto |
| `rsec gpu diagnose --output reports/phase02b-hardware.json --markdown reports/phase02b-hardware.md` | CUDA y NVIDIA ausentes en el entorno |
| `rsec gpu validate --device 0 --output reports/nongpu-should-not-exist` | Exit 2 esperado, sin fallback ni carpeta de pruebas |

Las 20 pruebas nuevas ejercitan referencias congeladas, evaluaciones incompatibles, pass@k con recuentos conocidos, firmas Ed25519 reales temporales, rechazo de claves equivalentes codificadas en PEM distinto, HTTP localhost, rechazo de origen externo, separación autor/adjudicador, rechazo de decisiones inválidas, replay y manipulación de un manifiesto íntegramente recalculado. Se usaron evidencias de prueba y telemetría simulada explícita donde aplica. Hardware físico, arnés de código generado, revisiones expertas reales y resultados de modelos quedan pendientes.

Los tres checks del código del PR #5 pasaron en [CPU](https://github.com/Snowwiy/Rsec/actions/runs/45912973547), [ML offline](https://github.com/Snowwiy/Rsec/actions/runs/45912973545) y [seguridad](https://github.com/Snowwiy/Rsec/actions/runs/45912973570). Consulta [PR #5](https://github.com/Snowwiy/Rsec/pull/5) para su commit de informes. [PR #4](https://github.com/Snowwiy/Rsec/pull/4) aprobó ambos eventos, tal como se registra en [GITHUB_INTEGRATION_REPORT.md](GITHUB_INTEGRATION_REPORT.md).

Se preserva abajo la evidencia histórica de las fases previas.

---

# Test results — Phase 02 dataset engineering, 2026-11-26

Published feature implementation `849f0053bf3443b8d270945da9bdcaac6665667a`, tree `5470aefa8422c971c842c702ee7629c44b1d0f5b`; scanner-only correction `cb3d2d639ed99a0c8f16291353553fe734f224cb`, tree `81a032f9ae7052ffe1a6d3e56f5e973f9fc3e94c`. Linux/Python 3.12 CPU; no NVIDIA device. Audited Phase 01-B baseline was independently reproduced: **97 passed / 91.34% statement coverage**.

**Final local: 200 passed, 0 failed, 2 SWIG deprecation warnings; 94.02% statement coverage, 2,168 / 2,306 statements, 138 missing.** Core environment without Torch: **189 passed, 11 ML deselected**. All original 97 tests preserved; 103 additional meaningful cases. Existing protocol contracts remain in the denominator and no new coverage exclusions were added.

## Commands actually executed

Run from checkout root. Logs, heavy artifacts, temporary test attestations and source payloads remain ignored; sanitized reproducible evidence is [audits/phase02/validation.json](audits/phase02/validation.json).

| Command | Actual result |
|---|---|
| `HF_HUB_OFFLINE=1 .venv/bin/pytest -q --cov=rsec --cov-report=json:reports/phase2-coverage.json --cov-report=term-missing --junitxml=reports/phase2-pytest.xml` |200 passed, 0 failed,94.02% |
| `/workspace/scratch/faecd1545a19/core-check/bin/python -m pytest -q -m 'not ml'` |189 passed, 11 deselected; no Torch installed |
| `.venv/bin/ruff check .` and `.venv/bin/ruff format --check .` | Passed,51 Python files formatted |
| `.venv/bin/python scripts/check_repository.py` | Configs/notebooks/pins/schema/registry/benchmark and public artifact rules passed |
| `.venv/bin/python -m pip install --no-build-isolation -e . --no-deps` | Installed rsec-ai 0.2.0a0 |
| `.venv/bin/python -m pip check` | No broken requirements |
| `.venv/bin/python -m build --no-isolation` | Wheel and source distribution 0.2.0a0 built |
| `.venv/bin/pip-audit --disable-pip --no-deps -r requirements-cpu-test.lock --format=json` | No known vulnerabilities for auditable entries; torch 2.8.0+cpu skipped (non-PyPI) |
| Gitleaks 8.24.3 `git --redact --exit-code 1` | Initial 4 public-checksum false positives; after narrow config correction, history passed |
| Temporary scanner control: exact known public checksum / other synthetic high-entropy value in same path | Exit 0 / exit 1 as expected; no broad path suppression |
| `.venv/bin/rsec data sources` |22 registered, 20 external locations verified, 0 external SFT-approved |
| `.venv/bin/rsec data download --registered` |3 pinned CVE cache snapshots verified; 0 DNS; native live download initially failed DNS |
| `.venv/bin/rsec data normalize-cve --input data/raw/cve/CVE-2021-44228.json data/raw/cve/CVE-2022-22965.json data/raw/cve/CVE-2023-34362.json --output data/interim/cve-reference-final.jsonl` |3 reference indexes, no SFT/no payload redistribution |
| `.venv/bin/rsec data curate --input data/pilot/candidates.jsonl --output data/processed/phase2-pilot-final --version pilot-0.2.0` |64 structurally accepted, 0 expert approved, 64 pending, 0 rejected/quarantined; SFT blocked |
| Same curation to `data/processed/phase2-pilot-reproduced`, same version/seed | Identical full curation-manifest SHA-256 |
| `.venv/bin/rsec data validate data/processed/phase2-pilot-final` | Passed integrity/semantic staging validation; does not approve SFT |
| `.venv/bin/rsec data review data/processed/phase2-pilot-final --output reports/phase2-review-final.json` |64 record hash packet, 0 approvals |
| `.venv/bin/rsec data split data/processed/phase2-pilot-final --output data/processed/phase2-sft-blocked` | Expected exit 2: no expert-approved examples |
| `.venv/bin/rsec benchmark validate` |32 cases, 15 families, 0 expert gold |
| `.venv/bin/rsec benchmark contamination-check --input data/pilot/candidates.jsonl` |64 candidates vs 42 reserved, 0 known links to reserved cases |
| `.venv/bin/rsec benchmark export --output reports/phase2-cyberbench-cases.jsonl` |32 legacy-runner-compatible development cases; no model generation |
| `.venv/bin/rsec data stats data/processed/phase2-pilot-final --tokenizer models/gguf-cpu-validation-256 --output reports/phase2-token-final.json` |16,114 actual chat-template tokens, max 414; eligible tokens/epoch 0 |

The three external payloads were really fetched via the authorized GitHub connector and matched to official pinned Git blobs before local SHA-256 pinning. Native HTTPS DNS failure is not counted as successful native acquisition. Subsequent cache-only validation does not demonstrate native live networking. Source and CISA 403 limits are documented in DATASET_SOURCES.md.

Corrected code head hosted checks all succeeded: [CPU45908654504](https://github.com/Snowwiy/Rsec/actions/runs/45908654504), [offline ML45908654526](https://github.com/Snowwiy/Rsec/actions/runs/45908654526), [security45908654641](https://github.com/Snowwiy/Rsec/actions/runs/45908654641). Initial code head security run 45908274891 failed on 4 exact public tokenizer hashes; the failure is retained in reporting and fixed without history rewrite. Check [PR #2](https://github.com/Snowwiy/Rsec/pull/2) for final reporting-head checks.

## Coverage by module

| Module | Statement coverage |
|---|---|
| src/rsec/__init__.py | 100.00% |
| src/rsec/artifacts.py | 96.88% |
| src/rsec/cli.py | 97.55% |
| src/rsec/config.py | 98.44% |
| src/rsec/data.py | 95.18% |
| src/rsec/datasets/__init__.py | 100.00% |
| src/rsec/datasets/benchmark.py | 98.55% |
| src/rsec/datasets/cli.py | 96.58% |
| src/rsec/datasets/knowledge.py | 100.00% |
| src/rsec/datasets/linkage.py | 98.94% |
| src/rsec/datasets/pilot.py | 100.00% |
| src/rsec/datasets/quality.py | 99.07% |
| src/rsec/datasets/registry.py | 99.07% |
| src/rsec/datasets/release.py | 93.43% |
| src/rsec/datasets/review.py | 100.00% |
| src/rsec/datasets/schema.py | 100.00% |
| src/rsec/datasets/stats.py | 93.94% |
| src/rsec/download.py | 91.00% |
| src/rsec/environment.py | 72.55% |
| src/rsec/errors.py | 100.00% |
| src/rsec/evaluate.py | 98.82% |
| src/rsec/export.py | 93.48% |
| src/rsec/inference.py | 91.95% |
| src/rsec/interfaces.py | 0.00% |
| src/rsec/knowledge.py | 92.19% |
| src/rsec/predict.py | 100.00% |
| src/rsec/tracking.py | 94.29% |
| src/rsec/train.py | 80.77% |
| src/rsec/utils.py | 98.15% |

Coverage measures exercised lines, not expert data correctness or hardware support. Training remains80.77% because CUDA/distributed/OOM branches require physical tests. Rubric/transport/review doubles verify math/validation contracts, not real reviewer identities, network availability or model quality.

## Meaningful negative/integration cases

Tests cover missing/unknown licenses, disallowed purposes, exact source/reference revisions, role/boolean/schema/taxonomy failures, heuristic language/domain mismatches, empty/inconsistent/long answers, secret/PII/poison detection, quarantine without sensitive content, exact/approximate duplicates, forward translation links and code fingerprints, default benchmark reservations, forged expert flags, hash/policy-bound decisions, duplicate/insufficient reviewers and partial review. Tamper tests include inventory additions, nested manifest names, symlinks, modified bridge content, and recomputed file hashes that still fail semantic checks. Generator bytes, distributions, contexts and local tokenizer metadata exclusion are asserted. Real CPU TRL checks the reviewed-test bridge target masks/loss. Case rubric scores are checked against weighted hand calculations and invalid attestations. No real corpus review is inferred from these temporary test fixtures.

## Explicitly not executed / not measured

No specialized Rsec training, actual expert corpus review, independent expert gold, model baseline/adapter quality benchmark, semantic hallucination measurement, dynamic remediation runner, CUDA/NF4/QLoRA, physical4070/3060/DDP/FSDP, real OOM, distributed optimizer recovery, Unsloth, Ollama/bindings/providers or Windows/WSL2 execution. Phase 01-B native tiny GGUF results below are historical; Phase 02 did not rerun or modify native export code. No training duration, VRAM fit or speed estimate was invented.

The Phase 01-B and original Phase01 evidence below is preserved as history, not the current test count.

---

# Test results — independent Phase 01-B, 2026-11-26

Audited implementation: `44084096dc231b7726ca1490c5e65f69a01956f9`; tested local tree `6bd98e7db4c7d9ac05633e1db57fbe6121312929`. Linux/Python 3.12.14, PyTorch 2.8.0+cpu, no NVIDIA device. Same pinned CPU stack as initial Phase 01. The initial suite was rerun unchanged before auditing: **39 passed / 75.15% statement coverage**.

## Commands and actual results

Commands below were executed from the checkout root, with `.venv/bin` tools unless an explicit interpreter is shown. Raw logs/weights remain ignored; sanitized evidence is versioned in `audits/phase01b/validation.json`.

| Command / check | Actual result |
|---|---|
| `HF_HUB_OFFLINE=1 .venv/bin/pytest -q --cov=rsec --cov-report=json:reports/audit-baseline-coverage.json --cov-report=term-missing` | 39 passed; 75.15% before changes |
| `HF_HUB_OFFLINE=1 .venv/bin/pytest -q --cov=rsec --cov-report=json:reports/audit-coverage.json --cov-report=term-missing --junitxml=reports/audit-pytest.xml` | **97 passed**, 0 failed, 2 SWIG/SentencePiece deprecation warnings; **91.34%**, 1,224 / 1,340 statements |
| `/workspace/scratch/faecd1545a19/core-check/bin/python -m pytest -q -m 'not ml'` | **88 passed**, 9 explicitly deselected; core environment has no torch |
| `.venv/bin/ruff check .` / `.venv/bin/ruff format --check .` | Passed |
| Extracted notebook Python: `ruff check --ignore E402` | Passed; E402 excluded because cells import packages after installation |
| `.venv/bin/python scripts/check_repository.py` | Configs, sample schemas, notebook Python syntax, workflow pins and tracked-artifact rules passed |
| `.venv/bin/python -m build` | Wheel and source distribution built |
| `.venv/bin/python -m pip check` | No broken requirements |
| Accelerate `load_config_from_file` sobre single/DDP/FSDP1 YAML | Los tres perfiles se parsean; sin lanzamiento físico |
| `.venv/bin/pip-audit --disable-pip --no-deps -r requirements-cpu-test.lock --format=json` | No known vulnerabilities in pinned CPU requirements |
| Gitleaks 8.24.3 `git --redact` / `git --pre-commit --staged --redact` | No leaks detected in history / staged changes |
| `pip download --no-deps --only-binary=:all: unsloth==2026.11.12` and wheel METADATA inspection | Downloaded without execution; three real incompatible requirements confirmed |
| `HF_HUB_OFFLINE=1 .venv/bin/python scripts/validate_gguf.py --llama-cpp /workspace/scratch/faecd1545a19/llama-cpp-validation --output exports/audit-native-01b` | Initial offline attempt failed: HF tokenizer cache absent. Not counted as success |
| Same native command with `--tokenizer models/gguf-cpu-validation-256 --output exports/audit-native-01b-local` | Converter, Q4_K_M quantizer and native generation passed; new destination, reused reviewed local tokenizer |
| GGUFReader metadata and local tokenizer comparison | 15 tensors, chat template exactly preserved; native Q4 hash equals historical hash |

Corrected-code GitHub workflows also passed: [CPU quality 45901526841](https://github.com/Snowwiy/Rsec/actions/runs/45901526841), [offline ML 45901526883](https://github.com/Snowwiy/Rsec/actions/runs/45901526883), [security 45901526945](https://github.com/Snowwiy/Rsec/actions/runs/45901526945). These runs are bound to the code commit above; inspect the PR for newer reporting commits.

## Coverage by module

No module was excluded to increase coverage. Protocol interfaces remain future contracts in the denominator. CPU doubles cover external API/error contracts, not the external hardware or engines.

| Module | Statement coverage |
|---|---|
| __init__.py | 100.00% |
| artifacts.py | 96.88% |
| cli.py | 97.44% |
| config.py | 98.44% |
| data.py | 94.67% |
| download.py | 91.00% |
| environment.py | 72.55% |
| errors.py | 100.00% |
| evaluate.py | 98.82% |
| export.py | 93.48% |
| inference.py | 91.95% |
| interfaces.py | 0.00% |
| knowledge.py | 92.19% |
| predict.py | 100.00% |
| tracking.py | 94.29% |
| train.py | 80.77% |
| utils.py | 96.30% |

Training remains 80.77% because CUDA loading, distributed operations, real interruption/OOM and incremental CUDA branches are not physically exercised. This limitation is retained explicitly instead of claiming physical support by increasing mock coverage.

## Meaningful new assertions

58 additional cases check benchmark questions with altered answers/families; internal leakage and tampered hashes/metadata; strict booleans and malformed schemas; CSV multiline/Parquet; bounded similarity; knowledge privacy and quarantine; fixed-label metrics against hand calculations; comparable baseline conditions and malformed output; CLI dispatch and secret-safe errors; download hash/range/retry limits; pickle/symlink/checkpoint inventory rejection; real TRL multi-turn target labels/padding/manual causal cross entropy; overlength target preservation; optimizer state step 2 → 3; adapter/merged logits; empty tensors and converter failures. No generated code is executed.

Native Q4_K_M: 60,040,704 bytes, SHA-256 `ba72a4435a6c4d03c549154aa61010fbc8acfcf53fe9f607c1bb07615e16b6d7`. Template digest: `2e2d2512cfe46af53dc1eed45368ecaab26ac4461c480e6b69fe571cf0ceaa75`. The converter warning `Unknown RoPE type: default` remained nonfatal on this tiny fixture; native loading/generation passed, with no quantizer fallback reported. No model-quality or 7B claim follows.

## Not executed

No CUDA hardware, actual QLoRA, heterogeneous DDP/FSDP, physical OOM, distributed resume/export, Unsloth execution, Ollama server, llama-cpp-python engine, provider notebook session, Windows/WSL2 installation, real cybersecurity corpus training, independent semantic gold assessment or dynamic remediation runner. Optional API tests use doubles; physical statuses remain pending/BLOCKED as described in the audit.

The earlier Phase 01 evidence below is preserved as history, not the current test count. Its assertions superseded by findings A01–A15 should be read with INDEPENDENT_AUDIT.md.

---

# Phase 01 historical test evidence · 2026-11-26

## Environment

Linux x86_64, kernel 6.18.57, glibc 2.41, Python 3.12.14. PyTorch 2.8.0+cpu. No NVIDIA/CUDA device and no nvidia-smi. Approximately 9.7 GiB host RAM; available memory varied during native compilation. Installed ML versions and rights metadata are in docs/DEPENDENCIES.md. No full model weights were downloaded; the official Qwen tokenizer was acquired for a random tiny export fixture.

## Phase 01 results (historical)

| Check actually executed | Result |
|---|---|
| HF_HUB_OFFLINE=1 pytest -q --cov=rsec --cov-report=json | 39 passed; 0 failed; 75.15% statement coverage |
| Fresh core/dev environment, no PyTorch installed; pytest -m 'not ml' | 37 passed, 2 explicitly deselected ML tests |
| ruff check . and ruff format --check . | Passed |
| python scripts/check_repository.py | Passed: configs, notebook syntax, pinned workflow actions, samples and tracked artifact limits |
| python -m build | Wheel and source distribution built successfully |
| rsec data prepare / validate on bundled fixtures | 12 accepted, 0 rejected; reproducible disjoint train/eval/test with verified manifest |
| Accelerate config parser on single/DDP/FSDP files | All three configurations parsed; physical launch not executed |
| pip-audit --disable-pip --no-deps -r requirements-cpu-test.lock | No known vulnerabilities found in the frozen CPU set at execution time |
| Gitleaks 8.24.3 on staged project changes / Git history | Passed after restricting scope to repository content; ignored model tokenizer fixtures are not committed |
| scripts/validate_gguf.py with a clean pinned native build | Real Qwen2 conversion, Q4_K_M quantization and four-token native CPU generation completed |

The ML integration test actually optimizes tiny random weights with LoRA, evaluates, writes checkpoints, restores optimizer/scheduler state, continues training, exports an adapter, safely merges it, generates locally and runs the benchmark prediction/scoring path. A tampered optimizer checkpoint is rejected. This is not a mock training success and does not measure cybersecurity proficiency. Reference prediction scores are only tests of the scorer.

## Native export evidence

llama.cpp: b671865c7bd44c8c2d4709b5f707bd55f7f612fd. Built llama-quantize and llama-completion with a CPU CMake build. Python converter subset: gguf 0.19.0, sentencepiece 0.2.1; CMake 4.2.3. Reproduction command:

```bash
HF_HUB_OFFLINE=1 python scripts/validate_gguf.py \
  --llama-cpp /local/reviewed-llama.cpp --output exports/unique-validation-run
```

This needs the official tokenizer already cached; --allow-network permits its initial public download. It creates random one-layer Qwen2 weights (hidden size 256) so K-quantization block dimensions are valid. Final Q4_K_M file: 60,040,704 bytes; SHA-256 `ba72a4435a6c4d03c549154aa61010fbc8acfcf53fe9f607c1bb07615e16b6d7`. The quantizer reported no fallback tensors for this fixture. Native completion returned successfully and generated four tokens. No throughput number is presented as expected production performance.

The first 64-wide fixture used fallback quantization; it is not the evidence for the final K-quantization check. A missing converter dependency was corrected, then conversion and inference were rerun. Earlier API and generation-input failures were fixed before the final passing suite. Two third-party SWIG/SentencePiece deprecation warnings remained; no project test failed.

## Security evidence and limits

The frozen CPU dependency audit passed. GPU, Unsloth and third-party runtime stacks were not physically tested or transitively locked. Local Gitleaks release bytes were verified against publisher SHA-256 `9991e0b2903da4c8f6122b5c3186448b927a5da4deef1fe45271c3793f4ee29c`. Workflows pin source/action SHAs and read-only permissions. No weights, checkpoints or downloaded native toolchains enter Git.

## Not executed / pending

- Real 7B base evaluation or cybersecurity specialization training: GPU VALIDATION PENDING.
- NVIDIA QLoRA/FP16/BF16, OOM handling under physical load and CUDA memory measurements: GPU VALIDATION PENDING.
- RTX 4070 / RTX 3060 / combined DDP/FSDP benchmarks and distributed checkpoint recovery: GPU VALIDATION PENDING.
- Unsloth execution, live third-party corpus ingestion, optional Parquet round trip, Ollama and llama-cpp-python: not runtime tested.
- Colab/Kaggle provider sessions and native Windows/WSL2 installation: not executed; notebook Python cells were parsed/linted only.
- GitHub-hosted workflow outcomes: inspect the PR checks; local results do not assert remote CI success.
- Broad independently curated cybersecurity gold data, semantic hallucination assessment and isolated dynamic remediation tests: NOT IMPLEMENTED.

No omitted physical checks are counted as passing, and no synthetic fixture result is represented as a trained-model benchmark.
