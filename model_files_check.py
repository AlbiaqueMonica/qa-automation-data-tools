"""
=============================================================================
SCRIPT: model_files_check.py

DESCRIPCIÓN:
    Script orquestador para la validación de archivos CSV contra los modelos
    de diseño definidos en Excel.

    Coordina el pipeline modular ubicado en la carpeta tools/.

VALIDACIONES INCLUIDAS:

    1. VALIDACIÓN ESTRUCTURAL
       - Detección de columnas faltantes respecto del diseño.
       - Detección de columnas adicionales en el CSV.
       - Detección de columnas marcadas como NOT USED que están presentes.
       - Detección de columnas duplicadas en el diseño.
       - Detección de columnas duplicadas en el CSV.
       - Detección de campos mandatorios.

    2. VALIDACIÓN DE TIPOS Y PRECISIÓN
       - STRING: longitud máxima permitida.
       - INTEGER: formato de número entero.
       - DECIMAL / NUMBER / NUMERIC:
           * Validez del valor numérico.
           * SCALE: cantidad de decimales.
           * PRECISION: cantidad total de dígitos.
       - DATE: validez del formato de fecha.

    3. REPORTE DE RESULTADOS
       - Consolidación de los resultados de las validaciones.
       - Identificación de desvíos y valores de ejemplo.
       - Generación de reporte general en formato Markdown.

=============================================================================
"""

import os
import glob
import argparse
from datetime import datetime
import pandas as pd

# Importación de submódulos especializados de la arquitectura SOLID
from tools.data_loader import (
    SOLAPAS_EXCLUIDAS,
    procesar_solapa_dinamica,
    obtener_nombre_columna_mapeo,
    leer_csv_inteligente,
)
from tools.entity_matcher import buscar_csv_by_solapa
from tools.structural_validator import (
    validar_estructura_entidad,
    auditar_tipos_precision,
    validar_campos_mandatorios,
)
from tools.report_generator import generar_reporte_estructura_markdown


def ejecutar_auditoria_modelo(carpeta_modulo):
    """
    Coordina secuencialmente el pipeline de validación estructural del módulo.
    """
    ruta_disenos = os.path.join(carpeta_modulo, "archivos_diseno", "*.xlsx")
    archivos_excel = glob.glob(ruta_disenos)
    ruta_csvs = os.path.join(carpeta_modulo, "archivos_output_csv")

    if not archivos_excel:
        print(
            f"[ERROR] No se encontraron archivos de diseño en: {os.path.join(carpeta_modulo, 'archivos_diseno')}"
        )
        return

    total_csvs_carpeta = len(glob.glob(os.path.join(ruta_csvs, "*.csv")))
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")

    resultados_qa = []
    resultados_tipos_precision = []
    resultados_mandatorios = []

    print("==================================================")
    print(
        f"MODEL FILES CHECK - MODULO: {os.path.basename(os.path.abspath(carpeta_modulo))}"
    )
    print("==================================================\n")

    for archivo in archivos_excel:
        nombre_archivo = os.path.basename(archivo)
        print(f"Procesando diseño: {nombre_archivo}")
        try:
            excel_file = pd.ExcelFile(archivo)
            for nombre_solapa in excel_file.sheet_names:
                if nombre_solapa in SOLAPAS_EXCLUIDAS:
                    continue

                # 1. Ingesta de solapa dinámica
                df_solapa, constraint = procesar_solapa_dinamica(
                    excel_file, nombre_solapa
                )
                col_mapeo = obtener_nombre_columna_mapeo(df_solapa)
                if not col_mapeo:
                    continue

                # 2. Emparejamiento unívoco con CSV
                csv_path = buscar_csv_by_solapa(ruta_csvs, nombre_solapa)

                # Preparar item de resultado base
                res_item = {
                    "archivo_origen": nombre_archivo,
                    "solapa": nombre_solapa,
                    "cols_esperadas_cant": len(df_solapa.dropna(subset=[col_mapeo])),
                    "constraint": constraint,
                }

                if csv_path:
                    nombre_csv_encontrado = os.path.basename(csv_path)

                    # 3. Lectura inteligente de CSV (priorizando ^)
                    df_csv = leer_csv_inteligente(csv_path)

                    # 4. Validación estructural (columnas faltantes y extra)
                    validacion_struct = validar_estructura_entidad(
                        df_solapa, col_mapeo, df_csv
                    )

                    res_item["csv_nombre"] = nombre_csv_encontrado
                    res_item["filas_csv"] = len(df_csv)
                    res_item["cols_leidas_cant"] = len(df_csv.columns)

                    faltantes = validacion_struct["faltantes"]
                    extras = validacion_struct["cols_extra"]
                    # Casing: formato de mayúsculas y minúsculas.
                    # casing_incorrecto = validacion_struct.get("casing_incorrecto", [])

                    # Nueva validación: campos Not used presentes en el CSV
                    inactivas_presentes = validacion_struct.get(
                        "columnas_inactivas_presentes", []
                    )

                    # Detección de columnas duplicadas
                    duplicados_diseno = validacion_struct.get("duplicados_diseno", {})
                    duplicados_csv = validacion_struct.get("duplicados_csv", {})
                    orden_incorrecto = validacion_struct.get("orden_incorrecto", {})

                    res_item["faltantes"] = faltantes
                    res_item["extras"] = extras
                    # res_item["casing_incorrecto"] = casing_incorrecto
                    res_item["inactivas_presentes"] = inactivas_presentes
                    res_item["duplicados_diseno"] = duplicados_diseno
                    res_item["duplicados_csv"] = duplicados_csv
                    res_item["orden_incorrecto"] = orden_incorrecto

                    if (
                        faltantes
                        or extras
                        or inactivas_presentes
                        or duplicados_diseno
                        or duplicados_csv
                        or orden_incorrecto
                    ):
                        res_item["estado"] = "ALERTA"
                    else:
                        res_item["estado"] = "OK"

                    print(
                        f" -> Solapa '{nombre_solapa}' emparejada con "
                        f"'{nombre_csv_encontrado}': "
                        f"Faltantes={len(faltantes)} "
                        f"Extras={len(extras)} "
                        f"Orden incorrecto={'SI' if orden_incorrecto else 'NO'} "
                        # f"Casing={len(casing_incorrecto)} "
                        f"Not used presentes={len(inactivas_presentes)} "
                        f"Duplicados diseño={len(duplicados_diseno)} "
                        f"Duplicados CSV={len(duplicados_csv)} "
                        f"Estado={res_item['estado']} "
                    )

                    # Validación opcional de tipos y precisión
                    desvios_tipos = auditar_tipos_precision(
                        df_solapa, col_mapeo, df_csv
                    )
                    if desvios_tipos:
                        resultados_tipos_precision.append(
                            {
                                "solapa": nombre_solapa,
                                "csv_nombre": nombre_csv_encontrado,
                                "desvios": desvios_tipos,
                            }
                        )

                    # Validación de campos mandatorios
                    desvios_mandatorios = validar_campos_mandatorios(
                        df_solapa, col_mapeo, df_csv
                    )

                    if desvios_mandatorios:
                        res_item["estado"] = "ALERTA"
                        resultados_mandatorios.append(
                            {
                                "solapa": nombre_solapa,
                                "csv_nombre": nombre_csv_encontrado,
                                "desvios": desvios_mandatorios,
                            }
                        )

                else:
                    res_item["estado"] = "PENDIENTE"
                    res_item["csv_nombre"] = "N/A"
                    res_item["filas_csv"] = 0
                    res_item["cols_leidas_cant"] = 0
                    res_item["faltantes"] = []
                    print(f"  -> Solapa '{nombre_solapa}': Sin CSV asociado.")

                resultados_qa.append(res_item)

        except Exception as e:
            print(f"[ERROR] Ocurrió un error al procesar {nombre_archivo}: {e}")

    # 5. Generación de reportes consolidados
    if resultados_qa:
        generar_reporte_estructura_markdown(
            resultados_qa,
            resultados_tipos_precision,
            resultados_mandatorios,
            timestamp_str,
            total_csvs_carpeta,
            len(archivos_excel),
            carpeta_modulo,
        )


