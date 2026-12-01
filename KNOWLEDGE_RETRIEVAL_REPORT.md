# Fase 04-C · precisión y abstención

Se mantuvo FTS5/BM25. El router descarta tarjetas por debajo del 55 % del mejor BM25 positivo de la consulta y conserva la selección por biblioteca, el límite de contexto y las citas por hash. Los vínculos navegan entre notas admitidas en la sesión humana. La recuperación del agente conserva el permiso individual de cada nota enlazada.

| Métrica | Desarrollo histórico, 14 positivas | Segundo conjunto, 10 positivas |
|---|---:|---:|
| Recall@1 | 13/14 | 10/10 |
| Recall@3 | 1,00 | 1,00 |
| Precisión entre resultados devueltos | 73,7 % | 100 % |
| Precision@3 con tres posiciones fijas | 33,3 % | 33,3 % |
| MRR | 0,9643 | 1,00 |
| Citas sintéticas verificadas | 2/2 | 2/2 |
| Negativas con resultados | 0/3 | 0/3 |
| Irrelevantes según referencia / duplicados | 5 / 0 | 0 / 0 |
| Latencia mediana / máxima | 1,347 / 3,903 ms | 1,358 / 4,204 ms |
| Pico de la carga local | 35 MiB | 35 MiB |

En el conjunto de desarrollo, 04-B obtuvo 38,9 % de precisión devuelta, 13/14 en primer lugar y Recall@3 de 1,00. El cambio mide el filtro y la ampliación del catálogo en conjunto. Cada consulta positiva tiene una sola referencia prevista, por eso Precision@3 con denominador fijo limita el máximo a un tercio. El segundo conjunto está separado del ajuste conocido y es pequeño. Ambos usan fixtures de documentos y tarjetas reales. La prueba end-to-end de notas privadas requiere una decisión del propietario; Inkling físico sigue pendiente. [Evaluador](scripts/evaluate_knowledge.py)

---


# Fase 04-B · evaluación de recuperación

El conjunto de 17 consultas contiene 14 positivas y tres negativas. Combina notas sintéticas con las tarjetas verificadas del catálogo real. Incluye SOC, DFIR, detecciones, nube, programación, arquitectura, consultas bilingües y una solicitud ambigua. Las negativas prueban una nota en cuarentena, una sin derechos y una consulta desconocida. [Evaluador](scripts/evaluate_knowledge.py)

| Métrica | Resultado |
|---|---:|
| Recall@3 | 1,00 |
| Primer resultado correcto | 13/14 |
| Precisión entre resultados devueltos | 38,9 % |
| MRR | 0,9643 |
| Citas válidas por hash | 2/2 |
| Casos negativos con resultado | 0/3 |
| Duplicados | 0 |
| Resultados no relevantes según la referencia cerrada | 22 |
| Mediana / máximo | 1,432 / 3,846 ms |
| Memoria residente pico de la carga sintética | 35 MiB |

La relevancia usa una referencia por consulta y la precisión refleja coincidencias colaterales normales con BM25. En la primera corrida una petición de herramienta produjo una coincidencia colateral. Descartar verbos de ejecución de los términos de búsqueda eliminó esa coincidencia. El router conserva esos verbos para identificar intención. Las notas reales siguen a la espera de autorización. La generación de Inkling queda fuera de esta evaluación.

---


# Recuperación local · Fase 04-A

La búsqueda léxica usa SQLite FTS5 y BM25, sin modelo ni GPU. Las pruebas independientes comprueban selección por texto, entidad y metadatos, citas por líneas y hash, deduplicación, vínculos, retirada por edición/borrado y exclusión de material sin permiso. Los resultados reales de la bóveda tienen cero fragmentos autorizados y el catálogo sí sirve cinco tarjetas de consulta. [Inventario](KNOWLEDGE_INVENTORY.md) · [Registry](SKILLS_REGISTRY.md)

La vista HTTP respondió 403 sin la sesión local, 200 tras el enlace de inicio y 200 al abrir una consulta SQLite que devolvió la tarjeta esperada. La revisión de candidatos respondió 200 en la misma instancia. La prueba usa loopback y no transmite contenido privado. La búsqueda offline se probó con ficheros y catálogo locales. [Interfaz](OBSIDIAN_IMPORT_GUIDE.md)

Windows consultó seis notas sintéticas, una referencia esperada por consulta. Acertó 6/6 en posición 1 y verificó los seis hashes y rangos de líneas. Recall@3 fue 1,00 y MRR 1,00. La mediana por búsqueda tras abrir SQLite fue 0,347 ms y el máximo 0,742 ms. El proceso de la fixture alcanzó 23 MiB de memoria privada. Las cinco consultas al catálogo real seleccionaron su tarjeta esperada en posición 1. Estas mediciones son una comprobación funcional con un conjunto pequeño.

La inspección de configuraciones locales encontró un candidato `EmbeddingGemma2Model` sin `auto_map`. Solo se leyó configuración. Licencia aplicable al paquete, versiones del runtime, dimensiones de salida y rendimiento quedan por verificar antes de habilitar un proveedor. El ensayo futuro debe medir Recall@k, Precision@k, MRR, nDCG, fiabilidad de citas, latencia, RAM/VRAM y comportamiento adversarial sobre un conjunto separado. Mantén una condición sin recuperación para las comparaciones posteriores de Inkling. [Arquitectura](KNOWLEDGE_ARCHITECTURE.md)
