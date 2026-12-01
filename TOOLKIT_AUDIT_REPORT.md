# Fase 04-C · fichas del Toolkit

Se revisaron 13 candidatos prioritarios por AST sobre sus revisiones originales verificadas. Las fichas privadas muestran firmas de entrada, retornos explícitos, tipos de excepción, dependencias, pruebas definidas y señales previas de acceso al sistema. En la inspección acotada de las cabeceras de los 13 no aparecieron señales de licencia. La procedencia legal, el efecto real, las dependencias transitivas y el aislamiento siguen pendientes. Se conservaron 196 Python inventariados, 137 candidatos y cero ejecutores. [Activación](KNOWLEDGE_ACTIVATION_REPORT.md)

---


# Fase 04-B · revisión del inventario Python

Se conservaron los 196 archivos analizados por AST. La vista privada agrupa 137 candidatos que pasaron la sintaxis y el cribado previo y que no se clasificaron como fixture o prueba. Señala 13 para revisión prioritaria de integridad, evidencias, normalización, telemetría e informes. La prioridad combina nombre y ausencia de indicadores estáticos de alto impacto. Entradas, salidas, propósito y efectos efectivos requieren inspección manual. Cero ejecutores y cero módulos privados ejecutados. [Activación y límites](KNOWLEDGE_ACTIVATION_REPORT.md)

---


# Auditoría estática de Raven Toolkit · Fase 04-A

Se localizaron 196 archivos Python, 195 bajo el directorio de scripts señalado, y 55 clasificados como pruebas por nombre. Los 196 pasaron el análisis de sintaxis. Veinticuatro activaron el cribado de privacidad o instrucciones y quedaron en cuarentena. Solo se escribieron metadatos de la revisión en el índice privado.

| Patrones detectados por AST | Archivos |
|---|---:|
| Una o más señales estáticas | 169 |
| Archivos o bibliotecas de archivos | 159 |
| Escrituras | 58 |
| Red o clientes cloud | 10 |
| Carga dinámica o deserialización | 11 |
| Subprocesos | 2 |
| Acceso a credenciales o su entorno | 2 |
| Borrados | 2 |

Los conteos se superponen. Los imports, los aliases básicos, las llamadas y el manejo de excepciones son pistas, con dependencias transitivas, permisos efectivos y revisión manual todavía pendientes. El registro declara campos de entrada, salida, permisos, límites, dependencias, recursos y efectos. Todas las herramientas permanecen deshabilitadas. Se ejecutaron cero módulos de la bóveda y se instalaron cero dependencias de sus scripts.

Cada auditoría posterior requiere procedencia, licencia, revisión de código y dependencias y un fixture sintético aislado sin datos privados, red o shell irrestricto. [Arquitectura](KNOWLEDGE_ARCHITECTURE.md) · [Privacidad](KNOWLEDGE_PRIVACY_POLICY.md)
