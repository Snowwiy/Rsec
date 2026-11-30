# Fase 04-C · revisión operativa y contadores

| Unidad | Resultado comprobado |
|---|---:|
| Markdown detectados / en cola | 292 / 290 |
| Pendientes / cuarentena / excluidos | 218 / 72 / 2 |
| Notas autorizadas / recuperables / cuarentenas resueltas | 0 / 0 / 0 |
| Vínculos resueltos / no resueltos | 983 / 483 |
| Mapas MOC / notas admitidas sin vínculos | 18 / 16 |
| Duplicados exactos Markdown / Python / cruce de extensiones | 0 / 14 / 1 |
| Skills comunitarias inventariadas / revisadas en alcance / consultables | 818 / 44 / 34 |
| Skills comunitarias bloqueadas / pendientes | 114 / 670 |
| Guías originales de software consultables | 47 |
| Python inventariado / candidato / prioritario | 196 / 137 / 13 |

Los 15 duplicados anteriores eran 15 entradas adicionales en una sola familia de 16 archivos vacíos, con un cruce de extensiones. Se conservaron los originales. El contador de 206 agregaba 110 skills bloqueadas, 72 Markdown en cuarentena y 24 Python con cuarentena previa. Los dos contadores antiguos de 51 y 45 agregaban 28 revisiones de alcance más 23 guías y 22 resúmenes defensivos más 23 guías respectivamente. El panel muestra las unidades separadas. El índice sigue deduplicando fragmentos recuperados.

Las siete prioritarias se marcaron, en orden, con dos temas de evidencia digital, uno de ingeniería de datos, uno de DFIR, uno de ingeniería de detecciones, uno de ingeniería de software y otro de DFIR. El alcance para firmar se muestra aparte. Las correcciones manuales quedan vinculadas al hash y no amplían competencias. En cuarentena se observaron 46 notas con literales de dirección, incluidas 5 con rangos de documentación, 16 con rangos privados sin contexto confirmado, 10 con direcciones globales sin contexto confirmado, 24 de uso especial y 3 con sintaxis IPv4 inválida. Los recuentos se superponen. Cuatro notas conservan coincidencias sintácticas de credenciales. El cribado encontró un candidato para una vista derivada con direcciones de documentación reemplazadas. Las 72 notas originales conservan su estado.

La preparación determinista de las siete revisiones inspeccionó el contenido local sin exportarlo. Entre los puntos a revisar manualmente se marcaron modificación de archivo, autenticación de manifiesto, validación de esquema, deriva y precisión temporal, reproducibilidad y errores parciales. Una señal textual no acredita exactitud. Los informes por SHA-256 están en el almacenamiento privado; las lecturas de preparación llegaron a 39 MiB residentes.

### Fuentes para contrastar las revisiones

- Distingue observación, hipótesis y conclusión. Una fecha de modificación de Shimcache debe interpretarse según Windows, artefacto y parser. La ejecución requiere corroboración independiente. [Guía de respuesta de Microsoft](https://cdn-dynmedia-1.microsoft.com/is/content/microsoftcorp/microsoft/final/en-us/microsoft-brand/documents/IR-Guidebook-Final.pdf#page=8) · [File Times](https://learn.microsoft.com/en-us/windows/win32/sysinfo/file-times)
- SHA-256 verifica contenido respecto de un digest de referencia. Documenta custodia, autenticidad y protección del anclaje por separado. [FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final) · [NIST SP 800-86](https://csrc.nist.gov/pubs/sp/800/86/final)
- Conserva evento original, identidad, procedencia y versión al mapear un esquema. Contrasta campos con OCSF o ECS antes de declarar interoperabilidad. Para detecciones conserva fixtures positivos y negativos y separa sintaxis de eficacia. [OCSF](https://schema.ocsf.io/) · [ECS](https://www.elastic.co/guide/en/ecs/current/ecs-reference.html) · [Sigma](https://sigmahq.io/sigma-specification/specification/sigma-rules-specification.html)
- Las versiones de referencia son OWASP Top 10 2025 y API Security Top 10 2023. Las listas orientan el riesgo. En material derivado comprueba la licencia CC BY-SA aplicable y su atribución. Verifica condiciones específicas para Cheat Sheets y documentación AWS. Para ATT&CK aplica el aviso y licencia de MITRE. Trata las afirmaciones sobre GTG-1002 como análisis atribuido al proveedor informante y conserva incertidumbre. [OWASP](https://owasp.org/projects/top-ten/) · [OWASP API](https://api-security.owasp.org/) · [Cheat Sheets](https://github.com/OWASP/CheatSheetSeries) · [MITRE](https://attack.mitre.org/resources/terms-of-use/) · [AWS](https://aws.amazon.com/compliance/shared-responsibility-model/) · [Anthropic](https://www.anthropic.com/news/disrupting-AI-espionage)

La autorización de las notas requiere el registro del propietario. [Guía gráfica](KNOWLEDGE_REVIEW_GUIDE.md)

---


# Activación de conocimiento privado · Fase 04-B

| Estado | Resultado |
|---|---:|
| Markdown inventariados | 292 |
| Pendientes de revisión | 218 |
| Prioritarios preparados | 7 |
| En cuarentena | 72 |
| Excluidos por política | 2 |
| Registros sin cambio tras verificar SHA-256 | 486 |
| Decisiones humanas verificadas sobre la bóveda | 0 |
| Notas autorizadas e indexadas para recuperación | 0 |
| Cuarentenas resueltas | 0 |

Las siete notas del primer lote se localizaron en la fuente autorizada y su revisión SHA-256 se volvió a comprobar. Las siete tienen marca de borrador. Ninguna declara autoría y en ninguna se detectaron enlaces HTTPS admitidos. Los resúmenes se forman en el equipo para la sesión local. Los juicios sobre exactitud técnica, autoría y derechos siguen pendientes del propietario. La ruta y el contenido se conservan en el equipo.

La auditoría local de cuarentena completó 72 lecturas. Las categorías se superponen: 46 literales de dirección, 37 posibles identificadores numéricos, 22 notas con marcadores de ejemplo, cinco posibles contactos, cuatro coincidencias sintácticas de credenciales y cuatro marcas de privacidad o cliente. Estas señales ayudan a priorizar y requieren verificación contextual. Se conservó el bloqueo original incluso cuando aparecía un marcador de ejemplo. El manifiesto de motivos contiene identificadores hash y códigos fuera del repositorio. La auditoría llegó a 36 MiB de RAM residente y el reescaneo anterior a 39 MiB.

La interfaz permite registrar consulta privada y redistribución por separado, pedir sanitización, presentar una copia derivada, bloquear y comentar. La decisión firmada modifica el manifiesto local SQLite y actualiza solo la revisión elegida. Una copia derivada vuelve a pasar el cribado y requiere su propia autorización. El original se mantiene intacto. La recuperación de notas sigue pendiente de decisiones individuales reales. [Guía de revisión](KNOWLEDGE_REVIEW_GUIDE.md) · [Privacidad](KNOWLEDGE_PRIVACY_POLICY.md)