def ejecutar_auditoria_todos_los_modulos(ruta_base):
    """
    Ejecuta la auditoría estructural para todos los módulos
    que tengan las carpetas requeridas.
    """

    carpetas = sorted(
        nombre
        for nombre in os.listdir(ruta_base)
        if nombre.startswith("modulo_")
        and os.path.isdir(os.path.join(ruta_base, nombre))
    )

    if not carpetas:
        print("[AVISO] No se encontraron módulos.")
        return

    print(f"\nMódulos encontrados: {len(carpetas)}")

    for nombre_modulo in carpetas:
        carpeta_modulo = os.path.join(ruta_base, nombre_modulo)

        ruta_diseno = os.path.join(carpeta_modulo, "archivos_diseno")
        ruta_csv = os.path.join(carpeta_modulo, "archivos_output_csv")

        if not os.path.isdir(ruta_diseno) or not os.path.isdir(ruta_csv):
            print(f"\n[OMITIDO] {nombre_modulo}: " "faltan carpetas de diseño o CSV.")
            continue

        print("\n" + "=" * 70)
        print(f"INICIANDO AUDITORÍA: {nombre_modulo}")
        print("=" * 70)

        ejecutar_auditoria_modelo(carpeta_modulo)

    print("\n" + "=" * 70)
    print("FINALIZÓ LA AUDITORÍA DE TODOS LOS MÓDULOS.")
    print("=" * 70)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Orquestador de validación de estructura y modelo de archivos."
    )

    parser.add_argument(
        "--modulo",
        type=str,
        default=None,
        help="Ruta a la carpeta de un módulo específico. "
        "Si no se indica, procesa todos los módulos.",
    )

    args = parser.parse_args()

    # Carpeta raíz donde se encuentra model_files_check.py
    ruta_base = os.path.dirname(os.path.abspath(__file__))

    if args.modulo:
        ejecutar_auditoria_modelo(args.modulo)
    else:
        ejecutar_auditoria_todos_los_modulos(ruta_base)
