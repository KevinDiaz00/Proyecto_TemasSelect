import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
import ollama

# -----------------------------------------------------------------------------
# 1. CONFIGURACIÓN DE LA PÁGINA Y CONEXIÓN A MYSQL
# -----------------------------------------------------------------------------
st.set_page_config(page_title="Dashboard del Negocio", layout="wide")


@st.cache_resource
def init_connection():
    # REEMPLAZA 'TU_CONTRASEÑA' POR TU CLAVE REAL DE MYSQL
    return create_engine('mysql+pymysql://root:TU_CONTRASEÑA@localhost:3306/supermarket')


engine = init_connection()

# -----------------------------------------------------------------------------
# 2. MENÚ LATERAL (SIDEBAR)
# -----------------------------------------------------------------------------
st.sidebar.title("📊 Panel de Control")
st.sidebar.markdown("Elige lo que quieres revisar hoy:")

opcion = st.sidebar.radio(
    "Navegación",
    [
        "1. Ganancias Reales y Ventas",
        "2. Socios vs Clientes Normales",
        "3. Calidad y Satisfacción (Problemas)",
        "4. Horarios con Más Movimiento",
        "5. Comparativa de Sucursales",
        "6. Asistente Inteligente (Chat)"
    ],
    label_visibility="collapsed"
)

st.sidebar.divider()
st.sidebar.caption("Conectado a la base de datos de 10,000 registros.")

# -----------------------------------------------------------------------------
# 3. SECCIONES DEL DASHBOARD
# -----------------------------------------------------------------------------

if opcion == "1. Ganancias Reales y Ventas":
    st.title("📈 1. ¿Cuánto estamos ganando realmente?")
    st.markdown(
        "Aquí ves el dinero total que ingresó a caja y la ganancia limpia descontando lo que costó la mercancía.")

    query_totales = "SELECT SUM(Total) AS Total_Ventas, SUM(gross_income) AS Ganancia_Neta FROM ventas;"
    df_totales = pd.read_sql(query_totales, con=engine)

    ventas = df_totales["Total_Ventas"].iloc[0] or 0
    ganancia = df_totales["Ganancia_Neta"].iloc[0] or 0

    col1, col2 = st.columns(2)
    col1.metric(label="Ventas Totales en Caja", value=f"${ventas:,.2f}")
    col2.metric(label="Ganancia Neta para el Negocio", value=f"${ganancia:,.2f}")

    with st.expander("🔍 Ver consulta SQL utilizada"):
        st.code(query_totales, language="sql")

    st.subheader("Evolución de las ventas día a día")
    query_linea = """
        SELECT Date, SUM(Total) AS Ventas 
        FROM ventas 
        GROUP BY Date 
        ORDER BY STR_TO_DATE(Date, '%%m/%%d/%%Y') ASC;
    """
    df_ingresos = pd.read_sql(query_linea, con=engine)
    if not df_ingresos.empty:
        df_ingresos['Date'] = pd.to_datetime(df_ingresos['Date'])
        st.line_chart(df_ingresos.set_index("Date"))

    with st.expander("🔍 Ver consulta SQL del histórico"):
        st.code(query_linea, language="sql")

elif opcion == "2. Socios vs Clientes Normales":
    st.title("🤝 2. Socios con Membresía vs. Clientes Normales")
    st.markdown("Descubre si los clientes con tarjeta de socio realmente gastan más que los clientes ocasionales.")

    query_clientes = """
        SELECT Customer_type AS Tipo_Cliente, COUNT(*) AS Cantidad_Visitas, SUM(Total) AS Dinero_Generado
        FROM ventas 
        GROUP BY Customer_type;
    """
    df_clientes = pd.read_sql(query_clientes, con=engine)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Número de Compras")
        st.bar_chart(df_clientes.set_index("Tipo_Cliente")["Cantidad_Visitas"])
    with col2:
        st.subheader("Dinero Total Dejado en Caja")
        st.bar_chart(df_clientes.set_index("Tipo_Cliente")["Dinero_Generado"])

    with st.expander("🔍 Ver consulta SQL de clientes"):
        st.code(query_clientes, language="sql")

elif opcion == "3. Calidad y Satisfacción (Problemas)":
    st.title("⚠️ 3. Detección de Clientes Descontentos")
    st.markdown(
        "Monitorea las compras donde el cliente calificó el servicio con menos de 5 estrellas para corregir errores rápido.")

    query_fugas = """
        SELECT Invoice_ID, Branch, City, Customer_type, Product_line, Rating, Payment 
        FROM ventas 
        WHERE Rating < 5 
        ORDER BY Rating ASC 
        LIMIT 20;
    """
    df_fugas = pd.read_sql(query_fugas, con=engine)

    st.metric(label="Total de Quejas / Calificaciones Bajas (< 5)", value=len(df_fugas))
    if not df_fugas.empty:
        st.warning("Atención: Estas son las transacciones con peor calificación reportada.")
        st.dataframe(df_fugas, use_container_width=True)

    with st.expander("🔍 Ver consulta SQL de quejas"):
        st.code(query_fugas, language="sql")

elif opcion == "4. Horarios con Más Movimiento":
    st.title("⏰ 4. Horarios de Mayor Demanda")
    st.markdown("Identifica qué tipo de productos se llevan más para saber qué reponer en los estantes.")

    query_productos = """
        SELECT Product_line AS Producto, SUM(Quantity) AS Unidades_Vendidas 
        FROM ventas 
        GROUP BY Product_line 
        ORDER BY Unidades_Vendidas DESC;
    """
    df_inventario = pd.read_sql(query_productos, con=engine).set_index("Producto")
    st.bar_chart(df_inventario)

    with st.expander("🔍 Ver consulta SQL de productos"):
        st.code(query_productos, language="sql")

