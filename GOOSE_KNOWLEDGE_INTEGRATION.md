# Fase 04-C · alcance de proveedor

El perfil dedicado mantiene el endpoint en IPv4 loopback. El arranque de MCP ofrece consulta pública si el opt-in privado se solicita sin un proveedor OpenAI local coincidente del lanzador. El cliente de ese perfil recibe contexto de consulta con presupuesto y citas. El modo por defecto y un cambio a un proveedor ajeno conservan solo el acceso a tarjetas públicas de consulta. El proceso especializado mantiene CUDA oculto. El consumidor local de MCP sigue siendo parte del perímetro de confianza. [Privacidad](KNOWLEDGE_PRIVACY_POLICY.md)

---


# Fase 04-B · contexto y referencias MCP

El perfil aislado conserva el modo predeterminado de consulta de skills. Con contexto privado explícito, MCP ofrece búsqueda, consulta de referencia por ID firme, modo solo metadatos, selección con presupuesto y un estado del toolkit. Un ID obsoleto o bloqueado deja de resolverse. La interfaz del agente carece de capacidades de modificación de derechos, navegación de archivos, despacho o ejecución. El contexto devuelto se marca como datos no confiables.

Goose 1.54.0 completó una llamada de contexto con un proveedor simulado de loopback. Usó una consulta de frontend y recibió la guía de estado de React. La prueba confirma el contrato local. Inkling físico y la recuperación de notas reales autorizadas siguen pendientes. [Evaluación](KNOWLEDGE_RETRIEVAL_REPORT.md) · [Flujo local](KNOWLEDGE_REVIEW_GUIDE.md)

---


# Goose y conocimiento local · Fase 04-A

Goose 1.54.0 anunció y llamó la extensión MCP de Rsec mediante un proveedor OpenAI-compatible simulado en loopback. El mock recibió la consulta a SQLite, observó el resultado de la herramienta y devolvió la respuesta final. Se usó streaming y sólo se anunció la consulta de skills. La prueba no cargó pesos, no consultó la bóveda y no utilizó el perfil habitual para la sesión.

El lanzador usa un perfil dedicado debajo del índice privado, restringe el endpoint a loopback y limpia el entorno del proceso. Usa `--no-profile` y `--no-session`, excluye extensiones predeterminadas y anuncia sólo las consultas permitidas. El modo predeterminado ofrece tarjetas de skills. El argumento `-PrivateContext` también habilita recuperación desde las revisiones autorizadas del índice. Úsalo únicamente con un endpoint cuya operación sabes que es local. La extensión no se conecta a servicios ni despacha herramientas, y el resultado lleva su marca de contexto no confiable.

```powershell
.\scripts\goose_knowledge.ps1 -GooseExe $GooseExe -Port $LocalPort -Model $LocalModel `
  -Prompt 'Consulta las guías disponibles sobre regresiones de Python.'
```

La conexión física con Inkling queda pendiente de autorización. Las pruebas del adaptador exportado, el perfil pesado y los modelos de embeddings permanecen suspendidas. [Extensiones Goose](https://goose-docs.ai/docs/getting-started/using-extensions/) · [Contrato MCP](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)
