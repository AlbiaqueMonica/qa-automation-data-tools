# Especificación funcional y técnica
## `verificar_datos_migracion.py`

### 1. Objetivo

Validar los datos de un archivo de migración contra las extracciones CES y realizar una conciliación opcional contra los registros de rechazos.

El proceso debe identificar registros encontrados, faltantes, duplicados e inconsistencias, generando un reporte general y un archivo con el detalle completo.

### 2. Estructura del proyecto

```text
proyecto/
│
├── verificar_datos_migracion.py
├── config_migracion.json
│
├── extractores/
│   └── Extractor_YYYYMMDDHHMMSS.csv
│
├── modulo_party_customer/
│   ├── CES_INDIVIDUAL_YYYYMMDDHHMMSS.csv
│   └── CES_ORGANIZATION_YYYYMMDDHHMMSS.csv
│
├── tools/
│   ├── csv_utils.py
│   └── migration_report_generator.py
│
└── reportes/
```

### 3. Archivo de migración

- Ubicación: carpeta `extractores/`.
- Patrón: `Extractor_*.csv`.
- Si existen varios, seleccionar el más reciente según el timestamp del nombre.
- Separador: `^`.
- Codificación: UTF-8.
- Todos los identificadores deben conservarse como texto.
- Los nombres de las columnas relevantes serán configurables:
  - Identificador de entidad.
  - Tipo de entidad.

Tipos admitidos:
- `Individual`
- `Organization`

Se debe agrupar la información por tipo de entidad y contabilizar los registros.

**Duplicados en el origen:**

Si un par `(Id_entidad, Tipo_Entidad)` aparece más de una vez:
- Excluir todas sus apariciones del proceso.
- Informarlo en el detalle TXT.
- Comentario: `DUPLICADO EN ARCHIVO DE MIGRACIÓN – EXCLUIDO DEL PROCESO.`

### 4. Validación contra archivos CES

Ubicación: `modulo_party_customer/`.

Archivos esperados:

| Tipo de entidad | Archivo | Campo de búsqueda |
|---|---|---|
| Individual | `CES_INDIVIDUAL_*.csv` | `CONTACT_ID` |
| Organization | `CES_ORGANIZATION_*.csv` | `ORG_ID` |

Seleccionar la extracción más reciente de cada tipo.

La búsqueda debe comparar identificadores como texto, sin conversiones numéricas.

Resultados:

| Coincidencias en CES | Resultado |
|---|---|
| Una | ENCONTRADO |
| Ninguna | FALTANTE |
| Más de una | DUPLICADO |

Si falta alguno de los archivos CES:
- Continuar con el otro tipo de entidad si está disponible.
- Marcar la validación correspondiente como `PENDIENTE`.
- Explicar claramente el motivo.

Ejemplo:

`PENDIENTE – No se encontró CES_INDIVIDUAL_*.csv. No fue posible validar las entidades Individual.`

No contabilizar esos registros como faltantes.

### 5. Conciliación contra rechazos

El archivo de rechazos es opcional.

Formatos admitidos:
- Excel: `*REJECTIONS.xlsx`.
- CSV: `*REJECTIONS.csv`.

Reglas:
- Excel: una única hoja.
- CSV: separador `^`.
- Columnas obligatorias: `ENTITY_ID` y `ENTITY_TYPE`.
- Aceptar encabezados en mayúsculas o minúsculas.
- Conservar los identificadores como texto.

Si existen ambos formatos, generar una alerta y no seleccionar ninguno automáticamente.

Si no existe ningún archivo:
- Omitir la conciliación.
- Informar que no hubo archivo de rechazos.

Si existe, pero está vacío:
- Informar que se encontró un archivo sin registros.

Comparación mediante clave compuesta:

`Id_entidad = ENTITY_ID`

`Tipo_Entidad = ENTITY_TYPE`

Resultados:

| Situación | Resultado |
|---|---|
| Registro faltante en CES y presente en rechazos | RECHAZO ENCONTRADO - A VERIFICAR |
| Registro faltante en CES y ausente de rechazos | SIN RECHAZO |
| Registro encontrado en CES y presente en rechazos | INCONSISTENCIA: PRESENTE EN CES Y RECHAZADO |
| Rechazo sin correspondencia con un registro faltante de migración | RECHAZO SIN CORRESPONDENCIA |

La presencia de un registro en rechazos no significa que el rechazo esté justificado. Su validez deberá verificarse mediante reglas de negocio.

### 6. Registros inválidos

Detectar y excluir del procesamiento:
- Identificador vacío.
- Tipo de entidad vacío.
- Tipo distinto de Individual u Organization.
- Ausencia de columnas obligatorias.

Registrar cada caso en el detalle TXT con su motivo.

Estos errores no deben detener la ejecución completa.

### 7. Reportes

Generar dos archivos por ejecución, ambos con el mismo timestamp.

**Reporte general Markdown**

`reporte_verificar_datos_migracion_YYYYMMDDHHMMSS.md`

Debe incluir:
- Fecha y hora de ejecución.
- Nombre completo y timestamp de cada archivo utilizado.
- Cantidad de registros de migración.
- Totales por tipo de entidad.
- Encontrados, faltantes y duplicados.
- Registros inválidos y duplicados de origen.
- Resultados de conciliación de rechazos.
- Validaciones pendientes y sus motivos.
- Dos ejemplos por categoría con desvíos, cuando existan.
- Nombre del archivo TXT asociado.

**Detalle completo TXT**

`detalle_verificar_datos_migracion_YYYYMMDDHHMMSS.txt`

Debe incluir todos los registros que requieren revisión:
- Faltantes en CES.
- Duplicados en CES.
- Duplicados en migración excluidos.
- Registros inválidos.
- Rechazos encontrados.
- Registros sin rechazo.
- Inconsistencias entre CES y rechazos.
- Rechazos sin correspondencia.
- Validaciones pendientes y sus motivos.

Cada registro debe identificar, como mínimo, el ID, tipo de entidad y motivo.

### 8. Reutilización de herramientas existentes

- Reutilizar `buscar_csv_por_patron()` de `tools/csv_utils.py`, indicando explícitamente la carpeta de búsqueda.
- Reutilizar `leer_csv_inteligente()` con `as_str=True` cuando corresponda.
- Para archivos Excel, utilizar pandas conservando los identificadores como texto.
- Crear un módulo independiente `tools/migration_report_generator.py`.
- No modificar el `report_generator.py` existente, que pertenece al proyecto `model_file_check`.

### 9. Configuración

Crear `config_migracion.json` para centralizar:
- Patrones de archivos.
- Separadores y codificaciones.
- Nombres de columnas del archivo de migración.
- Nombres de columnas CES.
- Nombres de columnas de rechazos.

Los tipos `Individual` y `Organization` se mantienen como valores definidos para el proceso.

### 10. Criterios generales

- Una falla de validación de datos no debe interrumpir el procesamiento de otros registros.
- No confundir un registro faltante con una validación pendiente.
- No convertir identificadores a números.
- Informar qué archivos se utilizaron en cada ejecución.
- Generar un único reporte general por ejecución y su correspondiente detalle TXT.
- Mantener separadas las responsabilidades de lectura, validación y generación de reportes.
