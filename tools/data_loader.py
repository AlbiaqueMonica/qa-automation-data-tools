"""
=============================================================================
 MÓDULO: tools/data_loader.py
 DESCRIPCIÓN: Submódulo especializado en la ingesta y lectura de archivos
              (Diseños Excel con detección de cabeceras y CSVs con múltiples separadores).
=============================================================================
"""

import os
import pandas as pd

# Solapas estándar de metadatos, control o instrucciones que deben excluirse del análisis técnico
SOLAPAS_EXCLUIDAS = [
    "TMF#",
    "Menu",
    "Revision Notes",
    "Model",
    "Service identifiers",
    "Physical Devices",
    "General instructions",
    "Instructions",
    "Cover",
    "Sheet1",
    "Readme",
    "Changelog",
]


def obtener_nombre_columna_mapeo(df_solapa):
    """
    Busca de forma flexible la columna dentro de la solapa de Excel que indica
    el nombre del campo o columna de salida para el CSV ('csv output name' / 'csv output column').
    """
    for col in df_solapa.columns:
        col_str = str(col).strip().lower()
        if "csv output name" in col_str or "csv output column" in col_str:
            return col
    return None


def procesar_solapa_dinamica(excel_file, nombre_solapa):
    """
    Lee una solapa de Excel detectando automáticamente la fila de cabecera real
    (gestionando desplazamientos o instrucciones globales en la Fila 1 si las hubiera).
    """
    df_raw = excel_file.parse(nombre_solapa, header=None)
    header_row_idx = 0
    constraint = "Ninguna"

    for idx, row in df_raw.head(10).iterrows():
        row_str = " ".join([str(val).lower() for val in row.values if pd.notna(val)])
        if "field" in row_str and (
            "csv output name" in row_str or "csv output column" in row_str
        ):
            header_row_idx = idx
            break

    if header_row_idx > 0 and pd.notna(df_raw.iloc[0, 0]):
        constraint = str(df_raw.iloc[0, 0]).strip()

    df = excel_file.parse(nombre_solapa, header=header_row_idx)
    df.columns = [str(c).strip() for c in df.columns]

    return df, constraint


'''
def leer_csv_inteligente(csv_path):
    """
    Lee un archivo CSV detectando automáticamente el separador (coma, punto y coma, caret, pipe, tab)
    y normalizando las cabeceras.
    """
    separadores = [',', ';', '^', '|', '\t']
    df = None
    for sep in separadores:
        try:
            temp_df = pd.read_csv(csv_path, sep=sep, encoding='utf-8', low_memory=False, nrows=5)
            if len(temp_df.columns) > 1:
                df = pd.read_csv(csv_path, sep=sep, encoding='utf-8', low_memory=False)
                break
        except Exception:
            continue
            
    if df is None:
        try:
            df = pd.read_csv(csv_path, sep=None, engine='python', encoding='latin-1', low_memory=False)
        except Exception:
            df = pd.read_csv(csv_path, sep=',', encoding='latin-1', low_memory=False)

    df.columns = [str(c).strip() for c in df.columns]
    return df
'''


def leer_csv_inteligente(csv_path):
    """
    Lee un archivo CSV detectando automáticamente el separador
    (coma, punto y coma, caret, pipe, tab)
    y normalizando las cabeceras.
    """
    separadores = [",", ";", "^", "|", "\t"]
    df = None

    for sep in separadores:
        try:
            temp_df = pd.read_csv(
                csv_path,
                sep=sep,
                encoding="utf-8",
                low_memory=False,
                nrows=5,
                dtype=str,
            )

            if len(temp_df.columns) > 1:
                df = pd.read_csv(
                    csv_path, sep=sep, encoding="utf-8", low_memory=False, dtype=str
                )
                break

        except Exception:
            continue

    if df is None:
        try:
            df = pd.read_csv(
                csv_path,
                sep=None,
                engine="python",
                encoding="utf-8",
                low_memory=False,
                dtype=str,
            )
        except Exception:
            df = pd.read_csv(
                csv_path, sep=",", encoding="utf-8", low_memory=False, dtype=str
            )

    df.columns = [str(c).strip() for c in df.columns]

    return df
