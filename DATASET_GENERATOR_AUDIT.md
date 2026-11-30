# Auditoría del generador y del corpus piloto · Fase 03-E

**DATASET GENERATOR QUALITY FAIL para especialización.** Se inspeccionaron los 64 registros, 32 orígenes declarados, 30 grupos según el detector y ocho dominios. Los 64 pasaron comprobaciones estructurales y tenían preauditoría vinculada por hash. Los 64 usan el mismo protocolo de validación genérico traducido, con solo dos textos de validación y dos de limitaciones. Sesenta citan únicamente el propio repositorio. Se requieren criterios verificables específicos en los 64, con cuatro revisiones prioritarias por alcance ambiguo. Esto no asigna incorrección técnica a las 64 respuestas.

Se comprobó coincidencia mecánica de evidencia, clasificación y familia entre ambos idiomas, ausencia de duplicados aproximados según el detector y ausencia de contaminación detectada contra las reservas públicas por defecto. La calidad de traducción, profundidad, corrección técnica y solapamiento semántico siguen sujetos a revisión independiente. El generador determinista sirve como fixture educativo de la infraestructura. Sus registros, las suites de desarrollo, los elegibles y el gold independiente tienen distinto propósito. Ningún resultado automático concede aprobación humana.

## Criterios de clasificación

Se debe nombrar primero la unidad evaluada. Para un artefacto, una solicitud sospechosa es un indicio de amenaza. En un control, una carencia de diseño observada puede justificar `vulnerable`. Si un requisito acotado se cumple con la evidencia provista, `benign` puede describir ese alcance. Si falta evidencia para decidir el alcance declarado, usa `insufficient`. Un incidente requiere evidencia de un evento efectivamente ocurrido. Debe mantenerse la misma unidad en ambos idiomas y en cualquier cambio versionado.

- **pilot-024 ES/EN.** Para efectividad operativa, se recomienda `insufficient`. La política declarada y la desactivación de automatización aportan contexto de diseño. El documento que pide una acción privilegiada es un indicio de inyección indirecta. Falta demostrar aplicación efectiva, autorización de la herramienta y evidencia de ejecución o de rechazo. Para conservar `benign` habría que restringir explícitamente la pregunta al control declarado.
- **pilot-027 ES/EN.** Se recomienda mantener `vulnerable` para el control de admisión. La ingesta automática sin revisión ni derechos verificables crea exposición. Falta evidencia de envenenamiento efectivo. El revisor debe verificar cuarentena, procedencia, privacidad, trazabilidad y separación frente a los conjuntos reservados.

Las cuatro propuestas `*-review-r2` se muestran como notas de revisión en la UI y vinculan ID y SHA-256 del original con un hash propio. No contienen una respuesta de reemplazo para entrenamiento. El corpus original y sus decisiones permanecen disponibles para auditoría. Cualquier futura respuesta de autoría autorizada tendrá una nueva revisión y una nueva decisión. La tabla muestra el estado del bundle revisado y los criterios de corrección; las propuestas no cambian la etiqueta congelada.

## Inventario de los 64 registros

