"""
=============================================================================
 MÓDULO: tools/structural_validator.py
 DESCRIPCIÓN: Submódulo especializado en la validación estructural,
              detección de columnas faltantes/extra (con soporte para campos 'Not used')
              y auditoría de tipos/precisiones.
=============================================================================
"""

import re
import pandas as pd
import unicodedata
from collections import defaultdict


def detectar_columnas_duplicadas(columnas):
    """
    Detecta columnas que se repiten ignorando
    diferencias entre mayúsculas y minúsculas.
    """

    grupos = defaultdict(list)

    for columna in columnas:
        nombre = str(columna).strip()

        if not nombre:
            continue

        grupos[nombre.upper()].append(nombre)

    duplicadas = {
        clave: nombres for clave, nombres in grupos.items() if len(nombres) > 1
    }

    return duplicadas


def validar_estructura_entidad(df_solapa, col_mapeo, df_csv):
    """
    print("\n========== DEBUG DISEÑO ==========")

    print("Columna de mapeo:", col_mapeo)
    print("Columnas del Excel:", df_solapa.columns.tolist())
    print("Cantidad de filas originales:", len(df_solapa))

    print("\nFilas que contienen CBR:")

    for _, row in df_solapa.iterrows():
        valores = [str(valor) for valor in row.tolist()]

        if any("CBR" in valor.upper() for valor in valores):
            print(row.to_dict())

    print("========== FIN DEBUG ==========\n")
    """

    def normalizar_nombre(valor):
        return str(valor).strip().upper()

    def es_comentario_inactivo(valor):
        comms = unicodedata.normalize("NFKC", str(valor))
        comms = re.sub(r"\s+", " ", comms).strip().lower()

        return any(
            expresion in comms
            for expresion in [
                "not used",
                "not in use",
                "deprecated",
                "no longer used",
                "no longer in use",
                "obsolete field",
                "field obsolete",
                "unused field",
                "field is inactive",
                "column inactive",
            ]
        )

    # 1. Obtener columnas documentadas
    """
    if "Table name" in df_solapa.columns:
        df_mapeables = df_solapa.dropna(subset=[col_mapeo, "Table name"])
        df_mapeables = df_mapeables[
            df_mapeables["Table name"].astype(str).str.upper() != "NOT_MAPPABLE"
        ]
    else:
        df_mapeables = df_solapa.dropna(subset=[col_mapeo])
    """

    # 1. Obtener columnas documentadas
    # Se consideran también los campos derivados de reglas o constantes.

    df_mapeables = df_solapa.dropna(subset=[col_mapeo]).copy()

    if "Table name" in df_mapeables.columns:
        df_mapeables = df_mapeables[
            df_mapeables["Table name"].fillna("").astype(str).str.strip().str.upper()
            != "NOT_MAPPABLE"
        ]

    # 2. Detectar columnas duplicadas en el diseño y en el CSV

    duplicados_diseno = detectar_columnas_duplicadas(df_mapeables[col_mapeo].tolist())

    duplicados_csv = detectar_columnas_duplicadas(df_csv.columns.tolist())

    if duplicados_diseno:
        print(f"Columnas duplicadas en diseño: {duplicados_diseno}")

    if duplicados_csv:
        print(f"Columnas duplicadas en CSV: {duplicados_csv}")

    columnas_esperadas_csv = [str(c).strip() for c in df_mapeables[col_mapeo].tolist()]

    # Diccionario de nombres esperados normalizados y originales
    esperadas_por_nombre = {}

    for col in columnas_esperadas_csv:
        esperadas_por_nombre.setdefault(normalizar_nombre(col), col)

    columnas_esperadas_upper = set(esperadas_por_nombre.keys())

    # Diccionario de columnas reales del CSV
    reales_por_nombre = {}

    for col in df_csv.columns:
        col_original = str(col).strip()
        reales_por_nombre.setdefault(normalizar_nombre(col_original), col_original)

    columnas_reales_upper = set(reales_por_nombre.keys())

    # 2. Identificar columnas inactivas según el diseño
    columnas_inactivas = set()

    if "Comments" in df_solapa.columns:
        for _, row in df_solapa.iterrows():
            nombre_columna = row.get(col_mapeo, "")

            if pd.isna(nombre_columna):
                continue

            if es_comentario_inactivo(row.get("Comments", "")):
                columnas_inactivas.add(normalizar_nombre(nombre_columna))

    # 3. Detectar diferencias de mayúsculas/minúsculas
    nombres_incorrectos = []

    for nombre_normalizado in columnas_reales_upper:

        if nombre_normalizado in esperadas_por_nombre:

            nombre_csv = reales_por_nombre[nombre_normalizado]
            nombre_esperado = esperadas_por_nombre[nombre_normalizado]

            if nombre_csv != nombre_esperado:
                nombres_incorrectos.append(
                    {
                        "csv": nombre_csv,
                        "esperado": nombre_esperado,
                    }
                )

    # 4. Columnas faltantes en el CSV
    # Se permiten las que están marcadas como inactivas
    columnas_faltantes = []

    for nombre_normalizado, nombre_original in esperadas_por_nombre.items():

        if (
            nombre_normalizado not in columnas_reales_upper
            and nombre_normalizado not in columnas_inactivas
        ):
            columnas_faltantes.append(nombre_original)

    # 5. Detectar columnas inactivas que aparecen en el CSV
    columnas_inactivas_presentes = []

    for nombre_normalizado, nombre_original in reales_por_nombre.items():

        if nombre_normalizado in columnas_inactivas:
            columnas_inactivas_presentes.append(
                {
                    "columna": nombre_original,
                    "motivo": "La columna está marcada como Not used / inactiva en el diseño",
                }
            )

    # 6. Columnas extra no documentadas
    cols_extra_no_inactivas = []

    for nombre_normalizado, nombre_original in reales_por_nombre.items():

        if (
            nombre_normalizado not in columnas_esperadas_upper
            and nombre_normalizado not in columnas_inactivas
        ):
            cols_extra_no_inactivas.append({"columna": nombre_original})

    return {
        "columnas_esperadas": columnas_esperadas_csv,
        "faltantes": columnas_faltantes,
        "cols_extra": cols_extra_no_inactivas,
        "casing_incorrecto": nombres_incorrectos,
        "columnas_inactivas_presentes": columnas_inactivas_presentes,
        "duplicados_diseno": duplicados_diseno,
        "duplicados_csv": duplicados_csv,
    }


