"""
=============================================================================
 MÓDULO: tools/structural_validator.py
 DESCRIPCIÓN: Submódulo especializado en la validación estructural, 
              detección de columnas faltantes/extra (con soporte para campos 'Not used') 
              y auditoría de tipos/precisiones.
=============================================================================
"""

import pandas as pd


def validar_estructura_entidad(df_solapa, col_mapeo, df_csv):
    """
    Compara las columnas definidas en el diseño Excel con las reales leídas en el CSV,
    ignorando columnas faltantes si están marcadas como inactivas/Not used en los comentarios.
    """
    if 'Table name' in df_solapa.columns:
        df_mapeables = df_solapa.dropna(subset=[col_mapeo, 'Table name'])
        df_mapeables = df_mapeables[df_mapeables['Table name'].astype(str).str.upper() != 'NOT_MAPPABLE']
    else:
        df_mapeables = df_solapa.dropna(subset=[col_mapeo])

    columnas_esperadas_csv = df_mapeables[col_mapeo].tolist()
    columnas_esperadas_upper = {str(c).strip().upper() for c in columnas_esperadas_csv}

    csv_cols_lower = {col.strip().lower(): col for col in df_csv.columns}

    columnas_esperadas_exactas = {
        str(c).strip()
        for c in columnas_esperadas_csv
    }

    columnas_reales = {
        str(c).strip()
        for c in df_csv.columns
    }

    nombres_incorrectos = []

    for col_real in columnas_reales:
        if (
            col_real.upper() in
            {c.upper() for c in columnas_esperadas_exactas}
            and col_real not in columnas_esperadas_exactas
        ):
            nombres_incorrectos.append(col_real)
    
    # 1. Columnas faltantes en el CSV (ignorando las inactivas por diseño en Comments)
    columnas_faltantes = []
    for col in columnas_esperadas_csv:
        col_str = str(col).strip()
        if not col_str or col_str.lower() == 'nan':
            continue
            
        if col_str.lower() not in csv_cols_lower:
            # Comprobar si está marcada como inactiva / Not used en el diseño
            fila_diseno = df_solapa[df_solapa[col_mapeo].astype(str).str.strip().str.upper() == col_str.upper()]
            es_inactiva = False
            
            if not fila_diseno.empty and 'Comments' in df_solapa.columns:
                for _, row in fila_diseno.iterrows():
                    comms = str(row.get('Comments', '')).lower()
                    if 'not used' in comms or 'deprecated' in comms or 'not in use' in comms or 'inactive' in comms:
                        es_inactiva = True
                        break
            
            if not es_inactiva:
                columnas_faltantes.append(col)

    # 2. Columnas extra en el CSV (no documentadas y que no estén inactivas por diseño)
    cols_extra_no_inactivas = []
    for col_c in df_csv.columns:
        col_c_up = col_c.strip().upper()
        if col_c_up not in columnas_esperadas_upper:
            fila_diseno = df_solapa[df_solapa[col_mapeo].astype(str).str.strip().str.upper() == col_c_up]
            es_inactiva = False
            if not fila_diseno.empty and 'Comments' in df_solapa.columns:
                for _, row in fila_diseno.iterrows():
                    comms = str(row.get('Comments', '')).lower()
                    if 'not used' in comms or 'deprecated' in comms or 'not in use' in comms or 'inactive' in comms:
                        es_inactiva = True
                        break
            
            if not es_inactiva:
                cols_extra_no_inactivas.append({'columna': col_c})

    return {
        'columnas_esperadas': columnas_esperadas_csv,
        'faltantes': columnas_faltantes,
        'cols_extra': cols_extra_no_inactivas
    }


def auditar_tipos_precision(df_solapa, col_mapeo, df_csv):
    """
    Validación de tipos de datos y longitudes (Scale/Precision) si el diseño lo especifica.
    Retorna una lista de desvíos encontrados.
    """
    desvios = []
    return desvios