# Fase 04-C · abrir, leer y firmar

Abre el lanzador desde la raíz de Rsec. La estación ya tiene guardada la ruta autorizada. Una instalación nueva puede guardar su ruta una vez con `.\scripts\workstation.ps1 review -KnowledgeVault $Vault`.

```powershell
.\scripts\Rsec.cmd
```

1. En **Configuración del revisor**, selecciona una identidad existente o registra tu identificador, nombre local y competencias declaradas. Confirma expresamente la creación de Ed25519 si es una identidad nueva. El registro concede revisión individual.
2. Abre cada nota en **Raven y derechos**. Filtra por título, tema, procedencia o estado. La cola conserva las siete prioritarias al inicio. Usa **Abrir documento completo**, las referencias y el apartado técnico. Comprueba el SHA-256 y la fuente con tu contexto local.
3. Documenta autoría y base de uso en la decisión. Autoriza consulta privada y, cuando corresponda, redistribución como permisos separados. Confirma la vista completa y cada decisión. Se ofrece una confirmación adicional para incluir un borrador en consulta privada.
4. Después de autorizar, comprueba la cita en **Knowledge Search**. Usa **Revocar permisos** cuando cambie la base de uso. Tras editar la bóveda, sincroniza el índice para invalidar las revisiones modificadas.
5. Para terminar, usa **Bloquear firma** o **Cerrar sesión y servidor**. El bloqueo conserva la posibilidad de consultar. El servidor también se puede cerrar con Ctrl+C.

La cola distingue tema y competencia exigida. Las siete prioritarias requieren, según la ficha, `dfir`, `soc_detection` o `application_security`. El selector de tema cambia el catálogo local sin ampliar la competencia de firma. En cuarentena se muestran etiquetas de observación. El formulario puede ofrecer un borrador con direcciones de documentación reemplazadas. Revisa los cambios y registra una copia y una decisión separadas.

La versión completa renderiza desde la fuente de solo lectura con comprobación de hash. La navegación Obsidian depende de que el manejador de protocolo esté configurado en Windows. Git conserva únicamente código, fixtures y métricas agregadas. [Custodia](REVIEWER_SECURITY.md) · [Activación](KNOWLEDGE_ACTIVATION_REPORT.md)

---


# Revisar Raven’s Memory desde Rsec

Desde la raíz de Rsec, abre la primera cola con la ruta autorizada. El lanzador abre el navegador en una sesión de loopback. Sin una identidad Ed25519, la sesión sirve para inspeccionar la cola, los hashes y los motivos.

```powershell
$Vault = Read-Host 'Ruta local autorizada de Raven’s Memory'
.\scripts\workstation.ps1 review -KnowledgeVault $Vault
```

Para registrar decisiones, prepara tu identidad una vez según la guía de seguridad. El registro exige los dominios para los que puedas acreditar revisión. El índice actual asigna las siete prioritarias a `application_security`. El flujo de cuarentena sin dominio verificado usa `grc`. Selecciona los dominios conforme a tus competencias. El lanzador utiliza el OpenSSL existente en Git for Windows cuando está disponible.

```powershell
$Reviewers = Read-Host 'Ruta local a reviewers.json'
$Reviewer = Read-Host 'Tu identificador de revisor'
$ReviewerKey = Read-Host 'Ruta local de tu clave Ed25519'
.\scripts\workstation.ps1 review -KnowledgeVault $Vault -Reviewers $Reviewers -Reviewer $Reviewer -ReviewerPrivateKey $ReviewerKey
```

1. Abre **Raven y derechos**. Las siete prioritarias encabezan el primer lote de 12. Usa filtros, siguiente pendiente y el historial para comparar el hash actual con el de decisiones anteriores.
2. Revisa la nota original y comprueba autoría, procedencia, base de uso, riesgos y referencias. Captura la evidencia breve en el motivo. El resumen local y las inferencias del índice ayudan a navegar. La revisión técnica corresponde al revisor.
3. Si la base es suficiente, selecciona **Autorizar recuperación privada**. Para estas siete, confirma también que revisaste el borrador para consulta privada. Autoriza redistribución únicamente si comprobaste ese permiso por separado. El entrenamiento conserva su propio bloqueo.
4. Confirma y guarda **una decisión**. El índice aplica al instante los permisos de esa revisión. Comprueba una cita desde **Búsqueda y dashboard**. Después de editar la bóveda, ejecuta `python -m rsec.cli knowledge sync $Vault` con el Python aislado para invalidar los hashes modificados.
5. En **Cuarentena**, registra motivos sin copiar secretos. Si puedes preparar una copia sanitizada, guarda la versión derivada mediante el formulario y revísala por separado. El cribado del original sigue vigente.

Las decisiones Ed25519 residen en el manifiesto SQLite privado. El historial conserva alcance, fecha, firma y SHA-256. La comparación muestra las revisiones y decisiones conservadas. El índice evita retener texto de versiones originales anteriores. [Alta Ed25519](REVIEWER_SECURITY.md) · [Resultados](KNOWLEDGE_ACTIVATION_REPORT.md)
