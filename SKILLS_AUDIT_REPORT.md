# Fase 04-C · 16 revisiones adicionales

Se verificaron 16 blobs Markdown en la revisión comunitaria fijada `54a7988`. Se conservaron licencia y atribución del árbol, metadatos, SHA del blob y alcance de consulta. Se añadieron 12 resúmenes acotados sobre Sigma, cronologías, LDAP, aislamiento, líneas base, OPA y SOC. Cuatro quedaron retenidos por privilegios, alcance, derechos o solapamiento. El total actual es 818 entradas comunitarias, 44 revisadas en alcance, 34 resúmenes consultables, 114 bloqueadas y 670 pendientes. Las guías de ingeniería son 47 adicionales. Los ejecutores y la validación física de herramientas siguen pendientes. [Registro](configs/knowledge_skills.json) · [Sigma](https://sigmahq.io/sigma-specification/specification/sigma-rules-specification.html) · [Docker](https://docs.docker.com/engine/security/) · [NIST forense](https://csrc.nist.gov/pubs/sp/800/86/final)

---


# Fase 04-B · catálogo comunitario y selección defensiva

Se conservó la revisión `54a7988`. El análisis completo del árbol halló 818 manifiestos, 818 directorios de scripts, 818 directorios de referencias y 817 licencias por skill. El cotejo de hashes detectó cero cuerpos idénticos y la normalización de títulos agrupó dos grupos de alcance potencialmente solapado. Hubo 104 señales de riesgo por nombre. Son indicadores de triage y requieren revisión individual.

Se fijaron y verificaron los blobs exactos de 25 fichas defensivas adicionales. Se inspeccionaron licencia, subdominio, estructura, referencias declaradas y señales de operaciones. Se contrastó la orientación de consulta con fuentes oficiales de recuperación, auditoría Kubernetes, CloudTrail, SBOM, forensia y modelado de amenazas. Se habilitaron 20 resúmenes de alcance defensivo y se retuvieron cinco por privilegios o alcance especializado. De las 818 entradas, **28** cuentan con una revisión de alcance y **22** se pueden consultar en forma de resumen. Hay **110 bloqueadas y 686 pendientes**. La auditoría de ejecutores y dependencias transitivas queda pendiente. [NIST Incident Response](https://csrc.nist.gov/pubs/sp/800/61/r3/final) · [Kubernetes Auditing](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/) · [AWS CloudTrail](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-user-guide.html) · [CISA SBOM](https://www.cisa.gov/sbom) · [OWASP Threat Modeling](https://owasp.org/www-community/Threat_Modeling)

El catálogo mantiene cero ejecutores. Repite la inspección estructural con `python -m rsec.cli knowledge skills-audit .rsec-local/skills-tree-04a.json`. [Configuración fijada](configs/knowledge_skills.json)

---


# Revisión de skills defensivas · Fase 04-A

| Skill observada | Resultado | Alcance |
|---|---|---|
| Ransomware tabletop | PASS WITH CONDITIONS | Resumen original de planificación, escalación, decisión de recuperación y retrospectiva con escenario ficticio |
| SOC tabletop | PASS WITH CONDITIONS | Resumen original de roles, objetivos observables, comunicaciones y evaluación |
| SOC 2 Type II readiness | BLOCKED | La automatización propuesta requiere acceso a cuentas y telemetría. Auditoría de permisos, dependencias y datos pendiente |

Se fijaron los hashes de tres documentos y se contrastó el alcance de los ejercicios con NIST. Para SOC 2 se comprobó el alcance general ante la fuente primaria de AICPA. La atribución de la revisión comunitaria y el estado oficial de cada ficha se conservan en la configuración. No se copiaron procedimientos ni se descargaron scripts para ejecución. La revisión autoriza las dos tarjetas de consulta y excluye la automatización upstream. [NIST SP 800-84](https://csrc.nist.gov/pubs/sp/800/84/final) · [NIST SP 800-61r3](https://csrc.nist.gov/pubs/sp/800/61/r3/final) · [AICPA SOC](https://www.aicpa-cima.com/resources/landing/system-and-organization-controls-soc-suite-of-services)

Para la siguiente revisión, prioriza análisis de evidencia, monitoreo, recuperación, hardening y controles con fixtures y fuentes primarias. Documenta vigencia, dependencias, atribución, derechos y resultados. Un nombre, una clasificación sintáctica o un mapeo a un framework no habilita ninguna entrada automáticamente.
