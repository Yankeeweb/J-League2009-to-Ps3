# Auditoría detallada de IDs exclusivos PS3

Este directorio documenta la auditoría generada por GitHub Actions y conserva el enlace a su artefacto completo.

## Artefacto original

- Workflow run: [46638708549 — Audit exclusive player IDs](https://github.com/Yankeeweb/J-League2009-to-Ps3/actions/runs/46638708549)
- Artefacto: `exclusive-player-id-audit`
- Archivo: `exclusive-player-id-audit.zip`
- Contenido del ZIP:
  - `ambiguous_ids.json`
  - `deep_summary.json`
  - `historical_359_team_validation.json`
  - `ps3_only_303_crosswalk.csv`
  - `ps3_only_303_deep.csv`
  - `summary.json`
  - `summary.txt`

Para descargarlo, abrir el enlace de la ejecución, desplazarse hasta **Artifacts** y seleccionar `exclusive-player-id-audit`. El artefacto figura con vencimiento el **31 de diciembre de 2026**.

## Qué contiene

La auditoría reúne el inventario corregido de futbolistas y marcadores reservados, la correspondencia de los 303 IDs exclusivos de PS3, los cruces con `unnamed_1160` y `unnamed_1163`, los candidatos de ID alternativo, el análisis del jugador ambiguo A. RUBAIH y la validación de los 359 IDs históricos frente a las plantillas y `Teams.csv`.

## Reproducibilidad y alcance

El ZIP es el resultado producido por la ejecución indicada arriba. Los binarios de referencia se analizaron en modo de solo lectura. Los CSV son resultados de auditoría; no constituyen autorización para modificar automáticamente EDIT01 ni para activar equivalencias en el importador.

La descarga del ZIP no se copia como archivo binario dentro del árbol Git mediante este commit; se conserva el enlace verificable al artefacto original de Actions. Así se evita sustituirlo por una reconstrucción incompleta o por datos transcritos manualmente.