"""
def validar_estructura_entidad(df_solapa, col_mapeo, df_csv):

    def normalizar_nombre(valor):
        return str(valor).strip().upper()

    def es_comentario_inactivo(valor):
        comms = unicodedata.normalize("NFKC", str(valor))
        comms = re.sub(r"\\s+", " ", comms).strip().lower()

        return any(
            expresion in comms
            for expresion in [
                "not used",
                "not in use",
                "deprecated",
                "no longer used",
                "no longer in use",
                "obsolete field",
                "field obsolete",
                "unused field",
                "field is inactive",
                "column inactive",
            ]
        )

    # 1. Obtener columnas documentadas
    if "Table name" in df_solapa.columns:
        df_mapeables = df_solapa.dropna(subset=[col_mapeo, "Table name"])
        df_mapeables = df_mapeables[
            df_mapeables["Table name"].astype(str).str.upper() != "NOT_MAPPABLE"
        ]
    else:
        df_mapeables = df_solapa.dropna(subset=[col_mapeo])

    columnas_esperadas_csv = df_mapeables[col_mapeo].tolist()

    columnas_esperadas_upper = {normalizar_nombre(c) for c in columnas_esperadas_csv}

    csv_cols_lower = {str(col).strip().lower(): col for col in df_csv.columns}

    columnas_esperadas_exactas = {str(c).strip() for c in columnas_esperadas_csv}

    columnas_reales = {str(c).strip() for c in df_csv.columns}

    # 2. Identificar todas las columnas inactivas según el diseño
    columnas_inactivas = set()

    if "Comments" in df_solapa.columns:
        for _, row in df_solapa.iterrows():
            nombre_columna = row.get(col_mapeo, "")

            if pd.isna(nombre_columna):
                continue

            if es_comentario_inactivo(row.get("Comments", "")):
                columnas_inactivas.add(normalizar_nombre(nombre_columna))

    # 3. Detectar diferencias de mayúsculas/minúsculas
    nombres_incorrectos = []

    for col_real in columnas_reales:
        col_up = normalizar_nombre(col_real)

        if (
            col_up in columnas_esperadas_upper
            and col_real not in columnas_esperadas_exactas
        ):
            esperado = next(
                (
                    c
                    for c in columnas_esperadas_exactas
                    if normalizar_nombre(c) == col_up
                ),
                None,
            )

            nombres_incorrectos.append({"csv": col_real, "esperado": esperado})

    # 4. Columnas faltantes en el CSV
    # Se permiten las que están marcadas como inactivas
    columnas_faltantes = []

    for col in columnas_esperadas_csv:
        col_str = str(col).strip()
        col_up = normalizar_nombre(col_str)

        if not col_str or col_str.lower() == "nan":
            continue

        if col_up.lower() not in csv_cols_lower:
            if col_up not in columnas_inactivas:
                columnas_faltantes.append(col)

    # 5. Detectar columnas inactivas que aparecen en el CSV
    columnas_inactivas_presentes = []

    for col_c in df_csv.columns:
        if normalizar_nombre(col_c) in columnas_inactivas:
            columnas_inactivas_presentes.append(
                {
                    "columna": col_c,
                    "motivo": "La columna está marcada como Not used / inactiva en el diseño",
                }
            )

    # 6. Columnas extra no documentadas
    cols_extra_no_inactivas = []

    for col_c in df_csv.columns:
        col_up = normalizar_nombre(col_c)

        if col_up not in columnas_esperadas_upper and col_up not in columnas_inactivas:
            cols_extra_no_inactivas.append({"columna": col_c})

    return {
        "columnas_esperadas": columnas_esperadas_csv,
        "faltantes": columnas_faltantes,
        "cols_extra": cols_extra_no_inactivas,
        "casing_incorrecto": nombres_incorrectos,
        "columnas_inactivas_presentes": columnas_inactivas_presentes,
    }

"""

