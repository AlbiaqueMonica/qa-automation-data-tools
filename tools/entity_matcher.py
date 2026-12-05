"""
=============================================================================
 MÓDULO: tools/entity_matcher.py
 DESCRIPCIÓN: Submódulo encargado del emparejamiento inteligente, estricto y unívoco
              entre las solapas del diseño Excel y los archivos CSV en disco.
=============================================================================
"""

import os
import re
import glob


def buscar_csv_by_solapa(ruta_csvs, nombre_solapa):
    """
    Búsqueda inteligente en cascada con alta precisión para evitar confusiones 
    entre sufijos críticos (ej. _FA vs _BA, _Customer, etc.).
    """
    nombre_limpio_base = re.sub(r'^\d+\s*', '', str(nombre_solapa)).strip()
    nombre_tokens_str = nombre_limpio_base.replace(" Entity", "").replace("_", "").replace(" ", "").lower()
    
    # 1. Búsqueda exacta del nombre limpio
    patron_exacto = os.path.join(ruta_csvs, f"*{nombre_tokens_str}*.csv")
    match = glob.glob(patron_exacto)
    
    if match:
        if len(match) > 1:
            sufijo_especifico = [s for s in ['_fa', '_ba', '_pcn', '_customer', '_subscriber', '_org'] if s in nombre_limpio_base.lower()]
            if sufijo_especifico:
                suf = sufijo_especifico[0].replace('_', '')
                filtrados = [m for m in match if suf in os.path.basename(m).lower()]
                if filtrados:
                    return sorted(filtrados)[-1]
        return sorted(match)[-1]

    # 2. Búsqueda por tokens estrictos discriminando sufijos opuestos (_FA vs _BA)
    todos_csvs = glob.glob(os.path.join(ruta_csvs, "*.csv"))
    palabras_clave = [p.lower() for p in nombre_limpio_base.replace('_', ' ').split() if len(p) > 1]
    
    for csv_file in todos_csvs:
        csv_basename = os.path.basename(csv_file).lower()
        if palabras_clave and all(palabra in csv_basename for palabra in palabras_clave):
            if '_fa' in nombre_limpio_base.lower() and '_ba' in csv_basename:
                continue
            if '_ba' in nombre_limpio_base.lower() and '_fa' in csv_basename:
                continue
            return csv_file

    return None