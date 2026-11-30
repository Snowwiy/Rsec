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