'''
def validar_estructura_entidad(df_solapa, col_mapeo, df_csv):
    """
    Compara las columnas definidas en el diseño Excel con las reales leídas en el CSV,
    ignorando columnas faltantes si están marcadas como inactivas/Not used en los comentarios.
    """
    if "Table name" in df_solapa.columns:
        df_mapeables = df_solapa.dropna(subset=[col_mapeo, "Table name"])
        df_mapeables = df_mapeables[
            df_mapeables["Table name"].astype(str).str.upper() != "NOT_MAPPABLE"
        ]
    else:
        df_mapeables = df_solapa.dropna(subset=[col_mapeo])

    print(df_mapeables[[col_mapeo]].tail(20).to_string())

    columnas_esperadas_csv = df_mapeables[col_mapeo].tolist()
    columnas_esperadas_upper = {str(c).strip().upper() for c in columnas_esperadas_csv}

    csv_cols_lower = {col.strip().lower(): col for col in df_csv.columns}

    columnas_esperadas_exactas = {str(c).strip() for c in columnas_esperadas_csv}

    columnas_reales = {str(c).strip() for c in df_csv.columns}

    nombres_incorrectos = []

    for col_real in columnas_reales:
        if (
            col_real.upper() in {c.upper() for c in columnas_esperadas_exactas}
            and col_real not in columnas_esperadas_exactas
        ):
            esperado = next(
                (
                    c
                    for c in columnas_esperadas_exactas
                    if c.upper() == col_real.upper()
                ),
                None,
            )

            nombres_incorrectos.append({"csv": col_real, "esperado": esperado})

    # 1. Columnas faltantes en el CSV (ignorando las inactivas por diseño en Comments)
    columnas_faltantes = []
    for col in columnas_esperadas_csv:
        col_str = str(col).strip()
        if not col_str or col_str.lower() == "nan":
            continue

        if col_str.lower() not in csv_cols_lower:
            # Comprobar si está marcada como inactiva / Not used en el diseño
            fila_diseno = df_solapa[
                df_solapa[col_mapeo].astype(str).str.strip().str.upper()
                == col_str.upper()
            ]
            es_inactiva = False

            if not fila_diseno.empty and "Comments" in df_solapa.columns:
                for _, row in fila_diseno.iterrows():
                    comms = str(row.get("Comments", "")).lower()
                    if (
                        "not used" in comms
                        or "deprecated" in comms
                        or "not in use" in comms
                        or "inactive" in comms
                    ):
                        es_inactiva = True
                        break

            if not es_inactiva:
                columnas_faltantes.append(col)

    # 2. Columnas extra en el CSV (no documentadas y que no estén inactivas por diseño)
    cols_extra_no_inactivas = []
    for col_c in df_csv.columns:
        col_c_up = col_c.strip().upper()
        if col_c_up not in columnas_esperadas_upper:
            fila_diseno = df_solapa[
                df_solapa[col_mapeo].astype(str).str.strip().str.upper() == col_c_up
            ]
            es_inactiva = False
            if not fila_diseno.empty and "Comments" in df_solapa.columns:
                for _, row in fila_diseno.iterrows():
                    comms = str(row.get("Comments", "")).lower()
                    if (
                        "not used" in comms
                        or "deprecated" in comms
                        or "not in use" in comms
                        or "inactive" in comms
                    ):
                        es_inactiva = True
                        break

            if not es_inactiva:
                cols_extra_no_inactivas.append({"columna": col_c})

            print(f"Esperadas: {len(columnas_esperadas_exactas)}")

            print(sorted(columnas_esperadas_exactas))

    return {
        "columnas_esperadas": columnas_esperadas_csv,
        "faltantes": columnas_faltantes,
        "cols_extra": cols_extra_no_inactivas,
        "casing_incorrecto": nombres_incorrectos,
    }
'''


