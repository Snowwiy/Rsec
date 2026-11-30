# Derechos de conocimiento · Fase 04-A

El inventario privado distingue almacenamiento, consulta, entrenamiento y redistribución por hash. La bóveda conserva cero notas con permiso verificado de consulta y aporta cero ejemplos SFT. Los resúmenes originales de las skills tienen alcance de consulta. El repositorio comunitario se mantiene fijado con su licencia Apache-2.0 y atribución. El material de terceros requiere revisión por ítem. [Política](KNOWLEDGE_PRIVACY_POLICY.md) · [Catálogo](SKILLS_REGISTRY.md)

---


# Derechos de adquisición y entrenamiento · Fase 02-B

La autorización efectiva usa el catálogo del track correspondiente, fijado por hash en cada paquete. Disponibilidad pública y aptitud técnica se registran por separado.

| Entrada | Acceso | Adquisición | Procesamiento | SFT | Redistribuir dataset o pesos | Atribución y límites |
|---|---|---|---|---|---|---|
| SQLite `src/complete.c` en la revisión fijada | Público | Habilitada por SHA-256 | Análisis local de código fuente | Uso local autorizado por la política, sujeto a aprobar los registros | Deshabilitada por política de Rsec | Preservar procedencia y encabezado. El aviso del editor cubre el código entregable y excluye inferencias sobre scripts de build o terceros |
| Ejemplos de documentación Python | Público | Pendiente del ítem y revisión | Pendiente del ítem | Pendiente | Pendiente | PSF-2.0 y 0BSD para ejemplos de código que cumplen el alcance indicado por PSF. No extiende 0BSD a toda la prosa |
| Aportes de programación del propietario o colaboradores | Privado hasta autorización | Aporte explícito | Pendiente de procedencia | Pendiente de autorización por escrito | Pendiente por separado | Identificar autor, alcance y autorización de pesos antes de publicar |
| CVE previamente fijados | Público | Tres archivos | Solo índices de referencia | Deshabilitado | Deshabilitado | Preservar identidad CVE y revisión |
| CodeBench y CyberBench desarrollo | Público | Incluido en repositorio | Evaluación y regresión | Reservado | Código y datos originales de desarrollo según licencia de repositorio | Conservar el aislamiento del entrenamiento |

SQLite se descargó como texto a través del conector autorizado. Sus 12,269 bytes coinciden con el blob de origen y su caché se verificó con el adaptador registrado. El contenido se conservó en `data/raw/software/`, ignorado por Git. El informe solo versiona la evidencia de adquisición. No se generaron ejemplos SFT a partir del archivo. Las políticas originales de ciberseguridad se conservan en el catálogo anterior.

Fuentes primarias: [SQLite Copyright](https://sqlite.org/copyright.html), [archivo exacto de SQLite](https://github.com/sqlite/sqlite/blob/95170adc372e2a3d7ca664c3f3673a5258b0dd78/src/complete.c), [History and License de Python](https://docs.python.org/3/license.html). Evidencia: [software_acquisition.json](audits/phase02b/software_acquisition.json).

Los datos privados y las salidas de asistentes siguen excluidos de la ingesta automática. Una licencia de repositorio no se aplica por defecto a los datasets adjuntos ni a los pesos derivados. Verifica el alcance por ítem antes de importar repositorios completos.
# Procedencia y derechos · Fase 03-E

Los 64 borradores de `rsec-pilot` siguen disponibles para revisión. Su afirmación MIT dentro de una plantilla y la reproducibilidad del generador no acreditan autoría, derechos de terceros ni tratamiento de derivados. Se requiere evidencia por revisión. La política bloquea la aprobación para entrenamiento y el puente SFT aun si existe una atestación antigua en el ledger. Las notas de IA son material de revisión, sin permiso de incorporación al corpus.

Se verificaron presencia, revisión y licencia declarada de tres fuentes oficiales. El catálogo mantiene adquisición, entrenamiento y redistribución deshabilitados hasta comprobar alcance, autoría, avisos y uso de modelos derivados por ítem.

- Go `strings`, revisión `6885bad`, BSD-3-Clause y archivo PATENTS. [Fuente](https://github.com/golang/go/blob/6885bad7dd86880be6929c02085e5c7a67ff2887/src/strings/strings.go) · [Licencia](https://github.com/golang/go/blob/6885bad7dd86880be6929c02085e5c7a67ff2887/LICENSE)
- Rust Core Iterators, revisión `4d91de4`, MIT o Apache-2.0 según alcance y excepciones. [Fuente](https://github.com/rust-lang/rust/blob/4d91de4e48198da2e33413efdcd9cd2cc0c46688/library/core/src/iter/mod.rs) · [MIT](https://github.com/rust-lang/rust/blob/4d91de4e48198da2e33413efdcd9cd2cc0c46688/LICENSE-MIT) · [Apache-2.0](https://github.com/rust-lang/rust/blob/4d91de4e48198da2e33413efdcd9cd2cc0c46688/LICENSE-APACHE)
- TypeScript compiler core, revisión `a5e123d`, Apache-2.0 y revisión de avisos y contenido de terceros. [Fuente](https://github.com/microsoft/TypeScript/blob/a5e123d9e0690fcea92878ea8a0a382922009fc9/src/compiler/core.ts) · [Licencia](https://github.com/microsoft/TypeScript/blob/a5e123d9e0690fcea92878ea8a0a382922009fc9/LICENSE.txt)

Para ampliar el corpus, empieza con código y pruebas originales autorizados. Planea Python, JS/TS y SQL para frontend, APIs, persistencia y depuración; C, C++, C#, Rust, Go, Java y PHP para sistemas, escritorio, arquitectura, backend y errores; PowerShell/Bash para operaciones y CI/CD; HTML/CSS para accesibilidad e interfaces. Fija commits, licencias y atribución de archivos, conserva grupos ES/EN y fuentes de replay separadas del benchmark, y verifica cada cambio en pruebas reproducibles. El corpus mixto aún tiene cero ejemplos aprobados. [Catálogo](data/manifests/software_source_registry.json)

---
