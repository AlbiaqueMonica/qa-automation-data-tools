# 🛠️ Documentación de Herramientas de Auditoría y Validación (`tools/`)

## 🎯 Propósito General

Este documento describe la organización y el funcionamiento de los módulos y reglas alojados en `tools/`. La arquitectura separa la **definición declarativa de reglas de negocio** (`tools/rules/`) de la **lógica de evaluación** (`tools/cardinality_validator.py` y utilidades de validación), manteniendo un flujo parametrizable por módulo.

---

## 📂 Estructura Esperada por Módulo

Cada módulo auditado debe respetar la siguiente estructura de carpetas:

```text
[nombre_modulo]/
├── archivos_diseno/      # Archivos Excel (.xlsx) con las definiciones y mapeos
├── archivos_output_csv/  # Archivos planos (.csv) generados por el extractor CRM
└── reportes/             # Reportes generados con marca de tiempo (YYYYMMDD_HHMMSS)
```

---

## 🧩 Componentes Principales de `tools/`

### 1. Repositorio Declarativo de Reglas (`tools/rules/crm_business_rules.py`)
* **Propósito:** Centraliza las reglas de negocio, estructura y relaciones por entidad sin hardcodear condiciones dentro del motor de validación.
* **Patrones de archivo (`archivo_patron` / `archivo_destino`):** Utiliza comodines (ej. `*ADDRESS*.csv`, `*_INDIVIDUAL*.csv`) para localizar los archivos CSV con *timestamps* dinámicos.
* **Tipos de reglas soportadas:**
  * `unicidad_compuesta`: Valida que la combinación de columnas declaradas en `campos` no se repita.
  * `limite_repeticiones`: Controla cuántas veces puede repetirse un valor en un campo dado (`max_permitido`).
  * `valor_fijo`: Verifica que una columna contenga exclusivamente el `valor_esperado` (ej. `ENTITY_TYPE`, `TYPE`, `IS_PRIMARY_ROLE`).
  * `no_vacios`: Detecta valores nulos, vacíos o en blanco en las columnas evaluadas.
  * `integridad_referencial_cruzada`: Valida **Foreign Keys** comprobando que los valores de `campo_origen` en el archivo de la entidad existan en `campo_destino` de otro CSV del módulo.

---

### 2. Motor de Reglas e Integridad Referencial (`tools/cardinality_validator.py`)
* **Propósito:** Evalúa las reglas configuradas en `REGLAS_NEGOCIO_MODULO` para una entidad y su DataFrame asociado.
* **Características clave:**
  * **Lectura de CSVs destino con delimitador `^`:** Al cruzar contra archivos referenciados (como `C_ADDRESS` o `C_INDIV`), lee el archivo destino con separador `^` (con respaldo a `latin1` y limpieza de espacios en encabezados) para evitar falsos errores por columnas no reconocidas.
  * **Categorización en reportes:** Incorpora la `categoria` de cada regla para diferenciar claramente reglas locales de validaciones de **Integridad Referencial (Foreign Key)**.
  * **Identificación de registros infractores:** Cuando se detectan valores huérfanos o incumplimientos de valor fijo, extrae muestras con el número de fila del CSV, el identificador del registro (`ID` si está disponible) y el valor infractor para facilitar su corroboración.

---

### 3. Ingesta, Emparejamiento y Validación Estructural
* **Ingesta (`tools/data_loader.py`):** Lee solapas de diseño `.xlsx` (omitiendo pestañas de metadatos/instrucciones) y carga CSVs detectando delimitadores (`^`, `,`, `;`, `|`, `\t`) y codificaciones.
* **Emparejamiento (`tools/entity_matcher.py`):** Asocia solapas de diseño con archivos CSV reduciendo colisiones entre nombres similares.
* **Estructura, Tipos y Precisión (`tools/data_validator.py`):** Contrasta columnas del CSV frente al mapeo del diseño y revisa tipos de dato y longitudes/precisión.

---

### 4. Convertidor Masivo de CSV a XLSX (`tools/convertidor_csv_xlsx.py`)
* **Propósito:** Convierte archivos CSV de una carpeta origen a formato `.xlsx` en una carpeta destino conservando el nombre base.
* **Modo de Ejecución:**
  ```powershell
  python tools/convertidor_csv_xlsx.py --origen modulo_party_customer/archivos_output_csv --destino modulo_party_customer/archivos_excel_salida
  ```

---

## 📋 Buenas Prácticas y Mantenimiento

1. **Ajustar reglas sin tocar el motor:** Al agregar o modificar validaciones de una entidad, prioriza actualizar `tools/rules/crm_business_rules.py` y verificar que los nombres de columnas de origen y destino coincidan con los encabezados reales de los CSV.
2. **Precisión en comodines:** Si existen archivos con nombres parecidos (por ejemplo, `C_INDIVIDUAL` vs `CONT_INDIVIDUAL`), usa patrones lo bastante específicos en `archivo_destino` para evitar emparejar el CSV equivocado.
3. **Reportes versionados:** Conserva los reportes generados en `reportes/` con su sello de tiempo para comparar corridas antes y después de correcciones en extracción o mapeos.