def auditar_tipos_precision(df_solapa, col_mapeo, df_csv):

    desvios = []

    for _, row in df_solapa.iterrows():

        nombre_csv = str(row.get(col_mapeo, "")).strip()

        if not nombre_csv:
            continue

        if nombre_csv not in df_csv.columns:
            continue

        tipo_esperado = str(row.get("Data type / schema", "")).strip().lower()

        precision = str(row.get("Scale/Precision", "")).strip()

        serie = df_csv[nombre_csv].dropna()

        if serie.empty:
            continue

        #
        # STRING
        #
        if "string" in tipo_esperado:
            try:
                max_len = int(float(precision))

                largos_invalidos = serie[serie.astype(str).str.len() > max_len]

                if not largos_invalidos.empty:
                    print(f"\n[DEBUG] Campo: {nombre_csv}")
                    print(f"[DEBUG] Longitud esperada: {max_len}")

                    # Mostrar solamente los primeros 5 valores inválidos
                    for idx, valor in largos_invalidos.head(5).items():
                        print(
                            f"Fila: {idx + 2} | "
                            f"Valor: {valor!r} | "
                            f"Longitud: {len(str(valor))}"
                        )

                    fila_ejemplo = int(largos_invalidos.index[0]) + 2

                    desvios.append(
                        {
                            "columna": nombre_csv,
                            "tipo": "STRING_LENGTH",
                            "esperado": max_len,
                            "encontrados": len(largos_invalidos),
                            "fila": fila_ejemplo,
                        }
                    )

            except Exception:
                pass

        #
        # INTEGER
        #
        elif "int" in tipo_esperado:

            invalidos = serie[~serie.astype(str).str.match(r"^-?\d+$")]

            if not invalidos.empty:

                desvios.append(
                    {
                        "columna": nombre_csv,
                        "tipo": "INTEGER",
                        "encontrados": len(invalidos),
                    }
                )

        #
        # DECIMAL / NUMBER
        #
        elif (
            "decimal" in tipo_esperado
            or "number" in tipo_esperado
            or "numeric" in tipo_esperado
        ):

            precision_total = None
            scale_esperado = None

            m = re.match(r"\((\d+)\s*,\s*(\d+)\)", precision)

            if m:
                precision_total = int(m.group(1))
                scale_esperado = int(m.group(2))

            for idx, valor_original in serie.items():

                valor = str(valor_original).strip()

                if not valor:
                    continue

                valor_normalizado = valor.replace(",", ".")

                try:
                    float(valor_normalizado)
                except Exception:

                    desvios.append(
                        {
                            "columna": nombre_csv,
                            "tipo": "DECIMAL_INVALIDO",
                            "valor": valor,
                            "fila": int(idx) + 2,
                        }
                    )

                    continue

                if precision_total is None:
                    continue

                partes = valor_normalizado.split(".")

                enteros = len(partes[0].replace("-", ""))

                # Ignorar ceros finales para calcular la escala real
                # decimales = len(partes[1].rstrip("0")) if len(partes) > 1 else 0

                # Así contamos todos los decimales recibidos, incluidos los ceros finales.
                decimales = len(partes[1]) if len(partes) > 1 else 0

                precision_real = enteros + decimales

                if decimales > scale_esperado:

                    desvios.append(
                        {
                            "columna": nombre_csv,
                            "tipo": "SCALE",
                            "valor": valor,
                            "esperado": scale_esperado,
                            "encontrado": decimales,
                            "fila": int(idx) + 2,
                        }
                    )

                if precision_real > precision_total:

                    desvios.append(
                        {
                            "columna": nombre_csv,
                            "tipo": "PRECISION",
                            "valor": valor,
                            "esperado": precision_total,
                            "encontrado": precision_real,
                            "fila": int(idx) + 2,
                        }
                    )

        #
        # DATE
        #
        elif "date" in tipo_esperado:

            fechas = pd.to_datetime(serie, errors="coerce")

            invalidos = fechas.isna()

            if invalidos.any():

                desvios.append(
                    {
                        "columna": nombre_csv,
                        "tipo": "DATE",
                        "encontrados": int(invalidos.sum()),
                    }
                )

    return desvios
