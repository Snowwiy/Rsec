# Seguimiento de la estación · Fase 04-A · 2026-11-29

El propietario restableció el perfil de Afterburner. Windows y WSL2 confirmaron **153 W de 170 W** efectivos en la RTX 3060. Windows también informó **80 °C** como temperatura objetivo. El registro de 187 W queda como observación histórica. Las cargas intensivas continúan suspendidas y la causa raíz de WHEA permanece pendiente. [Registro de hardware](HARDWARE_VALIDATION_REPORT.md)

---


# Estabilidad del host · Fase 03-E

**HOST STABILITY BLOCKED. WHEA INCIDENT DIAGNOSIS PASS WITH CONDITIONS.** Se confirmó el Machine Check Exception fatal WHEA-Logger 18 del 28 de noviembre de 2026. Windows informó Cache Hierarchy Error y APIC 5. El registro disponible desde el 1 de octubre incluye tres WHEA 18 anteriores, dos con APIC 6 y uno con APIC 7. APIC identifica un procesador lógico en el contexto del error y no mapea por sí solo un núcleo físico defectuoso. [Arquitectura WHEA de Microsoft](https://learn.microsoft.com/windows-hardware/drivers/whea/)

| Hora local del 28 de noviembre | Evidencia |
|---|---|
| 13:27:55 | Hora previa informada por EventLog 6008 |
| Alrededor de 13:28 | Última operación identificable de Rsec, carga NF4 pread supervisada. El artefacto térmico quedó marcado como interrumpido por la guarda de compromiso. No llegó al optimizador |
| 13:29 | El arranque registró Kernel-Power 41 con BugcheckCode 0, EventLog 6008 y WHEA 18 APIC 5 |
| 14:54:24 | Segundo apagado inesperado informado por otro 6008. El arranque posterior registró Kernel-Power 41 y avisos BTHUSB. En el intervalo consultado no apareció otro WHEA 18 vinculado |

La hora reconstruida por 6008 y las marcas de escritura de Rsec difieren por segundos. El orden exacto entre la detención y el MCE permanece indeterminado. Kernel-Power 41 acredita un apagado inesperado. El MCE confirma una falla de hardware reportada por el procesador. Presión de compromiso, carga, reloj o estabilidad del hardware son líneas de investigación. La causa raíz y la contribución de cada factor siguen sin confirmarse. [Interpretación del evento 41](https://learn.microsoft.com/en-us/troubleshoot/windows-client/performance/event-id-41-restart)

No aparecieron BugCheck, Resource-Exhaustion ni eventos del driver Nvidia en la ventana examinada. Se hallaron avisos de disco 51 del 26 y eventos USB/Bluetooth repetidos, sin vínculo establecido con el MCE. La cuenta local no pudo inventariar Minidump y LiveKernelReports. El journal de WSL2 accesible fue parcial. La RAM actual continúa siendo 32 GiB nominales. En el muestreo inicial el driver reportó 621.40, 215 W efectivos en la RTX 4070 y **187 W** en la RTX 3060 frente a los 153 W documentados anteriormente. El valor de Afterburner debe confirmarse con el propietario antes de la futura autorización y se conservó el ajuste observado.

## Integridad y reanudación

Git pasó `fsck --full --no-dangling`. Coincidieron los hashes de los 12 archivos del manifiesto del checkpoint 50, incluido el adaptador. La inspección NF4 verificó el layout local, 48 bancos de expertos y 144 tensores protegidos. Los dos archivos GGUF del manifiesto estaban presentes. Se comprobó el manifiesto de curación de 64 registros. Se consultaron las cachés y metadatos accesibles de forma acotada. Quedan pendientes hashes integrales de pesos grandes, inspección de volcados y validación de cachés binarias. No se localizó un ledger real en la ubicación configurada por defecto. Las comprobaciones usaron CPU y metadatos.

La reanudación requiere estabilidad revisada por el propietario, autorización expresa y nueva línea base de WHEA, reposo, VRAM, RAM y compromiso. Usa la guardia aprobada por mocks. Si el ensayo inicial de carga es estable, mide secuencias de 128, 256 y 512 en una sola carga. Escala a 1 024 o 2 048 únicamente con margen y sin nuevos WHEA. Conserva aviso térmico 80 °C y detención 85 °C, con detención anticipada ante fallo de telemetría o inestabilidad. [Guardas](MEMORY_PRESSURE_REPORT.md) · [Perfil](INKLING_TRAINING_PROFILE.md)
