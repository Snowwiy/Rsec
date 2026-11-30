# Fase 04-C · revisión de familias y material original

Los 64 registros congelados conservan identificadores, textos, hashes e historial. Se revisaron las recomendaciones de las familias 024 y 027 y se añadieron dos notas de revisión para la familia 031. La evidencia declarada en 031 permite discutir controles registrados, pero queda pendiente acreditar la autorización de una firma concreta, la revisión firmada y su revocación. Las seis propuestas ES/EN enlazan por hash a cada revisión y permanecen en la cola humana.

Una ampliación posterior del corpus necesita artefactos propios autorizados, documentación primaria por ítem, código y pruebas reproducibles, y una mezcla que incluya programación y razonamiento. Raven, las guías y el Toolkit conservan permisos independientes. [Preparación](TRAINING_READINESS.md)

---


# Datos vigentes · Fase 02-B

64 candidatos SFT y 32 de CyberBench aceptados para revisión. Las 96 preauditorías señalan cambios de evidencia o redacción sin modificar originales. Doce casos nuevos de CodeBench aportan seis familias bilingües de desarrollo. La curación SFT comparó 64 candidatos contra 54 reservas sin coincidencias señaladas por los mecanismos deterministas. No se ejecutó un modelo semántico sobre el corpus.

Elegibles SFT 0, aprobados humanos 0, cuarentenas/rechazos reales 0. Pilot B y C dependen de la revisión y de fuentes disponibles. El archivo de referencia de SQLite verificado no se convirtió en un ejemplo. Para el detalle por fila consulta [preauditoría](EXPERT_CURATION_REPORT.md) y [derechos](DATASET_LICENSE_REPORT.md).

Datos de Fase 02-A a continuación.

---

# Dataset quality report · Phase 02

**Corpus release verdict: FAIL.** Mechanical validity is implemented; expert technical review remains absent. [Machine-readable current accounting](data/manifests/dataset_readiness.json).

| Observation | Actual result |
|---|---|
| SFT candidates processed / structurally accepted | 64 / 64 |
| Expert-approved SFT | 0 |
| Pending SFT review | 64 |
| Public benchmark/regression candidates / pending | 32 / 32 |
| Knowledge reference indexes / interpretation pending | 3 / 3 |
| Rejected / quarantined in actual corpus | 0 / 0 |
| Real human review decisions / expert gold | 0 / 0 |
| Default reserved cases / linked SFT candidates | 42 / 0 |
| Current SFT train/eval/test | 0 / 0 / 0; no release files |
| Independent reproduced pilot manifest | Identical SHA-256 in two fresh bundles |

All 96 candidate conversations are draft synthetic scenarios and retain expert-review-required states after deterministic checks. The three reference indexes have verified pinned input identity, but no affected-version/content interpretation approval. No negative test, repeated pipeline execution or legacy fixture inflates the 99 unique record count.

## What the automated checks establish

Strict schema/roles/booleans, allowed taxonomy, known source/revision/reference, declared use permission, normalization, duplicate/family/code/translation checks, registered identifier claims, response JSON consistency, length/repetition checks and narrow secret/PII/poison screening passed for the controlled corpus. The 500–1,000 high-quality pilot target is unmet. Its 64 drafts have equal domain/language breadth and fundamental/intermediate difficulty only, rather than the future training proportions.

Process dimensions are inspectable per row in `quality_observations.jsonl` in the ignored immutable curation bundle. Technical correctness and remediation verification are null, not automatically perfect scores. Reference presence and valid URLs are not evidence that an answer follows from its sources. Severity/affected versions, causal reasoning, correct remediation and professional Spanish require expert inspection.

Adversarial tests verify invalid schema/rights/reference rejection, secret/PII quarantine without plaintext, bad attestations, forged expert flags, duplicate reviewers, tampered content/policy/manifests even after checksum recomputation, translation/code overlap, missing/partial reviews and similarity resource limits. The actual SFT bridge/TRL target masks are checked in CPU integration tests using clearly test-only attestations. These do not certify the real corpus.

## Residual blockers

No approved SFT examples or independently expert-authored/adjudicated gold. No externally sourced SFT permission decision. No semantic universal dedupe/translation or hallucination detector. No isolated dynamic remediation runner. Human identities are not authenticated by the local attestation schema. Public development benchmark case-rating aggregation does not yet bind a model prediction. Small scenarios omit advanced/expert code depth and many subcategories/languages. Shared generator authorship prevents claims of independent expert benchmark construction.

Zero quarantine/rejects reflects a small controlled input and does not prove that real untrusted inputs are safe. Rights, privacy, technical review and independence gates remain mandatory even with high test coverage. See [review procedure](docs/DATASET_REVIEW_GUIDE.md).
# Calidad del corpus · Fase 03-E

Se auditaron 64/64 borradores y sus 32 orígenes bilingües; 64 requieren mejorar la validación y cuatro requieren corrección prioritaria de alcance. Pasaron esquema, referencia registrada y coincidencia mecánica ES/EN. La auditoría documenta criterios técnicos y de privacidad por caso y conserva la valoración semántica pendiente. Los hashes del generador y el benchmark congelado conservan su función histórica. [Inventario de 64 registros](DATASET_GENERATOR_AUDIT.md)

---
