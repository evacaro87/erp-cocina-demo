import streamlit as st
import pandas as pd
import calendar
from datetime import datetime, timedelta, date
from streamlit_option_menu import option_menu
from estilos import aplicar_estilos
from datos import cargar_maestros
from utilidades import exportar_excel_bytes
from finanzas import render_compras, render_inventario, render_escandallos, render_costes, render_cuenta_explotacion
from operaciones import render_planificacion_mensual, render_dietas_especificas, render_recetas_y_ranking, render_etiquetas_in_situ
from vistas import render_calidad_appcc, render_albaranes
from nube import guardar_hoja_nube

st.set_page_config(page_title="GavaChef Enterprise ERP", layout="wide", initial_sidebar_state="expanded")
aplicar_estilos()

df_c, df_p = cargar_maestros()
if "df_centros" not in st.session_state:
    st.session_state["df_centros"] = df_c.copy()
df_centros_actual = st.session_state["df_centros"]
platos_list = df_p["ee_plato"].tolist()

DIAS_ES = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
anio_actual = datetime.now().year
num_dias = 366 if calendar.isleap(anio_actual) else 365
dias_anuales = [date(anio_actual, 1, 1) + timedelta(days=i) for i in range(num_dias)]

hoy = datetime.now().date()
if hoy not in dias_anuales:
    hoy = dias_anuales[0]

def formatear_fecha_es(d: date) -> str:
    return f"{d.strftime('%d/%m/%Y')} ({DIAS_ES[d.weekday()]})"

@st.cache_data
def calcular_produccion(df_centros: pd.DataFrame, df_platos: pd.DataFrame, fechas: tuple) -> pd.DataFrame:
    fechas_ord = sorted(fechas)
    mult_dias = len(fechas_ord)
    lote_fecha = fechas_ord[0].strftime('%y%m%d')
    platos = df_platos["ee_plato"].tolist()
    
    res_prod = []
    for idx, r in df_centros.iterrows():
        plato_asig = platos[idx % len(platos)]
        ip = df_platos[df_platos["ee_plato"] == plato_asig].iloc[0]
        pg = float(ip["ee_peso"]) if pd.notna(ip["ee_peso"]) and float(ip["ee_peso"]) > 0 else 220.0
        com = (45 if "guarderia" in str(r["tipo"]).lower() else 55) * mult_dias
        kg = round((com * pg) / 1000, 2)
        es_f = "fria" in str(r["tipo de linea"]).lower()
        
        res_prod.append({
            "Centro": r["Centros"],
            "Comarca": r["Poblacion"],
            "Tipologia": r["tipo"],
            "Ruta": r["Ruta"],
            "Linea": "FRÍA" if es_f else "CALIENTE",
            "Plato": plato_asig,
            "Cod_Plato": ip["ee_codplato"],
            "Comensales": com,
            "Total_Kg": kg,
            "Lote": f"L{lote_fecha}-{ip['ee_codplato']}"
        })
    return pd.DataFrame(res_prod)

with st.sidebar:
    st.markdown(
        '<div class="brand-box"><p class="brand-title">GAVACHEF ERP</p>'
        '<p class="brand-sub">Unidad Central Gavà · v7.1</p></div>',
        unsafe_allow_html=True
    )
    modulo = option_menu(
        None,
        [
            "Dashboard y Producción",
            "Planificación Mensual Menús",
            "Dietas Específicas",
            "Recetas y Productos",
            "Escandallos",
            "Etiquetas Termosellado",
            "Compras",
            "Albaranes",
            "Inventario",
            "Costes",
            "Cuenta de Explotación",
            "Calidad y APPCC",
            "Centros y Rutas"
        ],
        icons=[
            "grid-1x2", "calendar-month", "heart-pulse", "journal-text",
            "calculator", "upc-scan", "cart3", "receipt", "box-seam",
            "graph-up-arrow", "pie-chart", "shield-check", "building"
        ],
        default_index=0
    )

