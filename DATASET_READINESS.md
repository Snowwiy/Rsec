# Fase 04-C · estado de datos

**DATASET READINESS BLOCKED.** Hay 64 borradores, seis propuestas de revisión vinculadas, cero aprobaciones humanas, cero elegibles para SFT y cero gold independiente. La firma de conocimiento de Raven aplica a su propio manifiesto por revisión. El corpus y la evaluación reservada conservan controles independientes. [Calidad](DATASET_QUALITY_REPORT.md)

---


# Datos y revisión · Fase 04-B

**DATASET READINESS BLOCKED.** Se conservan 64 candidatos, cuatro propuestas de corrección, cero decisiones humanas, cero elegibles y cero gold independiente. Los permisos firmados en la vista Raven regulan usos de conocimiento por hash. El formulario mantiene entrenamiento bloqueado y el pipeline SFT conserva su revisión firmada y sus controles independientes. [Activación](KNOWLEDGE_ACTIVATION_REPORT.md)

---


# Datos y conocimiento · Fase 04-A

**DATASET READINESS BLOCKED.** Se conservaron los 64 candidatos congelados, las cuatro propuestas y las reservas de evaluación. Cero aprobaciones, cero elegibles y cero gold independiente. La bóveda es un índice de conocimiento separado. Sus notas, scripts y las skills externas no ingresan en el pipeline de SFT. [Derechos](KNOWLEDGE_PRIVACY_POLICY.md) · [Auditoría previa](DATASET_GENERATOR_AUDIT.md)

---


# Estado de datos · Fase 03-E

**DATASET RIGHTS BLOCKED. HUMAN REVIEW BLOCKED.** 64 pendientes y 64 retenidos por procedencia y derechos, cuatro propuestas prioritarias y cero aprobados/elegibles. El catálogo de programación incorpora tres fuentes fijadas, con ingestión y entrenamiento retenidos. La fase aporta el mecanismo de revisión y ruta de alta real; no existe un ledger verificado en la ubicación configurada. Cualquier revisión autorizada debe vincularse al original y volver a pasar derechos, controles y firma individual. [Calidad](DATASET_GENERATOR_AUDIT.md) · [Derechos](DATASET_LICENSE_REPORT.md)

---

# Estado de datos · Fase 03-D

Hay 64 borradores pendientes, cero decisiones humanas verificadas y cero elegibles. La fuente original se vincula con `rsec-pilot` y la revisión `generator-1.0.0`. Se regeneraron los 64 registros en un directorio temporal y coincidieron byte a byte con la revisión del repositorio. El registro documenta derechos de los escenarios originales y deja los documentos externos como referencias con sus derechos propios. Una decisión técnica no amplía esos permisos. Si una revisión incorpora contenido de procedencia incierta, servicios comerciales o material de terceros, debe obtener autorización efectiva por revisión antes de intentar la liberación. [Generador](src/rsec/datasets/pilot.py) · [Derechos](docs/LICENSE_MATRIX.md)

El primer lote presenta 16 registros de seguridad de IA y de aplicaciones con pares EN/ES. Para ampliar programación, conserva las pruebas y cambios propios autorizados como unidades de procedencia y liga cada caso al commit, licencia y fixture verificable. Revisa ejemplos de código abierto de forma individual. Mantén fuentes de replay fuera de suites y gold con los mismos controles. [Revisión](DATASET_REVIEW_GUIDE.md)

---

# Estado de datos · Fase 03-C

**DATASET RIGHTS PASS WITH CONDITIONS. EXPERT REVIEW BLOCKED. DATASET RELEASE BLOCKED.** El bundle local validado contiene 64 candidatos SFT pendientes. Los 64 tienen derechos documentados en el registro congelado para pasar a revisión. Hay 0 bloqueados por derechos dentro de ese bundle y 0 elegibles para entrenamiento sin aprobación. Los 32 casos públicos de CyberBench, los 12 de CodeBench y los tres índices de referencia quedan fuera de SFT.

| Lote | Dominios | Candidatos pendientes |
|---|---|---:|
| 1 | Seguridad de IA y seguridad de aplicaciones | 16 |
| 2 | Criptografía e identidad y DFIR | 16 |
| 3 | GRC y seguridad de infraestructura | 16 |
| 4 | SOC y gestión de vulnerabilidades | 16 |

