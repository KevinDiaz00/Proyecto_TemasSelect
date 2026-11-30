import json
import os
import time
import ollama
import pandas as pd
from rag import recuperar_contexto_rag
from sqlalchemy import create_engine, text
import streamlit as st

# -----------------------------------------------------------------------------
# 1. CONFIGURACIÓN DE LA PÁGINA Y CONEXIÓN A MYSQL
# -----------------------------------------------------------------------------
st.set_page_config(page_title="Dashboard Estratégico", layout="wide")


@st.cache_resource
def init_connection():
    return create_engine(
        "mysql+pymysql://root:TU_CONTRASEÑA@localhost:3306/supermarket"
    )


engine = init_connection()

# -----------------------------------------------------------------------------
# 2. MENÚ LATERAL (SIDEBAR)
# -----------------------------------------------------------------------------
st.sidebar.title("📊 Menú de Navegación")
st.sidebar.markdown("Selecciona el módulo que deseas analizar:")

opcion = st.sidebar.radio(
    "Navegación de módulos",
    [
        "1. Crecimiento de Ingresos",
        "2. Optimización de Inventario",
        "3. Eficiencia Operativa",
        "4. Retención de Clientes",
        "5. Detección de Fugas",
        "6. Asistente de Datos (Chat)",
    ],
    label_visibility="collapsed",
)

st.sidebar.divider()
st.sidebar.caption(
    "Panel de control conectado a MySQL (supermarket - Online Retail)."
)

# -----------------------------------------------------------------------------
# 3. VISTAS DEL MENÚ (CONTENIDO PRINCIPAL)
# -----------------------------------------------------------------------------

if opcion == "1. Crecimiento de Ingresos":
    st.title("📈 Crecimiento de Ingresos")
    st.markdown(
        "Analiza las ventas totales (Quantity * Price) desde la base de datos real"
        " de más de 500k registros."
    )

    query_totales = (
        "SELECT SUM(Quantity * Price) AS Total_Ventas, COUNT(DISTINCT Invoice)"
        " AS Total_Facturas FROM ventas;"
    )
    df_totales = pd.read_sql(query_totales, con=engine)

    total_ventas = df_totales["Total_Ventas"].iloc[0] or 0
    total_facturas = df_totales["Total_Facturas"].iloc[0] or 0

    col1, col2 = st.columns(2)
    col1.metric(label="Ingresos Totales (Ventas)", value=f"${total_ventas:,.2f}")
    col2.metric(label="Total de Tickets / Facturas", value=f"{total_facturas:,}")

    with st.expander("🔍 Ver consulta SQL de Ingresos Totales"):
        st.code(query_totales, language="sql")

    st.subheader("Histórico de Ventas por Fecha")
    query_linea = """
        SELECT STR_TO_DATE(InvoiceDate, '%%d/%%m/%%y') AS Fecha, SUM(Quantity * Price) AS Ventas 
        FROM ventas 
        WHERE InvoiceDate IS NOT NULL AND InvoiceDate != ''
        GROUP BY Fecha 
        ORDER BY Fecha ASC;
    """
    df_ingresos = pd.read_sql(query_linea, con=engine)
    if not df_ingresos.empty:
        df_ingresos["Fecha"] = pd.to_datetime(df_ingresos["Fecha"])
        df_ingresos = df_ingresos.dropna(subset=["Fecha"])
        st.line_chart(df_ingresos.set_index("Fecha"))

    with st.expander("🔍 Ver consulta SQL del Histórico por Fecha"):
        st.code(query_linea, language="sql")

elif opcion == "2. Optimización de Inventario":
    st.title("📦 Optimización de Inventario / Demanda")
    st.markdown(
        "Identifica los productos más vendidos por cantidad y volumen de"
        " facturación."
    )

    query_unidades = "SELECT SUM(Quantity) AS Total_Unidades FROM ventas;"
    df_unidades = pd.read_sql(query_unidades, con=engine)
    total_unidades = df_unidades["Total_Unidades"].iloc[0] or 0

    st.metric(
        label="Total de Unidades Comercializadas", value=f"{total_unidades:,}"
    )

    with st.expander("🔍 Ver consulta SQL de Unidades Totales"):
        st.code(query_unidades, language="sql")

    st.subheader("Top 10 Productos con Mayor Demanda (Cantidad)")
    query_productos = """
        SELECT Description AS Producto, SUM(Quantity) AS Unidades_Vendidas 
        FROM ventas 
        WHERE Description IS NOT NULL 
        GROUP BY Description 
        ORDER BY Unidades_Vendidas DESC 
        LIMIT 10;
    """
    df_inventario = pd.read_sql(query_productos, con=engine).set_index("Producto")
    st.bar_chart(df_inventario)

    with st.expander("🔍 Ver consulta SQL de Demanda por Producto"):
        st.code(query_productos, language="sql")

