# Catálogo local de skills · Fase 04-A

En 04-C el catálogo fijado conserva 818 entradas externas, 44 revisiones de alcance y 34 resúmenes defensivos consultables. El carril independiente de software contiene 47 guías. [Auditoría actual](SKILLS_AUDIT_REPORT.md)

La ampliación de 04-B conserva la revisión fijada. El catálogo actual tiene 818 entradas externas, 22 resúmenes defensivos y 23 guías de ingeniería disponibles. Los datos históricos de 04-A aparecen a continuación. [Auditoría actual](SKILLS_AUDIT_REPORT.md) · [Guías de software](SOFTWARE_KNOWLEDGE_PLAN.md)

Origen comunitario independiente de Anthropic. Revisión fijada `54a798831d2266a3ca61ce68a7acb80b81160d57`, licencia general Apache-2.0 y aviso de autor en LICENSE. En esa revisión no apareció NOTICE independiente en la raíz. El catálogo local guarda nombre del árbol, blob Git, URL, estado y presencia de scripts. Descripción, etiquetas, dominio, referencia oficial, autor, versión, licencia y hash SHA-256 están completos para las tres entradas revisadas. Las demás conservan campos detallados sin verificar. [Repositorio fijado](https://github.com/mukul975/Anthropic-Cybersecurity-Skills/tree/54a798831d2266a3ca61ce68a7acb80b81160d57) · [Licencia fijada](https://github.com/mukul975/Anthropic-Cybersecurity-Skills/blob/54a798831d2266a3ca61ce68a7acb80b81160d57/LICENSE)

| Estado | Conteo |
|---|---:|
| Skills externas inventariadas | 818 |
| Externas con revisión de alcance | 3 |
| Externas disponibles en forma de resumen de consulta | 2 |
| Externas bloqueadas | 105 |
| Externas pendientes | 711 |
| Tarjetas originales de programación disponibles | 3 |
| Scripts o herramientas externas habilitados | 0 |

Con un árbol completo guardado localmente, la operación puede repetirse offline. Verifica el SHA de la respuesta y la ausencia de truncamiento. El registro comprueba también los blobs exactos de las tres entradas revisadas.

```powershell
$Python = '.\.rsec-local\windows-venv\Scripts\python.exe'
& $Python -m rsec.cli knowledge skills-refresh --tree .rsec-local/skills-tree-04a.json
& $Python -m rsec.cli knowledge route 'ejercicio de recuperación' --domain incident-response --limit 3
```

Solo se indexan resúmenes de consulta revisados en el router. Los metadatos de riesgo son preliminares y el estado de consulta no permite comandos. El motivo indica los campos lexicales usados para seleccionar y cada tarjeta incluye fuentes. [Auditoría](SKILLS_AUDIT_REPORT.md)
