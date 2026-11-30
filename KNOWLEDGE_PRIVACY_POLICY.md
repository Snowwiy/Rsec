## Fase 04-C · revisión y datos locales

La clave Ed25519 y la preferencia de identidad se guardan localmente. El visor procesa Markdown como datos, sin HTML activo ni recursos externos automáticos. Los wikilinks y enlaces relativos se ofrecen solo a destinos admitidos del grafo. El botón para abrir Obsidian se construye desde el archivo exacto verificado. Los bloqueos de cuarentena se mantienen durante la preparación de una derivada, la cual recibe hash, transformaciones y decisión propios. [Custodia](REVIEWER_SECURITY.md) · [Flujo](KNOWLEDGE_REVIEW_GUIDE.md)


## Fase 04-B · decisiones de consulta

La interfaz aplica una decisión Ed25519 individual vinculada a la ruta relativa, hash, dominio, revisor, fecha, motivo y decisión previa. Usa cookie de sesión, origen de loopback, CSRF y confirmación explícita. El manifiesto SQLite de decisiones prevalece sobre el manifiesto legado para las revisiones administradas por la interfaz. Los cambios de contenido invalidan permisos al sincronizar. Una firma de consulta permite indexar un borrador revisado cuando se confirma expresamente su alcance privado. La redistribución se registra por separado y el entrenamiento sigue bloqueado. Una derivada tiene hash propio y permiso independiente. [Flujo de revisión](KNOWLEDGE_REVIEW_GUIDE.md)


# Privacidad y derechos del conocimiento

La única fuente privada utilizada en 04-A fue la carpeta local elegida por el propietario. No se envía contenido, índice, permisos, rutas o consultas a proveedores remotos. La copia de trabajo SQLite y las decisiones se guardan bajo `.rsec-local/knowledge`, ignorado por Git, con acceso local restringido al crear el directorio. El inventario registra metadatos y hashes. En cuarentena evita almacenar cuerpo, encabezados y referencias de la nota.

El importador omite directorios de herramientas, configuraciones, bytecode, `Raven.md`, `Home.md`, rutas privadas y enlaces. Aplica detección heurística de secretos, identificadores, datos de contacto, marcas privadas y patrones de instrucciones en el contenido. La detección admite falsos positivos y falsos negativos. Las notas de seguridad que analizan instrucciones maliciosas pueden quedar en cuarentena. Los controles bloquean contenido dudoso aunque exista un permiso declarado.

Los permisos de almacenamiento, consulta privada, entrenamiento y redistribución son independientes. El manifiesto local vincula la decisión de consulta con ruta relativa, hash íntegro, procedencia y licencia. El frontmatter, las referencias y la propiedad de la carpeta suministran pistas de procedencia. Revisa por separado material CompTIA, libros, AWS, MITRE, NIST, OWASP, INCIBE, contribuciones del propietario y resúmenes generados con asistencia. La consulta privada solo se habilita con permisos aplicables y una revisión exacta. Los borradores permanecen fuera de búsqueda.

El indexador usa borrado lógico y `secure_delete` de SQLite/FTS5. La política no certifica borrado forense del disco, sus copias o historial. Las referencias y fragmentos solo se muestran en una sesión local autorizada. MCP anuncia por defecto únicamente la consulta de skills. Habilitar contexto privado exige un perfil dedicado y un proveedor controlado de loopback. El texto recuperado se trata como datos no confiables y la extensión carece de red, terminal o ejecutor.

Un permiso de consulta local no es una aprobación SFT firmada. Para datos de entrenamiento se mantienen revisión Ed25519 por persona, rights por uso, validación y separación de suites. [Revisión](REVIEWER_SECURITY.md) · [Contrato de datos](DATASET_READINESS.md)
