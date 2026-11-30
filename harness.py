import re
import ollama
import pandas as pd
from sqlalchemy import text


PALABRAS_PROHIBIDAS = [
    "DROP ",
    "DELETE ",
    "UPDATE ",
    "INSERT ",
    "ALTER ",
    "TRUNCATE ",
    "CREATE ",
    "REPLACE ",
]


def limpiar_sql(sql_crudo: str) -> str:
    sql = (
        sql_crudo.replace("```sql", "")
        .replace("```SQL", "")
        .replace("```", "")
        .strip()
    )
    # Si la IA agregó texto antes del SELECT, recortar desde el primer SELECT
    match = re.search(r"\bSELECT\b", sql, flags=re.IGNORECASE)
    if match:
        sql = sql[match.start() :].strip()
    return sql


def validar_sql_seguro(sql: str) -> tuple[bool, str]:
    sql_upper = f" {sql.upper()} "
    if not sql.strip().upper().startswith("SELECT"):
        return False, "Solo se permiten consultas SELECT de lectura."
    for palabra in PALABRAS_PROHIBIDAS:
        if palabra in sql_upper:
            return False, f"Consulta bloqueada por seguridad ({palabra.strip()})."
    return True, "OK"


def normalizar_fechas_sql(sql: str) -> str:
    # En la tabla ventas InvoiceDate usa formato DD/MM/YY HH:MM (%d/%m/%y)
    sql_corregido = sql.replace("'%d/%m/%Y'", "'%d/%m/%y'")
    return sql_corregido


def ejecutar_con_harness(
    sql_inicial: str,
    prompt_usuario: str,
    esquema_db: str,
    engine,
    modelo: str = "llama3",
):
    """
    Ejecuta y valida el SQL con un arnés de control:
    1) Limpia y valida seguridad.
    2) Normaliza formato de fecha %d/%m/%y.
    3) Si falla en MySQL, pide 1 reintento a Ollama con el mensaje de error.
    """
    cambios = []
    sql_actual = limpiar_sql(sql_inicial)
    if sql_actual != sql_inicial.strip():
        cambios.append("limpieza_sql")

    es_valido, motivo = validar_sql_seguro(sql_actual)
    if not es_valido:
        raise ValueError(motivo)

    sql_ajustado = normalizar_fechas_sql(sql_actual)
    if sql_ajustado != sql_actual:
        cambios.append("formato_fecha_%y")
        sql_actual = sql_ajustado

    try:
        df = pd.read_sql(text(sql_actual), con=engine)
        nota_cambio = (
            f"harness ({', '.join(cambios)})"
            if cambios
            else "harness (sin_correcciones_necesarias)"
        )
        return df, sql_actual, nota_cambio

    except Exception as primer_error:
        # Intento de autocorrección enviando el error real de MySQL a llama3
        prompt_reparacion = f"""
        Corrige la siguiente consulta SQL para MySQL.
        Estructura de la tabla:
        {esquema_db}

        Pregunta original del usuario:
        {prompt_usuario}

        SQL que falló:
        {sql_actual}

        Error devuelto por MySQL:
        {primer_error}

        Reglas:
        - Devuelve ÚNICAMENTE el SQL corregido, sin markdown ni explicaciones.
        - Recuerda que InvoiceDate está en texto formato 'DD/MM/YY HH:MM', usa STR_TO_DATE(InvoiceDate, '%d/%m/%y').
        """
        resp_fix = ollama.chat(
            model=modelo,
            messages=[{"role": "user", "content": prompt_reparacion}],
        )
        sql_reparado = normalizar_fechas_sql(
            limpiar_sql(resp_fix["message"]["content"])
        )

        es_valido_fix, motivo_fix = validar_sql_seguro(sql_reparado)
        if not es_valido_fix:
            raise ValueError(motivo_fix)

        df = pd.read_sql(text(sql_reparado), con=engine)
        cambios.append("reintento_autocorreccion")
        return df, sql_reparado, f"harness ({', '.join(cambios)})"