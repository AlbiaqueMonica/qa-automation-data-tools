# 🚀 Framework de Automatización para Validaciones QA - Proyecto Extractor

**Proyecto:** Validador de Extracción de Datos Oracle vs CRM  
**Rol:** QA Automation  
**Entorno de Ejecución:** Python 3.x / Visual Studio Code  

---

## 🎯 Objetivo del Proyecto

Construir un **Framework de Pruebas Automáticas y Reutilizables en Python** para auditar que los archivos extraídos desde bases de datos por el extractor CRM cumplan con la estructura de diseño, los mapeos de columnas y las reglas de negocio e integridad relacional definidas para cada módulo.

Este proyecto forma parte de mi evolución profesional como QA hacia la automatización de procesos y validación de datos, utilizando asistencia de Inteligencia Artificial como copiloto técnico para acelerar el diseño, la refactorización y la estandarización de los scripts.

---

## 📌 Premisas y Alcance Técnico

| Dimensión | Descripción / Premisa |
| :--- | :--- |
| **Alcance QA** | Validación de estructura y mapeos, auditoría de integridad de datos, reglas de negocio y validación de **Foreign Keys / Integridad Referencial cruzada** entre archivos CSV. |
| **Reglas Declarativas** | Definición centralizada por entidad en `tools/rules/crm_business_rules.py` (unicidad compuesta, límites de repetición, valores fijos, campos no vacíos y cruces referenciales). |
| **Nombres con Timestamp** | Soporte de comodines (`*`) para resolver archivos CSV generados en distintas ejecuciones diarias con marcas temporales dinámicas. |
| **Formato de CSVs** | Lectura inteligente con soporte prioritario para delimitador circunflejo (`^`) y delimitadores habituales (`,`, `;`, `|`, `\t`), con respaldo de codificación (`utf-8` / `latin1`). |
| **Entorno de Trabajo** | Ejecución en **Visual Studio Code (VS Code)** sobre entorno virtual Python con `pandas` y `openpyxl`. |

---

## 🏗️ Arquitectura Modular del Proyecto

La lógica reutilizable de ingesta, emparejamiento y evaluación de reglas se concentra en `tools/`, mientras que cada módulo de negocio mantiene sus insumos de diseño, salidas CSV y reportes versionados:

```text
qa_extractor/
│
├── venv/                                # Entorno virtual de Python
├── README.md                            # 📄 Documentación general del framework
├── README_TOOLS.md                      # 📄 Documentación técnica de herramientas y reglas
│
├── tools/                               # 🛠️ Componentes reutilizables de auditoría y validación
│   ├── rules/
│   │   └── crm_business_rules.py        # Reglas de negocio declarativas por entidad/módulo
│   ├── cardinality_validator.py         # Motor evaluador de reglas, nulos, valores fijos y FKs
│   ├── data_loader.py                   # Ingesta de diseños (.xlsx) y lectura de CSVs
│   ├── entity_matcher.py                # Emparejamiento entre solapas de diseño y CSVs
│   ├── data_validator.py                # Validaciones estructurales, tipos y precisión
│   └── convertidor_csv_xlsx.py          # Conversión masiva de CSV a XLSX
│
├── modulo_1/               # 📁 Módulo activo 
│   ├── archivos_diseno/                 # Archivos .xlsx de diseño
│   ├── archivos_output_csv/             # CSVs generados por el extractor 
│   └── reportes/                        # Reportes Markdown (.md) versionados por corrida
│
├── modulo_2/          # 📁 Módulo planificado
│   ├── archivos_diseno/
│   ├── archivos_output_csv/
│   └── reportes/
│
└── modulo_3/                   # 📁 Módulo planificado
    ├── archivos_diseno/
    ├── archivos_output_csv/
    └── reportes/
```

---

## ⚙️ Flujo de Trabajo y Validaciones

```text
 [Diseños .xlsx] ───────────┐
                            ├─► [ Módulos en tools/ ] ──► [ Reportes Markdown (.md) ]
 [CSVs Output (delimitador ^)] ┘   (Estructura, Reglas     (Detalle de infracciones,
                                    y Foreign Keys)          IDs y filas infractoras)
```

1. **Ingesta y Emparejamiento:** Se leen las solapas de mapeo del diseño y se asocian con los CSV correspondientes en `[modulo]/archivos_output_csv/`, tolerando prefijos y *timestamps* en los nombres de archivo mediante comodines.
2. **Validación Estructural y de Datos:** Se verifican columnas esperadas/faltantes, columnas extra, tipos de dato, longitud/precisión y campos vacíos o nulos.
3. **Evaluación de Reglas de Negocio y Relacionales:** Se aplican reglas locales de la entidad (unicidad compuesta, valores fijos, límites) y validaciones de **Integridad Referencial (Foreign Keys)** contra otros CSV del módulo, informando en el reporte los registros y IDs infractores detectados.

---

## 🚀 Inicio Rápido en VS Code

### 1. Preparar Entorno Virtual
Abrir la carpeta del proyecto en VS Code y en la terminal integrada crear y activar el entorno virtual:

```bash
python -m venv venv
```

* **Windows (PowerShell):** `.\venv\Scripts\Activate`
* **macOS / Linux:** `source venv/bin/activate`

### 2. Instalar Dependencias
```bash
pip install pandas openpyxl
```

### 3. Ejecutar Validaciones por Módulo
Ejecutar los scripts correspondientes de `tools/` apuntando al módulo deseado (`--modulo`) y revisar los reportes generados en `[modulo]/reportes/`.

---

## 💡 Ventajas del Enfoque Refactorizado
* **Separación de Responsabilidades:** Las reglas de negocio viven en `tools/rules/crm_business_rules.py` y el motor de evaluación en `tools/cardinality_validator.py`, evitando lógica dispersa o duplicada.
* **Resiliencia ante Ejecuciones Diarias:** El uso de comodines permite trabajar con archivos que cambian su *timestamp* en cada corrida.
* **Trazabilidad Accionable:** Los reportes detallan la regla infringida, su categoría y los registros/IDs afectados para agilizar el análisis con desarrollo o arquitectura.