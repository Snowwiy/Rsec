# Importar y actualizar Raven’s Memory

Desde 04-B la revisión individual se realiza en la interfaz firmada. El manifiesto de archivo de esta página se mantiene para instalaciones legadas y pruebas. Las decisiones por revisión vigentes de la interfaz se almacenan en SQLite. [Abrir la cola de revisión](KNOWLEDGE_REVIEW_GUIDE.md)

Ejecuta desde la raíz de Rsec con su Python aislado y SQLite 3.42 o posterior con FTS5. Introduce la ruta autorizada cuando se solicite. La fuente se abre en solo lectura y la base queda en `.rsec-local/knowledge/index.sqlite3`, en un directorio ignorado por Git.

```powershell
$Vault = Read-Host 'Ruta local autorizada de Raven’s Memory'
$Python = '.\.rsec-local\windows-venv\Scripts\python.exe'
& $Python -m rsec.cli knowledge sync $Vault
& $Python -m rsec.cli knowledge status
```

El primer inventario de la estación ya existe. El borrador privado de derechos está en `.rsec-local/knowledge/rights-draft.json`. Una instalación nueva lo puede preparar con `& $Python -m rsec.cli knowledge rights-draft`. Conserva los campos `path` y `sha256`. Revisa cada nota, documenta procedencia y licencia y marca `storage` y `private_rag` solo para las revisiones con ambos permisos. Conserva `training` y `redistribution` en falso si no hay evidencia independiente. Guarda la revisión del manifiesto dentro del directorio privado.

```powershell
& $Python -m rsec.cli knowledge sync $Vault --rights .rsec-local/knowledge/rights-draft.json
& $Python -m rsec.cli knowledge search 'procedencia de evidencias' --source raven
```

Para sincronizar de nuevo usa el mismo comando y manifiesto. El manifiesto omitido retira todos los permisos de recuperación para ese sincronizado. Un hash nuevo requiere revisión nueva. Si Obsidian aún escribe la nota y cambia durante la lectura, espera a que termine y repite. Ante una actualización fallida la transacción anterior queda disponible. Para recuperar una versión anterior aplica una copia autorizada de esa versión mediante el historial del propietario y vuelve a sincronizar con los derechos de su hash. El índice no guarda una copia histórica recuperable del contenido retirado.

Una copia ZIP de hasta 24 MiB se lee sin extraer archivos al disco. Se rechazan rutas ambiguas o peligrosas, entradas enlazadas o cifradas y expansiones fuera de presupuesto. RAR requiere una carpeta creada explícitamente por el propietario fuera de la bóveda original. Selecciona esa carpeta en una instalación que todavía no esté vinculada a la fuente activa.

```powershell
& $Python -m rsec.cli data review-ui data/processed/pilot-review-1 --port 8765 --preaudit audits/phase02b/candidate_preaudit.jsonl --knowledge --open-browser
```

La interfaz añade un panel con búsqueda, referencias internas, skills, herramientas, fuentes y hardware. El botón Corpus SFT abre la revisión existente. Para registrar decisiones reales usa también las opciones firmadas de la guía del revisor. [Privacidad](KNOWLEDGE_PRIVACY_POLICY.md) · [Revisión firmada](REVIEWER_SECURITY.md)