elif opcion == "3. Eficiencia Operativa":
    st.title("⚙️ Eficiencia Operativa por País")
    st.markdown(
        "Mide el volumen de ventas y cantidad de transacciones agrupadas por país."
    )

    query_branch = """
        SELECT Country, COUNT(DISTINCT Invoice) AS Total_Facturas, SUM(Quantity * Price) AS Total_Ventas 
        FROM ventas 
        GROUP BY Country 
        ORDER BY Total_Ventas DESC;
    """
    df_eficiencia = pd.read_sql(query_branch, con=engine)
    st.dataframe(df_eficiencia, use_container_width=True)

    st.subheader("Ventas Totales por País")
    st.bar_chart(df_eficiencia.set_index("Country")["Total_Ventas"])

    with st.expander("🔍 Ver consulta SQL de Eficiencia Operativa"):
        st.code(query_branch, language="sql")

elif opcion == "4. Retención de Clientes":
    st.title("🤝 Análisis de Clientes Frecuentes")
    st.markdown("Identifica el comportamiento de compra de los clientes con ID.")

    query_clientes = """
        SELECT Customer_ID, COUNT(DISTINCT Invoice) AS Compras_Realizadas, SUM(Quantity * Price) AS Gasto_Total
        FROM ventas 
        WHERE Customer_ID IS NOT NULL 
        GROUP BY Customer_ID 
        ORDER BY Gasto_Total DESC 
        LIMIT 15;
    """
    df_clientes = pd.read_sql(query_clientes, con=engine)

    st.subheader("Top 15 Clientes por Volumen de Facturación")
    st.dataframe(df_clientes, use_container_width=True)
    st.bar_chart(df_clientes.set_index("Customer_ID")["Gasto_Total"])

    with st.expander("🔍 Ver consulta SQL de Análisis de Clientes"):
        st.code(query_clientes, language="sql")

elif opcion == "5. Detección de Fugas":
    st.title("⚠️ Detección de Devoluciones y Anomalías")
    st.markdown(
        "Monitorea transacciones con cantidades negativas (devoluciones)."
    )

    query_fugas = """
        SELECT Invoice, StockCode, Description, Quantity, Price, Customer_ID, Country 
        FROM ventas 
        WHERE Quantity < 0 
        LIMIT 50;
    """
    df_fugas = pd.read_sql(query_fugas, con=engine)

    st.metric(
        label="Registros de Devoluciones Identificados (Cantidad < 0)",
        value=len(df_fugas),
    )
    if not df_fugas.empty:
        st.warning("Atención: Se detectaron reembolsos o devoluciones de mercancía.")
        st.dataframe(df_fugas, use_container_width=True)

    with st.expander("🔍 Ver consulta SQL de Detección de Fugas"):
        st.code(query_fugas, language="sql")

