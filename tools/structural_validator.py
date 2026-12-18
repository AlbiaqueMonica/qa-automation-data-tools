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

    # 7. Validar orden de las columnas según el diseño

    orden_incorrecto = {}

    # Solo comparar si no existen duplicados en diseño o CSV
    if not duplicados_diseno and not duplicados_csv:

        # Campos del diseño que efectivamente están presentes en el CSV
        orden_esperado = [
            normalizar_nombre(col)
            for col in columnas_esperadas_csv
            if normalizar_nombre(col) in columnas_reales_upper
        ]

        # Campos esperados encontrados en el CSV, respetando su orden real
        orden_csv = [
            normalizar_nombre(col)
            for col in df_csv.columns
            if normalizar_nombre(col) in columnas_esperadas_upper
        ]

        if orden_esperado != orden_csv:
            orden_incorrecto = {
                "esperado": orden_esperado,
                "encontrado": orden_csv,
            }

    return {
        "columnas_esperadas": columnas_esperadas_csv,
        "faltantes": columnas_faltantes,
        "cols_extra": cols_extra_no_inactivas,
        "casing_incorrecto": nombres_incorrectos,
        "columnas_inactivas_presentes": columnas_inactivas_presentes,
        "duplicados_diseno": duplicados_diseno,
        "duplicados_csv": duplicados_csv,
        "orden_incorrecto": orden_incorrecto,
    }


def validar_campos_mandatorios(df_solapa, col_mapeo, df_csv):
    """
    Verifica que los campos marcados como Mandatory = Yes
    no tengan valores nulos, vacíos o con espacios.
    """

    desvios = []

    # Si el diseño no tiene la columna Mandatory, no aplica esta validación.
    if "Mandatory" not in df_solapa.columns:
        return desvios

    # Identificar las columnas reales del CSV sin distinguir casing.
    columnas_csv = {}

    for columna in df_csv.columns:
        clave = str(columna).strip().upper()
        columnas_csv.setdefault(clave, []).append(columna)

    for _, row in df_solapa.iterrows():

        mandatory = row.get("Mandatory", "")

        if pd.isna(mandatory) or str(mandatory).strip().upper() != "YES":
            continue

        nombre_campo = row.get(col_mapeo, "")

        if pd.isna(nombre_campo) or not str(nombre_campo).strip():
            continue

        nombre_campo = str(nombre_campo).strip()

        coincidencias = columnas_csv.get(nombre_campo.upper(), [])

        # Si el campo no está en el CSV, ya lo informa la validación estructural.
        # Si está duplicado, también existe una alerta estructural.
        if len(coincidencias) != 1:
            continue

        nombre_real = coincidencias[0]
        serie = df_csv[nombre_real]

        # Detectar nulos, cadenas vacías y cadenas con espacios solamente.
        mascara_vacios = serie.isna() | serie.astype(str).str.strip().eq("")

        filas_vacias = [int(indice) + 2 for indice in serie.index[mascara_vacios]]

        if filas_vacias:
            desvios.append(
                {
                    "columna": nombre_real,
                    "nombre_diseno": nombre_campo,
                    "cantidad_vacios": len(filas_vacias),
                    "filas": filas_vacias,
                }
            )

    return desvios


def auditar_tipos_precision(df_solapa, col_mapeo, df_csv):

    desvios = []

    # Crear índice de columnas del CSV ignorando mayúsculas/minúsculas
    columnas_csv = {}

    for columna in df_csv.columns:
        clave = str(columna).strip().upper()
        columnas_csv.setdefault(clave, []).append(columna)

    for _, row in df_solapa.iterrows():

        nombre_csv = str(row.get(col_mapeo, "")).strip()

        if not nombre_csv:
            continue

        # Buscar la columna ignorando diferencias de casing
        coincidencias = columnas_csv.get(nombre_csv.upper(), [])

        # Si no existe o hay más de una coincidencia, no auditarla
        if len(coincidencias) != 1:
            continue

        nombre_columna_real = coincidencias[0]

        tipo_esperado = str(row.get("Data type / schema", "")).strip().lower()

        precision = str(row.get("Scale/Precision", "")).strip()

        serie = df_csv[nombre_columna_real].dropna()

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
                            "columna": nombre_columna_real,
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
                        "columna": nombre_columna_real,
                        "nombre_diseno": nombre_csv,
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
                            "columna": nombre_columna_real,
                            "nombre_diseno": nombre_csv,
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
                            "columna": nombre_columna_real,
                            "nombre_diseno": nombre_csv,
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
                            "columna": nombre_columna_real,
                            "nombre_diseno": nombre_csv,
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
                        "columna": nombre_columna_real,
                        "nombre_diseno": nombre_csv,
                        "tipo": "DATE",
                        "encontrados": int(invalidos.sum()),
                    }
                )

    return desvios
