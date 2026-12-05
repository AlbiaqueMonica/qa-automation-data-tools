"""
=============================================================================
 SCRIPT ORQUESTADOR: model_files_check.py
 DESCRIPCIÓN: Punto de entrada principal en la raíz del proyecto para la 
              validación estructural y de modelos (separado del contenido de datos).
              Coordina el pipeline modular ubicado en la carpeta tools/.
=============================================================================
"""

import os
import glob
import argparse
from datetime import datetime
import pandas as pd

# Importación de submódulos especializados de la arquitectura SOLID
from tools.data_loader import SOLAPAS_EXCLUIDAS, procesar_solapa_dinamica, obtener_nombre_columna_mapeo, leer_csv_inteligente
from tools.entity_matcher import buscar_csv_by_solapa
from tools.structural_validator import validar_estructura_entidad, auditar_tipos_precision
from tools.report_generator import generar_reporte_estructura_markdown


def ejecutar_auditoria_modelo(carpeta_modulo):
    """
    Coordina secuencialmente el pipeline de validación estructural del módulo.
    """
    ruta_disenos = os.path.join(carpeta_modulo, "archivos_diseno", "*.xlsx")
    archivos_excel = glob.glob(ruta_disenos)
    ruta_csvs = os.path.join(carpeta_modulo, "archivos_output_csv")
    
    if not archivos_excel:
        print(f"[ERROR] No se encontraron archivos de diseño en: {os.path.join(carpeta_modulo, 'archivos_diseno')}")
        return

    total_csvs_carpeta = len(glob.glob(os.path.join(ruta_csvs, "*.csv")))
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    resultados_qa = []
    resultados_tipos_precision = []

    print("==================================================")
    print(f"MODEL FILES CHECK - MODULO: {os.path.basename(os.path.abspath(carpeta_modulo))}")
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
                df_solapa, constraint = procesar_solapa_dinamica(excel_file, nombre_solapa)
                col_mapeo = obtener_nombre_columna_mapeo(df_solapa)
                if not col_mapeo:
                    continue
                
                # 2. Emparejamiento unívoco con CSV
                csv_path = buscar_csv_by_solapa(ruta_csvs, nombre_solapa)
                
                # Preparar item de resultado base
                res_item = {
                    'archivo_origen': nombre_archivo,
                    'solapa': nombre_solapa,
                    'cols_esperadas_cant': len(df_solapa.dropna(subset=[col_mapeo])),
                    'constraint': constraint
                }

                if csv_path:
                    nombre_csv_encontrado = os.path.basename(csv_path)
                    
                    # 3. Lectura inteligente de CSV (priorizando ^)
                    df_csv = leer_csv_inteligente(csv_path)
                    
                    # 4. Validación estructural (columnas faltantes y extra)
                    validacion_struct = validar_estructura_entidad(df_solapa, col_mapeo, df_csv)

                    
                    
                    res_item['csv_nombre'] = nombre_csv_encontrado
                    res_item['filas_csv'] = len(df_csv)
                    res_item['cols_leidas_cant'] = len(df_csv.columns)
                    
                    faltantes = validacion_struct['faltantes']
                    extras = validacion_struct['cols_extra']

                    res_item['faltantes'] = faltantes
                    res_item['extras'] = extras

                    if faltantes or extras:
                        res_item['estado'] = 'ALERTA'

                        print(
                            f" -> Solapa '{nombre_solapa}' emparejada con "
                            f"'{nombre_csv_encontrado}': "
                            f"Faltantes={len(faltantes)} "
                            f"Extras={len(extras)}"
                        )
                        print(
                            f"{nombre_csv_encontrado} -> "
                            f"faltantes={validacion_struct['faltantes']} "
                            f"extras={validacion_struct['cols_extra']}"
                        )

                    else:
                        res_item['estado'] = 'OK'

                    # Validación opcional de tipos y precisión
                    desvios_tipos = auditar_tipos_precision(df_solapa, col_mapeo, df_csv)
                    if desvios_tipos:
                        resultados_tipos_precision.append({
                            'solapa': nombre_solapa,
                            'csv_nombre': nombre_csv_encontrado,
                            'desvios': desvios_tipos
                        })

                else:
                    res_item['estado'] = 'PENDIENTE'
                    res_item['csv_nombre'] = 'N/A'
                    res_item['filas_csv'] = 0
                    res_item['cols_leidas_cant'] = 0
                    res_item['faltantes'] = []
                    print(f"  -> Solapa '{nombre_solapa}': Sin CSV asociado.")
                
                resultados_qa.append(res_item)

                
                
        except Exception as e:
            print(f"[ERROR] Ocurrió un error al procesar {nombre_archivo}: {e}")

    # 5. Generación de reportes consolidados
    if resultados_qa:
        generar_reporte_estructura_markdown(
            resultados_qa, 
            resultados_tipos_precision, 
            timestamp_str, 
            total_csvs_carpeta, 
            len(archivos_excel), 
            carpeta_modulo
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Orquestador de validación de estructura y modelo de archivos.")
    parser.add_argument("--modulo", type=str, default=".", help="Ruta a la carpeta del módulo.")
    args = parser.parse_args()
    ejecutar_auditoria_modelo(args.modulo)