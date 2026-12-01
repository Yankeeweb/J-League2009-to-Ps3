# Diseño propuesto: manifiesto v2 para correspondencias de IDs alternativos

Estado: diseño técnico, no implementado en el importador.  
Rama: fix/puente-masivo-ps3-pc  
Fecha: 2026-12-01

## 1. Por qué hace falta una versión 2

El manifiesto actual y el importador se basan en PID literal. Eso no distingue:
- el PID de origen PC;
- el PID primario de destino PS3;
- una copia alternativa PS3 que puede compartir el PID de PC.

En los 30 pares auditados:
- los 30 PIDs PC existen también como registros alternativos en EDIT01 PS3;
- los 30 PIDs PS3 primarios existen en EDIT01 PS3 y en unnamed_1160;
- los 30 pares coinciden en los 26 atributos en las dos bases PS3;
- los 30 PIDs PC tienen una referencia en la plantilla PC;
- los 30 PIDs PS3 primarios tienen una referencia en la plantilla PS3;
- solo 9 copias alternativas PS3 tienen también referencia de plantilla;
- en esos 9 casos, la referencia PC y la referencia de la copia alternativa PS3 coinciden exactamente en equipo, posición y dorsal.

Por lo tanto, un emparejamiento literal PC PID → PS3 PID puede actualizar la copia alternativa sin actualizar el registro primario que usa la plantilla PS3 en 21 casos.

## 2. Estructura de datos propuesta

Cada entrada debe separar los espacios de IDs y las ranuras físicas. Ejemplo ilustrativo:

~~~json
{
  "schema_version": 2,
  "status": "candidate_review",
  "source": {
    "edition": "PES2009_PC",
    "pid": 67137,
    "slot": 4775
  },
  "target": {
    "edition": "WE2009_PS3",
    "primary": {
      "pid": 1601,
      "slot": 212
    },
    "mirror_candidate": {
      "pid": 67137,
      "slot": 5066,
      "active_roster_match": false
    }
  },
  "evidence": {
    "pid_delta": 65536,
    "stats_match_26_of_26": true,
    "pc_fake_player": true,
    "blocks_1163": [],
    "pc_roster_refs": [],
    "ps3_primary_roster_refs": [],
    "ps3_mirror_roster_refs": []
  },
  "policy": {
    "copy_stats_to_primary": false,
    "copy_stats_to_mirror": false,
    "preserve_names": true,
    "preserve_rosters": true,
    "manual_approval_required": true
  }
}
~~~

Los valores del ejemplo no son una autorización de escritura. Todas las entradas reales deben generarse desde el manifiesto y los binarios auditados, no copiarse a mano.

## 3. Clasificación de los 30 pares

### A. Destino primario

Para los 30 pares, el candidato principal de destino es el registro PS3 identificado por el nombre real y el PID primario del manifiesto. Es el registro que actualmente tiene una referencia de plantilla PS3.

### B. Destino espejo opcional

Solo 9 pares tienen una copia alternativa PS3 que permanece activa en una plantilla, y su referencia coincide exactamente con la del registro PC:
- VITTEK / VALZZAK
- RICHARD DUFFY / RINARD TAFFY
- ZAYATTE / ZALOOM
- IBRAHIMA SONKO / SORIN
- MANUCHO / MARIDIO
- K. CISSE / KAMOLOSILAH
- A. SIDIBE / ARMOSITON
- M. MORENO / MAVELA MOGELO
- M. EDU / EZLO

En esos nueve casos se puede registrar un candidato espejo, pero la propagación debe seguir desactivada hasta decidir cómo mantener ambas copias.

En los otros 21 casos, la copia alternativa PS3 existe como registro, pero no está referenciada por la plantilla PS3 actual. No debe convertirse automáticamente en destino espejo.

## 4. Reglas de importación propuestas

Cuando se implemente, el importador debería:

1. Resolver el origen por (edición, PID, slot), no por PID compartido.
2. Resolver el destino primario por (edición, PID, slot).
3. Verificar que el PID almacenado en cada slot sigue siendo el esperado.
4. Copiar únicamente el bloque de 26 atributos +0x76..+0x8F, usando la conversión PC↔PS3 ya reconstruida.
5. Mantener intactos los nombres, nombres de camiseta, IDs, caras, pelo, nacionalidad, posiciones y demás bytes no validados.
6. No modificar plantillas ni dorsales.
7. Permitir un destino espejo solo cuando la entrada lo indique expresamente y se haya aprobado manualmente.
8. Rechazar el proceso si cambiaron los hashes de origen/destino, los slots, el PID esperado o el CRC.
9. Escribir sobre una copia temporal, verificar CRC y estructura, y reemplazar el destino solo mediante la operación transaccional aprobada.

## 5. Validaciones obligatorias del manifiesto v2

- Unicidad de source.pid y source.slot.
- Unicidad de target.primary.pid y target.primary.slot.
- Correspondencia exacta entre PID declarado y PID leído del slot.
- Ninguna colisión interna de slots o PIDs en el manifiesto.
- Coincidencia de 26 atributos en la auditoría de referencia.
- Si existe mirror_candidate, verificar que su PID sea el PID alternativo PC y que el slot PS3 contenga ese PID.
- Si se solicita espejo, verificar que las referencias de plantilla PC y PS3 alternativa coincidan en equipo, posición y dorsal.
- manual_approval_required debe permanecer verdadero hasta que se complete una prueba controlada.

## 6. Límites de validación

- La CI verifica los 26 atributos en los 30 pares.
- En consola PS3 solo se ha validado individualmente Attack (YAMASE 73→74). Los otros 25 atributos todavía necesitan validación real individual.
- La coincidencia de 26 atributos, el delta ±65.536 y los nombres parecidos no prueban por sí solos identidad deportiva en todos los modos.
- Los nombres y las referencias de plantilla pueden variar entre PC, PS3 y unnamed_1160.
- Este diseño no modifica el importador, los EDIT01 ni los datos originales.

## 7. Decisión de seguridad

**No activar el manifiesto v2 todavía.** Primero debe generarse desde el validador, revisarse como tabla de 30 entradas y probarse con un único jugador sobre copias. La escritura masiva permanece deshabilitada; DRY_RUN=True y ALLOW_OVERWRITE=False se mantienen como valores obligatorios.


## 8. Tabla candidata y validación automatizada

Se creó [alias_crosswalk_v2_candidate.csv](alias_crosswalk_v2_candidate.csv) con 30 entradas, slots PC y PS3 separados, destino primario y slot alternativo PS3 candidato. Todas las filas permanecen en estado candidate_review y write_enabled=false.

La validación comprueba PID y slot contra ambos EDIT01, referencias de plantillas, correspondencia espejo y unicidad separada de IDs y slots. Resultado: 30 filas correctas, 9 espejos activos, 9 coincidencias exactas PC↔PS3 para el espejo, cero escrituras habilitadas y cero fallos.

Workflow: https://github.com/Yankeeweb/J-League2009-to-Ps3/actions/runs/46657361320
