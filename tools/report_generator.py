"""
=============================================================================
 MÓDULO: tools/report_generator.py
 DESCRIPCIÓN: Submódulo especializado en la generación y exportación
              de reportes consolidados en formato Markdown.
=============================================================================
"""

import os
from datetime import datetime


def generar_reporte_estructura_markdown(
    resultados_qa,
    resultados_tipos_precision,
    resultados_mandatorios,
    timestamp_str,
    total_csvs_carpeta,
    total_archivos_excel,
    carpeta_modulo,
):
    """
    Construye y escribe los reportes Markdown consolidados (versionado y ULTIMO)
    respetando la arquitectura modular y los nombres actualizados del proyecto.
    """
    carpeta_reportes = os.path.join(carpeta_modulo, "reportes")
    os.makedirs(carpeta_reportes, exist_ok=True)

    nombre_versionado = f"reporte_model_files_check_{timestamp_str}.md"
    path_versionado = os.path.join(carpeta_reportes, nombre_versionado)
    path_ultimo = os.path.join(carpeta_reportes, "reporte_model_files_check_ULTIMO.md")

    total_entidades = len(resultados_qa)
    entidades_ok = [r for r in resultados_qa if r["estado"] == "OK"]
    entidades_alertas = [
        r for r in resultados_qa if r["estado"] in ["ALERTA", "WARNING"]
    ]
    entidades_pendientes = [r for r in resultados_qa if r["estado"] == "PENDIENTE"]

    pct_exito = (
        (len(entidades_ok) / total_entidades * 100) if total_entidades > 0 else 0
    )

    md = []
    md.append("# Reporte Consolidado de Validación de Estructura y Modelo")
    md.append(f"**Módulo:** `{os.path.basename(os.path.abspath(carpeta_modulo))}`  ")
    md.append(
        f"**Fecha de Ejecución:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  "
    )
    md.append(f"**Versión Pipeline:** `{timestamp_str}`\n")
    md.append("---")
    md.append("## Resumen Ejecutivo Módulo Completo\n")
    md.append(f"| Métrica Estructural | Valor |")
    md.append(f"| :--- | :--- |")
    md.append(
        f"| **Archivos Excel de Diseño Procesados** | **{total_archivos_excel}** |"
    )
    md.append(
        f"| **Total de Entidades/Solapas Válidas Analizadas** | **{total_entidades}** |"
    )
    md.append(f"| **Archivos CSV Detectados en Output** | **{total_csvs_carpeta}** |")
    md.append(
        f"| **Estructuras OK (Coincidencia 100%)** | **{len(entidades_ok)}** ({pct_exito:.1f}%) |"
    )
    md.append(
        f"| **Entidades con Alertas de Columnas** | **{len(entidades_alertas)}** |"
    )
    md.append(
        f"| **Entidades Pendientes (Sin CSV)** | **{len(entidades_pendientes)}** |\n"
    )

    md.append("---")
    md.append("## Entidades Aprobadas (Estructura OK)\n")
    md.append(
        "| Excel Origen | Entidad / Solapa | Archivo CSV | Filas CSV | Columnas Mapeadas |"
    )
    md.append("| :--- | :--- | :--- | :--- | :--- |")
    for r in entidades_ok:
        md.append(
            f"| `{r['archivo_origen']}` | `{r['solapa']}` | `{r['csv_nombre']}` | {r['filas_csv']} | {r['cols_esperadas_cant']} |"
        )
    md.append("\n")

    # Resumen de validación estructural por diseño
    md.append("---")
    md.append("## Resumen de Validación por Diseño\n")

    # Unificar entidades OK y entidades con alertas
    entidades_resumen = entidades_ok + entidades_alertas

    # Agrupar entidades por archivo de diseño
    disenos = {}

    for r in entidades_resumen:
        archivo = r.get("archivo_origen", "N/A")
        disenos.setdefault(archivo, []).append(r)

    # Generar resumen de cada diseño
    for archivo, entidades in disenos.items():

        md.append(f"**Procesando diseño:** `{archivo}`")
        md.append("")

        for r in entidades:
            faltantes = len(r.get("faltantes", []))
            extras = len(r.get("extras", []))
            inactivas = len(r.get("inactivas_presentes", []))
            duplicados_diseno = len(r.get("duplicados_diseno", {}))
            duplicados_csv = len(r.get("duplicados_csv", {}))
            orden_incorrecto = bool(r.get("orden_incorrecto", {}))
            estado = r.get("estado", "N/A")

            if estado == "ALERTA":
                estado = '<span style="color:red"><strong>ALERTA</strong></span>'
            elif estado == "OK":
                estado = '<span style="color:green"><strong>OK</strong></span>'

            md.append(
                f"- Solapa `{r['solapa']}`: "
                f"Faltantes={faltantes} | "
                f"Extras={extras} | "
                f"Not used presentes={inactivas} | "
                f"Duplicados diseño={duplicados_diseno} | "
                f"Duplicados CSV={duplicados_csv} | "
                f"Orden incorrecto={'SI' if orden_incorrecto else 'NO'} | "
                f"Estado={estado}"
            )

        md.append("")

    if entidades_alertas:
        md.append("---")
        md.append("## Entidades con Alertas y Desviaciones\n")
        for r in entidades_alertas:
            md.append(f"### Solapa: `{r['solapa']}` (Origen: `{r['archivo_origen']}`)")
            md.append(f"- **Archivo CSV:** `{r['csv_nombre']}`")
            md.append(
                f"- **Filas:** {r['filas_csv']} | **Columnas Leídas:** {r['cols_leidas_cant']} (Esperadas en Diseño: {r['cols_esperadas_cant']})"
            )
            md.append(f"- **Columnas Faltantes en el CSV ({len(r['faltantes'])}):**")
            for col in r["faltantes"]:
                md.append(f"  - `{col}`")
            md.append("")
            md.append(f"- **Columnas Extra en el CSV ({len(r.get('extras', []))}):**")

            for extra in r.get("extras", []):
                md.append(f"    - `{extra['columna']}`")
                # Detalle de diferencias en el orden de las columnas
                orden = r.get("orden_incorrecto", {})

                if orden:
                    md.append("")
                    md.append("- **Orden de columnas incorrecto:**")

                    md.append("  - **Orden esperado según diseño:**")
                    md.append(f"    `{ ' → '.join(orden['esperado']) }`")

                    md.append("  - **Orden encontrado en CSV:**")
                    md.append(f"    `{ ' → '.join(orden['encontrado']) }`")

                md.append("")

            # Control de diferencias de Casing (desactivado por requerimiento)
            # casing = r.get("casing_incorrecto", [])
            #
            # if casing:
            #     md.append("")
            #     md.append(f"- **Columnas con diferencia de Casing ({len(casing)}):**")
            #
            #     for col in casing:
            #         md.append(f"    - `{col}`")

            # Columnas marcadas como Not used que aparecen en el CSV

            inactivas = r.get("inactivas_presentes", [])

            if inactivas:
                md.append("")
                md.append(
                    f"- **ERROR: Columnas marcadas como Not used presentes en el CSV ({len(inactivas)}):**"
                )

                for col in inactivas:
                    md.append(f"    - `{col['columna']}` - {col['motivo']}")

            # md.append("")

            # Columnas duplicadas en el diseño
            duplicados_diseno = r.get("duplicados_diseno", {})

            if duplicados_diseno:
                md.append("")
                md.append(
                    f"- **ERROR: Columnas duplicadas en el Diseño ({len(duplicados_diseno)}):**"
                )

                for nombre, variantes in duplicados_diseno.items():
                    md.append(f"    - `{nombre}`: {', '.join(variantes)}")

            # Columnas duplicadas en el CSV
            duplicados_csv = r.get("duplicados_csv", {})

            if duplicados_csv:
                md.append("")
                md.append(
                    f"- **ERROR: Columnas duplicadas en el CSV ({len(duplicados_csv)}):**"
                )

                for nombre, variantes in duplicados_csv.items():
                    md.append(f"    - `{nombre}`: {', '.join(variantes)}")

            md.append("")

    if entidades_pendientes:
        md.append("---")
        md.append("## Entidades Pendientes de Exportación\n")
        for r in entidades_pendientes:
            md.append(
                f"- `{r['solapa']}` (Origen: `{r['archivo_origen']}` - {r['cols_esperadas_cant']} columnas mapeadas)"
            )
        md.append("")

    # Sección 5: Auditoría de Tipos y Precisión
    md.append("---")
    md.append(
        "## Desvíos de Auditoría de Tipos de Datos y Precisión (Schema & Length)\n"
    )
    if resultados_tipos_precision:
        md.append(
            "| Solapa / Entidad | Archivo CSV | Campo / Columna | Motivo del Desvío | Fila de Ejemplo |"
        )
        md.append("| :--- | :--- | :--- | :--- | :--- |")
        for rp in resultados_tipos_precision:
            for d in rp["desvios"]:
                #         md.append(f"| `{rp['solapa']}` | `{rp['csv_nombre']}` | `{d['columna']}` | {d['motivo']} | `{d['ejemplo']}` |")

                motivo = d.get("motivo", d.get("tipo", "N/A"))

                ejemplo = d.get("fila", d.get("ejemplo", d.get("valor", "")))
                motivo = f'<span style="color:red"><strong>{motivo}</strong></span>'

                md.append(
                    f"| {rp['solapa']} | {rp['csv_nombre']} | "
                    f"{d['columna']} (diseño: {d.get('nombre_diseno', d['columna'])}) | "
                    f"{motivo} | {ejemplo} |"
                )

        md.append("")
    else:
        md.append(
            "> **[OK] Validación exitosa:** No se detectaron desvíos en tipos de datos ni longitudes máximas (Scale/Precision) en ninguna de las entidades evaluadas.\n"
        )

    # Sección 6: Auditoría de Campos Mandatorios
    md.append("---")
    md.append("## Desvíos de Auditoría de Campos Mandatorios\n")

    if resultados_mandatorios:
        md.append(
            "| Solapa / Entidad | Archivo CSV | Campo / Columna | Registros vacíos | Filas afectadas |"
        )
        md.append("| :--- | :--- | :--- | :--- | :--- |")

        for rp in resultados_mandatorios:
            for d in rp["desvios"]:
                md.append(
                    f"| {rp['solapa']} | {rp['csv_nombre']} | "
                    f"{d['columna']} (diseño: {d.get('nombre_diseno', d['columna'])}) | "
                    f"**{d['cantidad_vacios']}** | "
                    f"{', '.join(map(str, d['filas']))} |"
                )

        md.append("")

    else:
        md.append(
            "> **[OK] Validación exitosa:** No se detectaron valores vacíos "
            "ni nulos en los campos marcados como Mandatory = Yes.\n"
        )

    contenido_md = "\n".join(md)

    with open(path_versionado, "w", encoding="utf-8") as f:
        f.write(contenido_md)

    with open(path_ultimo, "w", encoding="utf-8") as f:
        f.write(contenido_md)

    print(f"\n[OK] Reportes de estructura generados con éxito:")
    print(f"   -> Versionado: {path_versionado}")
    print(f"   -> Último:      {path_ultimo}")