st.markdown(
    f'<div class="erp-header"><div><div class="breadcrumb">GavaChef ERP / Planta Gavà / {modulo}</div>'
    f'<h1 class="page-title">{modulo}</h1></div>'
    f'<div class="status-pill">RGSEAA 26.013781/B · {len(df_centros_actual)} Centros · {len(df_p)} Recetas</div></div>',
    unsafe_allow_html=True
)

modulos_con_calendario = [
    "Dashboard y Producción",
    "Dietas Específicas",
    "Etiquetas Termosellado",
    "Compras",
    "Albaranes",
    "Calidad y APPCC"
]

if modulo in modulos_con_calendario:
    fechas_sel = st.multiselect(
        "📅 Calendario Anual de Operaciones (Selecciona 1 día o mantén pulsado CTRL para seleccionar varios días):",
        options=dias_anuales,
        default=[hoy],
        format_func=formatear_fecha_es
    )
    if not fechas_sel:
        fechas_sel = [hoy]
else:
    fechas_sel = [hoy]

df_res = calcular_produccion(df_centros_actual, df_p, tuple(fechas_sel))
mult_dias = len(fechas_sel)
fecha_inicio_str = sorted(fechas_sel)[0].strftime("%d/%m/%Y")

if modulo == "Dashboard y Producción":
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Días Seleccionados", f"{mult_dias} día(s)", f"Inicio: {fecha_inicio_str}")
    k2.metric("Menús Acumulados", f"{int(df_res['Comensales'].sum()):,}".replace(",", "."))
    k3.metric("Producción Total (Kg)", f"{df_res['Total_Kg'].sum():,.1f} kg")
    k4.metric("Centros Activos", len(df_res))

    hojas_rutas = {"Produccion_Global": df_res}
    for ruta, grupo in df_res.groupby("Ruta"):
        hojas_rutas[str(ruta)] = grupo.sort_values(["Linea", "Centro"])
    excel_rutas = exportar_excel_bytes(hojas_rutas)
    st.download_button(
        "🚚 Descargar Hojas de Ruta y Reparto en Excel (Agrupado por Ruta)",
        data=excel_rutas,
        file_name=f"Hojas_Ruta_GavaChef_{sorted(fechas_sel)[0].strftime('%Y%m%d')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    
    t1, t2 = st.tabs(["🔥 Línea Caliente", "❄️ Línea Fría"])
    with t1:
        st.dataframe(df_res[df_res["Linea"] == "CALIENTE"], use_container_width=True, hide_index=True)
    with t2:
        st.dataframe(df_res[df_res["Linea"] == "FRÍA"], use_container_width=True, hide_index=True)

elif modulo == "Planificación Mensual Menús":
    render_planificacion_mensual(platos_list)
elif modulo == "Dietas Específicas":
    render_dietas_especificas(df_centros_actual, platos_list)
elif modulo == "Recetas y Productos":
    render_recetas_y_ranking(df_p)
elif modulo == "Escandallos":
    render_escandallos(df_p)
elif modulo == "Etiquetas Termosellado":
    render_etiquetas_in_situ(df_res, sorted(fechas_sel))
elif modulo == "Compras":
    render_compras(df_res, df_p)
elif modulo == "Albaranes":
    render_albaranes(df_res, df_p)
elif modulo == "Inventario":
    render_inventario()
elif modulo == "Costes":
    render_costes()
elif modulo == "Cuenta de Explotación":
    render_cuenta_explotacion()
elif modulo == "Calidad y APPCC":
    render_calidad_appcc(df_res, df_p)
elif modulo == "Centros y Rutas":
    st.info("💡 Edita las celdas y pulsa 'Guardar Centros en Google Sheets' para sincronizar en la nube.")
    df_editado = st.data_editor(st.session_state["df_centros"], use_container_width=True, hide_index=True, num_rows="dynamic")
    st.session_state["df_centros"] = df_editado
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("💾 Guardar Centros en Google Sheets", type="primary"):
            if guardar_hoja_nube("Centros", df_editado):
                st.success("✅ Centros guardados correctamente en Google Sheets.")
    with c2:
        st.download_button(
            "⬇️ Descargar centros.xlsx Actualizado",
            data=exportar_excel_bytes({"Centros": df_editado}),
            file_name="centros.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