elif opcion == "6. Asistente de Datos (Chat)":
    st.title("💬 6. Asistente de Datos en Tiempo Real (Ollama + SQL)")
    st.markdown(
        "Pregunta en lenguaje natural y alimenta automáticamente tus"
        " experimentos."
    )

    st.markdown("### Configuración de Experimentos (CSV)")
    col_nec, col_eta = st.columns(2)
    with col_nec:
        necesidad_sel = st.selectbox(
            "Selecciona la Necesidad",
            [
                "Necesidad 1",
                "Necesidad 2",
                "Necesidad 3",
                "Necesidad 4",
                "Necesidad 5",
            ],
        )
    with col_eta:
        etapa_sel = st.selectbox(
            "Selecciona la Etapa", ["inicial", "few-shot", "rag", "harness"]
        )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input(
        "Ej: ¿Cuál es el total de ventas registradas en toda la base de datos?"
    ):
        with st.chat_message("user"):
            st.markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        esquema_db = """
        Tabla: ventas
        Columnas:
- Invoice (Número de factura/ticket)
- StockCode (Código de producto)
- Description (Descripción del producto)
- Quantity (Cantidad comprada)
- InvoiceDate (Fecha y hora de factura, formato 'DD/MM/YY HH:MM')
- Price (Precio unitario)
- Customer_ID (ID del cliente)
- Country (País)
        """

        ejemplos_few_shot = """

EJEMPLOS DE REFERENCIA (PREGUNTA -> SQL VÁLIDO PARA MYSQL):
Pregunta: ¿Cuál es el total de ingresos o ventas generadas?
SQL: SELECT SUM(Quantity * Price) AS Total_Ventas FROM ventas;

Pregunta: ¿Cuáles son los productos más vendidos por cantidad?
SQL: SELECT Description, SUM(Quantity) AS Total_Unidades FROM ventas WHERE Description IS NOT NULL GROUP BY Description ORDER BY Total_Unidades DESC LIMIT 10;

Pregunta: ¿Cuál es el total de ventas y facturas por país?
SQL: SELECT Country, COUNT(DISTINCT Invoice) AS Total_Facturas, SUM(Quantity * Price) AS Total_Ventas FROM ventas GROUP BY Country ORDER BY Total_Ventas DESC;

Pregunta: ¿Cómo van las ventas agrupadas por fecha?
SQL: SELECT STR_TO_DATE(InvoiceDate, '%d/%m/%Y') AS Fecha, SUM(Quantity * Price) AS Ventas FROM ventas WHERE InvoiceDate IS NOT NULL AND InvoiceDate != '' GROUP BY Fecha ORDER BY Fecha ASC;

Pregunta: ¿Cuántas devoluciones o facturas canceladas hay?
SQL: SELECT COUNT(*) AS Total_Devoluciones FROM ventas WHERE Quantity < 0;
"""

        contexto_rag = ""
        if etapa_sel == "rag":
            contexto_rag = recuperar_contexto_rag(prompt, top_k=3)

        bloque_extra = ""
        if etapa_sel == "few-shot":
            bloque_extra = ejemplos_few_shot
        elif etapa_sel == "rag":
            bloque_extra = f"\nCONTEXTO RECUPERADO POR RAG:\n{contexto_rag}\n"

        prompt_sistema = f"""
        Eres un experto en bases de datos MySQL. 
        Dada la siguiente estructura de la tabla:
        {esquema_db}

        REGLAS ESTRICTAS PARA GENERAR EL SQL:
1. Genera ÚNICAMENTE la consulta SQL ejecutable, sin explicaciones ni bloques de formato markdown (como ```sql).
2. La columna 'InvoiceDate' es de tipo VARCHAR con formato 'DD/MM/YY HH:MM'. Si necesitas ordenar o filtrar por fecha, usa STR_TO_DATE(InvoiceDate, '%d/%m/%Y').
3. Para calcular el total de venta de una línea, multiplica (Quantity * Price).
4. Si usas funciones de agregación (SUM, COUNT, AVG) junto con columnas no agregadas, SIEMPRE incluye la cláusula GROUP BY correspondiente.
{bloque_extra}
        """

        inicio_t = time.perf_counter()
        respuesta_cruda = ""
        sql_generado = ""

        try:
            response = ollama.chat(
                model="llama3",
                messages=[
                    {"role": "system", "content": prompt_sistema},
                    {"role": "user", "content": prompt},
                ],
            )
            respuesta_cruda = response["message"]["content"]
            sql_generado = (
                respuesta_cruda.replace("```sql", "")
                .replace("```SQL", "")
                .replace("```", "")
                .strip()
            )

            df_resultado = pd.read_sql(text(sql_generado), con=engine)
            resultado_obtenido = (
                str(df_resultado.iloc[0, 0])
                if not df_resultado.empty
                else "Vacío"
            )
            hubo_error = False

            with st.chat_message("assistant"):
                st.write("*Resultado encontrado:*")
                st.dataframe(df_resultado)
                with st.expander("🔍 Ver código SQL generado en este intento"):
                    st.code(sql_generado, language="sql")

            st.session_state.messages.append({
                "role": "assistant",
                "content": (
                    f"¡Consulta ejecutada con éxito! SQL generado: {sql_generado}"
                ),
            })

        except Exception as e:
            resultado_obtenido = str(e)
            hubo_error = True
            with st.chat_message("assistant"):
                st.error(
                    f"Hubo un error al procesar tu pregunta con la IA o MySQL: {e}"
                )
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"Error al procesar: {e}",
            })

        latencia_ms = round((time.perf_counter() - inicio_t) * 1000, 2)

        # =========================================================================
        # AUTOGUARDADO AUTOMÁTICO EN EL CSV CORRESPONDIENTE (NIVEL PRINCIPAL)
        # =========================================================================
        matricula_alumno = "KevinDiaz00"
        nombre_archivo = (
            f"necesidad_{necesidad_sel.replace('Necesidad ', '')}.csv"
        )

        columnas_oficiales = [
            "matricula",
            "necesidad_id",
            "etapa",
            "iteracion",
            "prompt",
            "respuesta_esperada",
            "respuesta_obtenida",
            "acierto",
            "cambio_aplicado",
        ]

        if not os.path.exists(nombre_archivo):
            filas_iniciales = []
            for et in ["inicial", "few-shot", "rag", "harness"]:
                for it in range(1, 11):
                    filas_iniciales.append({
                        "matricula": matricula_alumno,
                        "necesidad_id": necesidad_sel,
                        "etapa": et,
                        "iteracion": it,
                        "prompt": "",
                        "respuesta_esperada": "",
                        "respuesta_obtenida": "",
                        "acierto": "",
                        "cambio_aplicado": "",
                    })
            df_init = pd.DataFrame(filas_iniciales)
            df_init.to_csv(nombre_archivo, index=False, header=False)

        df_csv = pd.read_csv(
            nombre_archivo, header=None, names=columnas_oficiales, dtype=str
        )

        iteraciones_ocupadas = df_csv[
            (df_csv["necesidad_id"] == necesidad_sel)
            & (df_csv["etapa"] == etapa_sel)
            & (df_csv["prompt"].notna())
            & (df_csv["prompt"] != "")
            & (df_csv["prompt"].str.lower() != "nan")
        ]
        numero_iteracion = len(iteraciones_ocupadas) + 1

        if numero_iteracion <= 10:
            mask = (
                (df_csv["necesidad_id"] == necesidad_sel)
                & (df_csv["etapa"] == etapa_sel)
                & (df_csv["iteracion"].astype(str) == str(numero_iteracion))
            )

            df_csv.loc[mask, "matricula"] = str(matricula_alumno)
            df_csv.loc[mask, "prompt"] = str(prompt)
            df_csv.loc[mask, "respuesta_obtenida"] = str(resultado_obtenido)
            df_csv.loc[mask, "acierto"] = str(0 if hubo_error else 1)
            df_csv.loc[mask, "cambio_aplicado"] = (
                "ninguno"
                if etapa_sel == "inicial"
                else f"aplicando {etapa_sel}"
            )

            df_csv.to_csv(
                nombre_archivo, index=False, header=False, encoding="utf-8"
            )

            # =====================================================================
            # LOG DETALLADO DE TRAZA (JSONL) PARA AUDITORÍA / ANÁLISIS
            # =====================================================================
            registro_traza = {
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "matricula": matricula_alumno,
                "necesidad": necesidad_sel,
                "etapa": etapa_sel,
                "iteracion": numero_iteracion,
                "modelo": "llama3",
                "latencia_ms": latencia_ms,
                "prompt_usuario": prompt,
                "contexto_rag": contexto_rag,
                "respuesta_cruda_ia": respuesta_cruda,
                "sql_generado": sql_generado,
                "estado": "error" if hubo_error else "ok",
                "resultado_o_error": resultado_obtenido,
            }
            with open("logs_traza_eder.jsonl", "a", encoding="utf-8") as f_log:
                f_log.write(
                    json.dumps(registro_traza, ensure_ascii=False) + "\n"
                )

            st.success(
                f"📁 Iteración {numero_iteracion}/10 guardada en"
                f" {nombre_archivo} y traza registrada en"
                f" logs_traza_eder.jsonl ({latencia_ms} ms)"
            )
        else:
            st.warning(
                f"⚠️ Ya completaste las 10 iteraciones de la etapa '{etapa_sel}'"
                f" para {necesidad_sel}."
            )