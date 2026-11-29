# Arquitectura de conocimiento · Fase 04-A

Rsec-Core conserva Inkling 2 Mini, el respaldo Granite y el pipeline QLoRA. Rsec-Knowledge importa metadatos y fragmentos autorizados de forma manual en una base SQLite privada. Rsec-Skills proporciona tarjetas de consulta seleccionadas por FTS5. Rsec-Guard aplica derechos por revisión, cuarentena, límites de recursos y una frontera MCP de solo lectura. Goose puede consultar esa frontera con un proveedor local aislado. Rsec-Train y las suites independientes conservan sus entradas y requisitos.

| Componente | Componente del repositorio | Contrato |
|---|---|---|
| Obsidian | `rsec.local_knowledge.obsidian` | Lee una carpeta explícita o un ZIP acotado. Conserva ruta relativa y SHA-256 |
| Conocimiento | `rsec.local_knowledge.index` | Fuentes, decisiones, grafo, fragmentos, auditoría de sincronización y recuperación BM25 |
| Skills | `rsec.local_knowledge.skills` | Catálogo fijado y tarjetas explícitamente elegibles |
| Toolkit | `rsec.local_knowledge.toolkit` | Inventario estático sin despacho |
| Agente | `rsec.local_knowledge.mcp` | Consultas acotadas y datos contextuales. Sin red ni ejecutor en la extensión |
| Interfaz | Vista `/knowledge` de la interfaz de revisión | Solo lectura con sesión local. Conserva el flujo SFT firmado |

La ruta de recuperación admite términos técnicos, dominio, fuente, etiqueta y licencia. Las referencias incluyen SHA-256 de nota y fragmento, líneas, licencia y procedencia. El grafo incluye relaciones de ida y backlinks. Los títulos duplicados solo se resuelven con un destino inequívoco. Los saltos de sección y párrafo preservan bloques de código y tablas. Los bloques sin un límite seguro de 3 500 caracteres quedan fuera de FTS y se registran como secciones largas.

La sincronización usa transacciones SQLite sobre disco. Relee cada archivo elegible para detectar cambios reales sin depender de su mtime. Solo reescribe metadatos y fragmentos afectados por contenido, permiso o versión del importador. Si una lectura falla, conserva la transacción anterior. Una nota borrada o un permiso retirado invalida su recuperación siguiente. La deduplicación exacta conserva las citas de origen y oculta fragmentos idénticos en resultados.

La evolución híbrida puede consumir el par inmutable `fragment_sha256` y texto autorizado. Un proveedor de embeddings futuro deberá declarar modelo, revisión, dimensión y métrica, y devolver resultados acotados por el mismo filtro de derechos. Fusionar puntuaciones, reranking y retención de vectores exigen evaluación y reglas de borrado equivalentes. En 04-A funciona la recuperación léxica local. [FTS5](https://www.sqlite.org/fts5.html) · [Evaluación](KNOWLEDGE_RETRIEVAL_REPORT.md)