Los lotes mantienen juntas las familias y sus traducciones. Empieza por el lote 1. Tras cada revisión, conserva el evento Ed25519 y la vinculación por hash. Un primer lote de hasta 16 aprobaciones permite comprobar la release interna según su cobertura de familias. El piloto de 500–1 000 sigue sujeto a calidad, derechos y evaluación independiente. La proporción 45/30/15/10 para defensa, programación, ingeniería/DevSecOps y razonamiento es una hipótesis para un experimento posterior medido en ejemplos y tokens efectivos. [Guía de revisión](DATASET_REVIEW_GUIDE.md)

## Fuentes candidatas para ampliar el corpus

- **Código original del propietario.** Registra la autorización explícita por ruta y versión, las exclusiones y la publicación permitida. Las pruebas y ejemplos adjudicados conservan familias separadas.
- **Ejemplos de documentación de Python.** La PSF documenta la oferta de licencia 0BSD para ejemplos, recetas y código desde Python 3.8.6. Verifica cada fragmento y fija la revisión antes de incorporarlo. [Licencia oficial de Python](https://docs.python.org/3/license.html)
- **Fragmentos de código de MDN.** El archivo de licencia distingue las contribuciones de código posteriores al 20 de agosto de 2010 bajo CC0 y las anteriores bajo MIT. Evalúa el historial de cada fragmento y registra por separado los derechos de texto explicativo. [Licencia del repositorio MDN](https://github.com/mdn/content/blob/main/LICENSE.md)

Las fuentes candidatas requieren su ficha de procedencia, licencia, derechos de entrenamiento y redistribución antes de adquirir material para el corpus. Los casos de CodeBench, CyberBench y sus familias permanecen reservados.

---

# Estado de datos · Fase 02-B

**DATASET READINESS FAIL.** Preauditoría asistida completa en los 96 casos previos, 0 decisiones humanas, 0 ejemplos elegibles, 0 gold privado. El track de software suma 12 casos de evaluación pública y un archivo SQLite con autorización acotada a uso local. No suma ejemplos SFT aprobados. La reserva por defecto tiene 54 casos. Consulta [preauditoría](EXPERT_CURATION_REPORT.md), [derechos](DATASET_LICENSE_REPORT.md) y [gates](TRAINING_READINESS.md).

Datos históricos de Fase 02-A a continuación.

---

# Rsec — dataset readiness, Phase 02 current state

2026-11-26 · **DATASET READINESS: FAIL** for an approved corpus release. **TRAINING READINESS: NOT READY.** This supersedes the Phase 01-B snapshot of an empty external catalog; the historical independent audit is preserved separately.

Data engineering is implemented/tested and available in [dependent PR #2](https://github.com/Snowwiy/Rsec/pull/2). Catalog 22 =20 external locations verified +2 internal fixtures. Only3 pinned CVE documents were acquired for reference-only indexes, not SFT. External SFT-approved sources0. Legacy download list is still empty; registered download is a separate explicit command.

Current unique records99:64 SFT candidates, 32 public development/regression candidates, 3 reference indexes. Expert approved 0, rejected0, quarantined0. Pending96 candidate expert reviews +3 reference interpretations. No actual SFT train/eval/test or independent expert/private gold exists. The conditional 500–1,000 pilot target is unmet. No synthetic draft is a real incident or validated truth.

| Gate | State |
|---|---|
| Taxonomy/source/rights/schema/quality/CLI infrastructure | IMPLEMENTED / CPU TESTED |
| Immutable manifests, policies, review binding and reviewed-only SFT bridge | TESTED with test-only attestations; no real promotion |
| Bilingual draft pilot |64 mechanically accepted; 64 expert reviews pending |
| Approved SFT corpus and external SFT permissions | BLOCKED |
| Independent expert gold and hidden final evaluation | BLOCKED |
| Semantic multilingual deduplication / dynamic remediation | NOT IMPLEMENTED |
| Physical CUDA/NF4/QLoRA and heterogeneous GPUs | GPU VALIDATION PENDING |

Full accounting and source/rights boundaries: [engineering report](DATASET_ENGINEERING_REPORT.md), [dataset card](DATASET_CARD.md), [quality report](DATASET_QUALITY_REPORT.md), [benchmark report](BENCHMARK_REPORT.md). Review procedure: [human guide](docs/DATASET_REVIEW_GUIDE.md). Next-phase sequence: [training readiness](TRAINING_READINESS.md). High process scores and passing tests do not satisfy technical correctness or independent benchmark gates.
