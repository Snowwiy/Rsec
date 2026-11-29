# Goose y conocimiento local · Fase 04-A

Goose 1.54.0 anunció y llamó la extensión MCP de Rsec mediante un proveedor OpenAI-compatible simulado en loopback. El mock recibió la consulta a SQLite, observó el resultado de la herramienta y devolvió la respuesta final. Se usó streaming y sólo se anunció la consulta de skills. La prueba no cargó pesos, no consultó la bóveda y no utilizó el perfil habitual para la sesión.

El lanzador usa un perfil dedicado debajo del índice privado, restringe el endpoint a loopback y limpia el entorno del proceso. Usa `--no-profile` y `--no-session`, excluye extensiones predeterminadas y anuncia sólo las consultas permitidas. El modo predeterminado ofrece tarjetas de skills. El argumento `-PrivateContext` también habilita recuperación desde las revisiones autorizadas del índice. Úsalo únicamente con un endpoint cuya operación sabes que es local. La extensión no se conecta a servicios ni despacha herramientas, y el resultado lleva su marca de contexto no confiable.

```powershell
.\scripts\goose_knowledge.ps1 -GooseExe $GooseExe -Port $LocalPort -Model $LocalModel `
  -Prompt 'Consulta las guías disponibles sobre regresiones de Python.'
```

La conexión física con Inkling queda pendiente de autorización. Las pruebas del adaptador exportado, el perfil pesado y los modelos de embeddings permanecen suspendidas. [Extensiones Goose](https://goose-docs.ai/docs/getting-started/using-extensions/) · [Contrato MCP](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)