elif opcion == "5. Comparativa de Sucursales":
    st.title("🏢 5. ¿Cómo van las sucursales?")
    st.markdown("Compara el rendimiento de Ciudad de México, Guadalajara y Monterrey en ventas y atención al cliente.")

    query_branch = """
        SELECT Branch, City, ROUND(AVG(Rating), 2) AS Calificacion_Promedio, SUM(Total) AS Ventas_Totales 
        FROM ventas 
        GROUP BY Branch, City 
        ORDER BY Branch;
    """
    df_eficiencia = pd.read_sql(query_branch, con=engine)
    st.dataframe(df_eficiencia, use_container_width=True)

    st.subheader("Ventas por Sucursal")
    st.bar_chart(df_eficiencia.set_index("Branch")["Ventas_Totales"])

    with st.expander("🔍 Ver consulta SQL de sucursales"):
        st.code(query_branch, language="sql")

elif opcion == "6. Asistente Inteligente (Chat)":
    st.title("💬 6. Pregúntale a tu Asistente de IA")
    st.markdown(
        "Escribe en español cualquier duda sobre tus 10,000 registros y la IA consultará la base de datos por ti.")

    # Inicializar el estado de la sesión si no existe
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "historial_pruebas" not in st.session_state:
        st.session_state.historial_pruebas = []

    # Mostrar mensajes anteriores del chat
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Ej: ¿Cuál fue el producto menos vendido?"):
        with st.chat_message("user"):
            st.markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        esquema_db = """
        Tabla: ventas
        Columnas:
        - Invoice_ID, Branch, City, Customer_type, Gender
        - Product_line, Unit_price, Quantity, Tax_5, Total
        - Date, Time, Payment, cogs, gross_margin_percentage
        - gross_income, Rating
        """

        prompt_sistema = f"""
        Eres un experto en bases de datos MySQL. 
        Dada la siguiente estructura de la tabla:
        {esquema_db}

        REGLAS ESTRICTAS PARA GENERAR EL SQL:
        1. Genera ÚNICAMENTE la consulta SQL ejecutable, sin explicaciones ni bloques de formato markdown (como ```sql).
        2. La columna 'Date' es de tipo VARCHAR con formato 'MM/DD/YYYY'. Si necesitas ordenar o filtrar por fecha, usa siempre STR_TO_DATE(Date, '%%m/%%d/%%Y').
        3. Si usas funciones de agregación (SUM, COUNT, AVG) junto con la columna Date o cualquier otra columna no agregada, SIEMPRE debes incluir la cláusula GROUP BY correspondiente para cumplir con el modo ONLY_FULL_GROUP_BY de MySQL.
        4. Evita funciones complejas de ventanas (como LAG) o de fechas relativas (como CURDATE) si se pueden resolver con consultas simples de agrupación o filtros directos.

        EJEMPLOS DE COMPORTAMIENTO ESPERADO:

        Pregunta: ¿Cuántas transacciones hay en total?
        SQL: SELECT COUNT(*) AS Total_Transacciones FROM ventas;

        Pregunta: ¿Cuál es el total de unidades vendidas por producto?
        SQL: SELECT Product_line, SUM(Quantity) AS Total_Unidades FROM ventas GROUP BY Product_line ORDER BY Total_Unidades DESC;

        Pregunta: Muéstrame las ventas totales agrupadas por fecha
        SQL: SELECT Date, SUM(Total) AS Ventas_Por_Dia FROM ventas GROUP BY Date ORDER BY STR_TO_DATE(Date, '%%m/%%d/%%Y') ASC;
        """

        try:
            response = ollama.chat(model='llama3', messages=[
                {'role': 'system', 'content': prompt_sistema},
                {'role': 'user', 'content': prompt}
            ])
            sql_generado = response['message']['content'].strip().replace("```sql", "").replace("```", "")

            # Guardar siempre en el registro global de pruebas
            st.session_state.historial_pruebas.append({
                "N° Prueba": len(st.session_state.historial_pruebas) + 1,
                "Pregunta": prompt,
                "SQL Generado": sql_generado
            })

            # Ejecutar consulta en la base de datos
            df_resultado = pd.read_sql(sql_generado, con=engine)

            with st.chat_message("assistant"):
                st.write("**Resultado encontrado:**")
                st.dataframe(df_resultado)

                with st.expander("🔍 Ver código SQL generado en este intento"):
                    st.code(sql_generado, language="sql")

            st.session_state.messages.append({
                "role": "assistant",
                "content": f"¡Consulta ejecutada con éxito! SQL generado: `{sql_generado}`"
            })
        except Exception as e:
            with st.chat_message("assistant"):
                st.error(f"Hubo un error al procesar tu pregunta con la IA o MySQL: {e}")

    # --- SECCIÓN FIJA DE AUDITORÍA Y HISTORIAL DE PRUEBAS ---
    st.divider()
    st.subheader("📊 Historial de Iteraciones y Estabilidad")
    if st.session_state.historial_pruebas:
        df_pruebas = pd.DataFrame(st.session_state.historial_pruebas)
        st.dataframe(df_pruebas, use_container_width=True)
    else:
        st.info(
            "Aún no has hecho preguntas en esta sesión. Escribe una pregunta en el chat arriba para empezar a registrar las iteraciones.")