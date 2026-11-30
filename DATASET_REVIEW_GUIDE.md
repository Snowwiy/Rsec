# Revisión humana local · Fase 03-E

En la interfaz oscura, selecciona **Corrección → Corrección prioritaria**. Las fichas de las familias 024 y 027 muestran la revisión propuesta, alcance, evidencia por confirmar, SHA-256 del original y hash propio. Solicitar corrección requiere un motivo. Siguiente pendiente conserva los filtros. Las objeciones firmadas y el historial siguen accesibles en el ledger. Los 64 candidatos originales tienen bloqueada la promoción SFT hasta acreditar derechos. [Auditoría](DATASET_GENERATOR_AUDIT.md)

Para revisar usa `workstation.ps1 review -OpenReview -Port 8765`. El alta de identidad sigue siendo voluntaria y requiere que la persona autorice su clave. [Alta local](REVIEWER_SECURITY.md)

---

# Revisión humana local · Fase 03-D

La interfaz muestra el avance, cuatro indicadores, filtros desplegables y navegación entre candidatos. Cada ficha enlaza su versión en español o inglés, presenta la respuesta estructurada, conserva el texto original, resalta código y agrupa referencias, procedencia, licencia, derechos y SHA-256. El historial muestra diferencias por línea y propuestas. [Lanzador](scripts/workstation.ps1)

El lanzador del lote 1 sigue siendo `.\scripts\workstation.ps1 review -OpenReview -Port 8765`. Para registrar una decisión, usa tu identidad Ed25519 existente y marca la confirmación individual. Aprobar, rechazar y solicitar corrección generan eventos distintos, vinculados al registro y la revisión. La vista sin clave permite explorar el corpus. [Registro y firma](REVIEWER_SECURITY.md)

---

# Revisión humana local · Fase 03-C

Desde Windows, abre PowerShell y ejecuta lo siguiente dentro del checkout de Rsec.

```powershell
& .\scripts\workstation.ps1 review -OpenReview -Port 8765
```

La UI abre en `http://127.0.0.1:8765/?batch=1&status=pending`. Presenta 64 candidatos en cuatro lotes de 16. El lote 1 contiene `pilot-024` a `pilot-027` y `pilot-000` a `pilot-003`, cada uno en inglés y español. Empieza por el lote 1 y consulta los filtros de dominio, dificultad, idioma y estado.

Para firmar con una identidad que ya poseas, usa tus rutas y el ID registrados. La clave privada y los eventos se guardan en el área privada. [Alta y custodia de revisión](REVIEWER_SECURITY.md)

```powershell
& .\scripts\workstation.ps1 review -OpenReview -Port 8765 -Reviewers $ReviewerRegistry -Reviewer $ReviewerId -ReviewerPrivateKey $ReviewerPem -ReviewLedger $ReviewLedger
```

La modalidad firmada muestra diferencias entre el original y la propuesta, permite retomar desde el ledger y descarga los eventos firmados desde la UI. Una propuesta de corrección debe convertirse en una nueva revisión identificable antes de una decisión de aprobación. Usa el comando `review-export` para validar y convertir los eventos de una sesión firmada en decisiones de curación.

---

# Revisión humana local · Fase 02-B

Desde la raíz, instala el paquete. Elige destinos nuevos para los bundles. La preauditoría incluida corresponde a los hashes congelados de los 96 registros originales. Puedes reproducirla sin PyTorch.

```bash
rsec data preaudit --input data/pilot/candidates.jsonl benchmarks/rsec_cyberbench/development.jsonl \
  --output reports/preaudit.jsonl
rsec data curate --input data/pilot/candidates.jsonl --version pilot-review-1 \
  --output data/processed/pilot-review-1
rsec data review data/processed/pilot-review-1 --output reports/review-packet.json
rsec data review-ui data/processed/pilot-review-1 --preaudit reports/preaudit.jsonl
```

Abre `http://127.0.0.1:8765`. Con esa invocación puedes leer contenido y fuentes. Para registrar decisiones habilita tu clave local según [REVIEWER_SECURITY.md](REVIEWER_SECURITY.md).

```bash
rsec data review-ui data/processed/pilot-review-1 --preaudit reports/preaudit.jsonl \
  --reviewers data/reviews/reviewers.json --reviewer ID_REAL \
  --private-key data/reviews/private/reviewer.pem --ledger data/reviews/pilot-events
```

En cada registro confirma el razonamiento, evidencia, referencias, licencia y privacidad. Revisa la remediación cuando aplique. Contrasta idioma y dificultad con el problema. Marca una decisión explícita por revisión. Para corregir, guarda una propuesta y compárala con el original. El operador crea un nuevo registro con nuevo ID/revisión y enlaces de familia, para que reciba su propia revisión. Las objeciones bloquean promoción de esa revisión.

```bash
rsec data review-export data/processed/pilot-review-1 \
  --reviewers data/reviews/reviewers.json --ledger data/reviews/pilot-events \
  --output data/reviews/pilot-decisions.jsonl
rsec data curate --input data/pilot/candidates.jsonl --decisions data/reviews/pilot-decisions.jsonl \
  --version pilot-reviewed-1 --output data/processed/pilot-reviewed-1
rsec data validate data/processed/pilot-reviewed-1
```

`review-export --import-events ARCHIVO` valida firmas y hashes de un JSONL autorizado y combina sus eventos con el ledger local para exportar. Conserva por separado los eventos firmados, el registro de revisores y el archivo de decisiones. El bridge existente recibe decisiones normalizadas. Se requiere un segundo revisor activo e independiente para dificultad avanzada o experta, y al menos tres familias aprobadas para crear train/eval/test. Reporta aprobación únicamente tras una decisión real.

Para revisar la suite pública de CyberBench crea otro bundle y reserva los casos de Fase 01 y CodeBench. La suite de entrada no debe reservarse contra sí misma.

```bash
rsec data curate --input benchmarks/rsec_cyberbench/development.jsonl \
  --reserved benchmarks/suite.jsonl benchmarks/rsec_codebench/development.jsonl \
  --version cyberbench-review-1 --output data/processed/cyberbench-review-1
```