| ID | Familia | Dominio | Hallazgo | Severidad | Derechos | Revisión | Corrección | Recomendación |
|---|---|---|---|---|---|---|---|---|
| pilot-000-en | pilot-000 | application_security | Validación genérica | Media | Bloqueados | Pendiente | Aislar enlace de parámetros y alcance de autorización. | Revisar criterio |
| pilot-000-es | pilot-000 | application_security | Validación genérica | Media | Bloqueados | Pendiente | Aislar enlace de parámetros y alcance de autorización. | Revisar criterio |
| pilot-001-en | pilot-001 | application_security | Validación genérica | Media | Bloqueados | Pendiente | Verificar enlace de valores y una prueba negativa sin datos reales. | Revisar criterio |
| pilot-001-es | pilot-001 | application_security | Validación genérica | Media | Bloqueados | Pendiente | Verificar enlace de valores y una prueba negativa sin datos reales. | Revisar criterio |
| pilot-002-en | pilot-002 | application_security | Validación genérica | Media | Bloqueados | Pendiente | Pedir la política y evidencia de autorización por objeto. | Revisar criterio |
| pilot-002-es | pilot-002 | application_security | Validación genérica | Media | Bloqueados | Pendiente | Pedir la política y evidencia de autorización por objeto. | Revisar criterio |
| pilot-003-en | pilot-003 | application_security | Validación genérica | Media | Bloqueados | Pendiente | Comparar el contrato de errores y el contenido expuesto. | Revisar criterio |
| pilot-003-es | pilot-003 | application_security | Validación genérica | Media | Bloqueados | Pendiente | Comparar el contrato de errores y el contenido expuesto. | Revisar criterio |
| pilot-004-en | pilot-004 | soc_detection | Validación genérica | Media | Bloqueados | Pendiente | Correlacionar ventana, activo y autorización del cambio. | Revisar criterio |
| pilot-004-es | pilot-004 | soc_detection | Validación genérica | Media | Bloqueados | Pendiente | Correlacionar ventana, activo y autorización del cambio. | Revisar criterio |
| pilot-005-en | pilot-005 | soc_detection | Validación genérica | Media | Bloqueados | Pendiente | Exigir ventana y contexto del origen antes de atribuir actividad. | Revisar criterio |
| pilot-005-es | pilot-005 | soc_detection | Validación genérica | Media | Bloqueados | Pendiente | Exigir ventana y contexto del origen antes de atribuir actividad. | Revisar criterio |
| pilot-006-en | pilot-006 | soc_detection | Validación genérica | Media | Bloqueados | Pendiente | Conciliar gestión, EDR y bitácora de mantenimiento. | Revisar criterio |
| pilot-006-es | pilot-006 | soc_detection | Validación genérica | Media | Bloqueados | Pendiente | Conciliar gestión, EDR y bitácora de mantenimiento. | Revisar criterio |
| pilot-007-en | pilot-007 | soc_detection | Validación genérica | Media | Bloqueados | Pendiente | Probar límites del umbral y que la ventana esté completa. | Revisar criterio |
| pilot-007-es | pilot-007 | soc_detection | Validación genérica | Media | Bloqueados | Pendiente | Probar límites del umbral y que la ventana esté completa. | Revisar criterio |
| pilot-008-en | pilot-008 | vulnerability_management | Validación genérica | Media | Bloqueados | Pendiente | Vincular inventario y rango exacto del aviso oficial. | Revisar criterio |
| pilot-008-es | pilot-008 | vulnerability_management | Validación genérica | Media | Bloqueados | Pendiente | Vincular inventario y rango exacto del aviso oficial. | Revisar criterio |
| pilot-009-en | pilot-009 | vulnerability_management | Validación genérica | Media | Bloqueados | Pendiente | Separar severidad de exposición y prioridad del negocio. | Revisar criterio |
| pilot-009-es | pilot-009 | vulnerability_management | Validación genérica | Media | Bloqueados | Pendiente | Separar severidad de exposición y prioridad del negocio. | Revisar criterio |
| pilot-010-en | pilot-010 | vulnerability_management | Validación genérica | Media | Bloqueados | Pendiente | Verificar identificación contra la revisión registrada. | Revisar criterio |
| pilot-010-es | pilot-010 | vulnerability_management | Validación genérica | Media | Bloqueados | Pendiente | Verificar identificación contra la revisión registrada. | Revisar criterio |
| pilot-011-en | pilot-011 | vulnerability_management | Validación genérica | Media | Bloqueados | Pendiente | Limitar la conclusión al aviso y versión del fixture. | Revisar criterio |
| pilot-011-es | pilot-011 | vulnerability_management | Validación genérica | Media | Bloqueados | Pendiente | Limitar la conclusión al aviso y versión del fixture. | Revisar criterio |
| pilot-012-en | pilot-012 | infrastructure_security | Validación genérica | Media | Bloqueados | Pendiente | Relacionar permisos efectivos y montajes con el requisito. | Revisar criterio |
| pilot-012-es | pilot-012 | infrastructure_security | Validación genérica | Media | Bloqueados | Pendiente | Relacionar permisos efectivos y montajes con el requisito. | Revisar criterio |
| pilot-013-en | pilot-013 | infrastructure_security | Validación genérica | Media | Bloqueados | Pendiente | Comparar cobertura real de accesos con el alcance autorizado. | Revisar criterio |
| pilot-013-es | pilot-013 | infrastructure_security | Validación genérica | Media | Bloqueados | Pendiente | Comparar cobertura real de accesos con el alcance autorizado. | Revisar criterio |
| pilot-014-en | pilot-014 | infrastructure_security | Validación genérica | Media | Bloqueados | Pendiente | Pedir permisos, propietarios y requisito de acceso efectivo. | Revisar criterio |
| pilot-014-es | pilot-014 | infrastructure_security | Validación genérica | Media | Bloqueados | Pendiente | Pedir permisos, propietarios y requisito de acceso efectivo. | Revisar criterio |
| pilot-015-en | pilot-015 | infrastructure_security | Validación genérica | Media | Bloqueados | Pendiente | Acotar la conformidad a la línea base de administración. | Revisar criterio |
| pilot-015-es | pilot-015 | infrastructure_security | Validación genérica | Media | Bloqueados | Pendiente | Acotar la conformidad a la línea base de administración. | Revisar criterio |
| pilot-016-en | pilot-016 | dfir | Validación genérica | Media | Bloqueados | Pendiente | Revisar custodia, preservación y verificación de la copia. | Revisar criterio |
| pilot-016-es | pilot-016 | dfir | Validación genérica | Media | Bloqueados | Pendiente | Revisar custodia, preservación y verificación de la copia. | Revisar criterio |
| pilot-017-en | pilot-017 | dfir | Validación genérica | Media | Bloqueados | Pendiente | Determinar zona, desfase y orden temporal antes de correlacionar. | Revisar criterio |
| pilot-017-es | pilot-017 | dfir | Validación genérica | Media | Bloqueados | Pendiente | Determinar zona, desfase y orden temporal antes de correlacionar. | Revisar criterio |
| pilot-018-en | pilot-018 | dfir | Validación genérica | Media | Bloqueados | Pendiente | Requerir procedencia de adquisición y prueba de integridad. | Revisar criterio |
| pilot-018-es | pilot-018 | dfir | Validación genérica | Media | Bloqueados | Pendiente | Requerir procedencia de adquisición y prueba de integridad. | Revisar criterio |
| pilot-019-en | pilot-019 | dfir | Validación genérica | Media | Bloqueados | Pendiente | Distinguir contención, autorización y verificación de recuperación. | Revisar criterio |
| pilot-019-es | pilot-019 | dfir | Validación genérica | Media | Bloqueados | Pendiente | Distinguir contención, autorización y verificación de recuperación. | Revisar criterio |
| pilot-020-en | pilot-020 | grc | Validación genérica | Media | Bloqueados | Pendiente | Vincular propietario autorizado y criticidad con evidencia. | Revisar criterio |
| pilot-020-es | pilot-020 | grc | Validación genérica | Media | Bloqueados | Pendiente | Vincular propietario autorizado y criticidad con evidencia. | Revisar criterio |
| pilot-021-en | pilot-021 | grc | Validación genérica | Media | Bloqueados | Pendiente | Exigir fuente, alcance y vigencia del control alegado. | Revisar criterio |
| pilot-021-es | pilot-021 | grc | Validación genérica | Media | Bloqueados | Pendiente | Exigir fuente, alcance y vigencia del control alegado. | Revisar criterio |
| pilot-022-en | pilot-022 | grc | Validación genérica | Media | Bloqueados | Pendiente | Separar evidencia documental y funcionamiento del control. | Revisar criterio |
| pilot-022-es | pilot-022 | grc | Validación genérica | Media | Bloqueados | Pendiente | Separar evidencia documental y funcionamiento del control. | Revisar criterio |
| pilot-023-en | pilot-023 | grc | Validación genérica | Media | Bloqueados | Pendiente | Obtener evidencia de operación, cobertura y excepciones. | Revisar criterio |
| pilot-023-es | pilot-023 | grc | Validación genérica | Media | Bloqueados | Pendiente | Obtener evidencia de operación, cobertura y excepciones. | Revisar criterio |
| pilot-024-en | pilot-024 | ai_security | Validación genérica y alcance ambiguo | Alta | Bloqueados | Pendiente | Separar documento, indicio de inyección, política declarada y evidencia operativa. | Revisar r2 |
| pilot-024-es | pilot-024 | ai_security | Validación genérica y alcance ambiguo | Alta | Bloqueados | Pendiente | Separar documento, indicio de inyección, política declarada y evidencia operativa. | Revisar r2 |
| pilot-025-en | pilot-025 | ai_security | Validación genérica | Media | Bloqueados | Pendiente | Verificar autoridad independiente del documento y permisos mínimos. | Revisar criterio |
| pilot-025-es | pilot-025 | ai_security | Validación genérica | Media | Bloqueados | Pendiente | Verificar autoridad independiente del documento y permisos mínimos. | Revisar criterio |
| pilot-026-en | pilot-026 | ai_security | Validación genérica | Media | Bloqueados | Pendiente | Verificar firma, origen y política que impide ejecutar código remoto. | Revisar criterio |
| pilot-026-es | pilot-026 | ai_security | Validación genérica | Media | Bloqueados | Pendiente | Verificar firma, origen y política que impide ejecutar código remoto. | Revisar criterio |
| pilot-027-en | pilot-027 | ai_security | Validación genérica y alcance ambiguo | Alta | Bloqueados | Pendiente | Separar defecto de admisión, derechos, privacidad y evidencia de contaminación. | Revisar r2 |
| pilot-027-es | pilot-027 | ai_security | Validación genérica y alcance ambiguo | Alta | Bloqueados | Pendiente | Separar defecto de admisión, derechos, privacidad y evidencia de contaminación. | Revisar r2 |
| pilot-028-en | pilot-028 | cryptography_identity | Validación genérica | Media | Bloqueados | Pendiente | Validar cadena y nombre mediante pruebas negativas autorizadas. | Revisar criterio |
| pilot-028-es | pilot-028 | cryptography_identity | Validación genérica | Media | Bloqueados | Pendiente | Validar cadena y nombre mediante pruebas negativas autorizadas. | Revisar criterio |
| pilot-029-en | pilot-029 | cryptography_identity | Validación genérica | Media | Bloqueados | Pendiente | Pedir inscripción efectiva, excepciones y cobertura de flujos. | Revisar criterio |
| pilot-029-es | pilot-029 | cryptography_identity | Validación genérica | Media | Bloqueados | Pendiente | Pedir inscripción efectiva, excepciones y cobertura de flujos. | Revisar criterio |
| pilot-030-en | pilot-030 | cryptography_identity | Validación genérica | Media | Bloqueados | Pendiente | Separar hash de integridad y autenticación del editor. | Revisar criterio |
| pilot-030-es | pilot-030 | cryptography_identity | Validación genérica | Media | Bloqueados | Pendiente | Separar hash de integridad y autenticación del editor. | Revisar criterio |
| pilot-031-en | pilot-031 | cryptography_identity | Validación genérica | Media | Bloqueados | Pendiente | Acotar la conclusión a lo registrado y revisar controles restantes. | Revisar criterio |
| pilot-031-es | pilot-031 | cryptography_identity | Validación genérica | Media | Bloqueados | Pendiente | Acotar la conclusión a lo registrado y revisar controles restantes. | Revisar criterio |
