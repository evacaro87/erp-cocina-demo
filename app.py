import streamlit as st
import pandas as pd
import calendar
from datetime import datetime, timedelta, date
from streamlit_option_menu import option_menu
from estilos import aplicar_estilos
from datos import cargar_maestros, generar_necesidades_compra_df
from utilidades import exportar_excel_bytes
from finanzas import render_pedidos, render_compras, render_inventario, render_escandallos, render_costes, render_cuenta_explotacion
from operaciones import render_planificacion_mensual, render_dietas_especificas, render_recetas_y_ranking, render_etiquetas_in_situ, render_produccion_completa
from vistas import render_calidad_appcc, render_albaranes, render_mantenimiento_equipos, render_proveedores
from nube import guardar_hoja_nube, leer_hoja_nube

st.set_page_config(page_title="GavaChef Enterprise ERP", layout="wide", initial_sidebar_state="expanded")
aplicar_estilos()

df_c, df_p = cargar_maestros()
if "df_centros" not in st.session_state:
    st.session_state["df_centros"] = df_c.copy()
df_centros_actual = st.session_state["df_centros"]
platos_list = df_p["ee_plato"].tolist()

DIAS_ES = ["Lunes", "Martes", "Miercoles", "Jueves", "Viernes", "Sabado", "Domingo"]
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
    platos = df_platos["ee_plato"].tolist()
    
    res_prod = []
    for f_consumo in fechas_ord:
        for idx, r in df_centros.iterrows():
            plato_asig = platos[(idx + f_consumo.weekday()) % len(platos)]
            ip = df_platos[df_platos["ee_plato"] == plato_asig].iloc[0]
            pg = float(ip["ee_peso"]) if pd.notna(ip["ee_peso"]) and float(ip["ee_peso"]) > 0 else 220.0
            com = 45 if "guarderia" in str(r["tipo"]).lower() else 55
            kg = round((com * pg) / 1000, 2)
            es_f = "fria" in str(r["tipo de linea"]).lower()

            if es_f:
                f_cocinado = f_consumo - timedelta(days=2)
                f_reparto = f_consumo - timedelta(days=1)
                f_recepcion = f_cocinado - timedelta(days=1)
                f_pedido = f_recepcion - timedelta(days=1)
            else:
                f_cocinado = f_consumo
                f_reparto = f_consumo
                f_recepcion = f_consumo - timedelta(days=1)
                f_pedido = f_consumo - timedelta(days=2)

            lote_coc = f_cocinado.strftime('%y%m%d')
            res_prod.append({
                "Fecha_Consumo": f_consumo.strftime('%d/%m/%Y'),
                "Dia_Consumo": DIAS_ES[f_consumo.weekday()],
                "Linea": "FRIA" if es_f else "CALIENTE",
                "Cocinado_Envasado": f"{f_cocinado.strftime('%d/%m/%Y')} ({DIAS_ES[f_cocinado.weekday()]})",
                "Fecha_Cocinado_ISO": f_cocinado.strftime('%Y-%m-%d'),
                "Fecha_Reparto": f"{f_reparto.strftime('%d/%m/%Y')} ({DIAS_ES[f_reparto.weekday()]})",
                "Recepcion_Genero": f"{f_recepcion.strftime('%d/%m/%Y')} ({DIAS_ES[f_recepcion.weekday()]})",
                "Limite_Pedido_12h": f"{f_pedido.strftime('%d/%m/%Y')} <12:00h",
                "Centro": r["Centros"],
                "Comarca": r["Poblacion"],
                "Tipologia": r["tipo"],
                "Ruta": r["Ruta"],
                "Plato": plato_asig,
                "Cod_Plato": ip["ee_codplato"],
                "Comensales": com,
                "Total_Kg": kg,
                "Lote": f"L{lote_coc}-{ip['ee_codplato']}"
            })
    return pd.DataFrame(res_prod)

with st.sidebar:
    st.markdown(
        '<div class="brand-box"><p class="brand-title">GAVACHEF ERP</p>'
        '<p class="brand-sub">Unidad Central Gava - v7.5</p></div>',
        unsafe_allow_html=True
    )
    modulo = option_menu(
        None,
        [
            "Dashboard",
            "Produccion",
            "Planificacion Mensual Menus",
            "Dietas Especificas",
            "Recetas y Productos",
            "Escandallos",
            "Etiquetas Termosellado",
            "Pedidos",
            "Compras",
            "Albaranes",
            "Proveedores",
            "Inventario",
            "Costes",
            "Cuenta de Explotacion",
            "Calidad y APPCC",
            "Mantenimiento Equipos",
            "Centros y Rutas"
        ],
        icons=[
            "speedometer2", "fire", "calendar-month", "heart-pulse", "journal-text",
            "calculator", "upc-scan", "clipboard-check", "cart3", "receipt", "truck",
            "box-seam", "graph-up-arrow", "pie-chart", "shield-check", "tools", "building"
        ],
        default_index=0
    )

st.markdown(
    f'<div class="erp-header"><div><div class="breadcrumb">GavaChef ERP / Planta Gava / {modulo}</div>'
    f'<h1 class="page-title">{modulo}</h1></div>'
    f'<div class="status-pill">RGSEAA 26.013781/B - {len(df_centros_actual)} Centros - {len(df_p)} Recetas</div></div>',
    unsafe_allow_html=True
)

modulos_con_calendario = [
    "Dashboard",
    "Produccion",
    "Dietas Especificas",
    "Etiquetas Termosellado",
    "Pedidos",
    "Compras",
    "Albaranes",
    "Calidad y APPCC"
]

if modulo in modulos_con_calendario:
    fechas_sel = st.multiselect(
        "Calendario de Fecha de Consumo del Cliente (Selecciona 1 dia o manten pulsado CTRL para varios dias):",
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

if modulo == "Dashboard":
    st.markdown("### Resumen Ejecutivo de Planta")
    df_nec_dash = generar_necesidades_compra_df(df_res, df_p)
    coste_compra_dia = df_nec_dash["Coste_Estimado_EUR"].sum() if not df_nec_dash.empty else 0.0
    kg_compra_dia = df_nec_dash["Kg_A_Comprar_Con_Merma"].sum() if not df_nec_dash.empty else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Dias Consumo Seleccionados", f"{mult_dias} dia(s)", f"Inicio: {fecha_inicio_str}")
    k2.metric("Menus a Producir", f"{int(df_res['Comensales'].sum()):,}".replace(",", "."), f"{df_res['Centro'].nunique()} centros activos")
    k3.metric("Produccion Cocina", f"{df_res['Total_Kg'].sum():,.1f} kg", f"Caliente: {df_res[df_res['Linea']=='CALIENTE']['Total_Kg'].sum():,.1f} kg | Fria: {df_res[df_res['Linea']=='FRIA']['Total_Kg'].sum():,.1f} kg")
    k4.metric("Pedido Materia Prima", f"{kg_compra_dia:,.1f} kg", f"Estimado: {coste_compra_dia:,.2f} EUR")

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Reparto por Rutas y Lineas (Kg Totales)")
        df_rutas_res = df_res.groupby(["Ruta", "Linea"], as_index=False)[["Comensales", "Total_Kg"]].sum()
        st.dataframe(df_rutas_res, use_container_width=True, hide_index=True)
    with c2:
        st.markdown("#### Ultimos Albaranes Recepcionados")
        df_alb_dash = leer_hoja_nube("APPCC_Albaranes", pd.DataFrame())
        if not df_alb_dash.empty:
            cols_d = [c for c in ["Fecha_Recepcion", "Proveedor", "Num_Albaran", "Producto", "Verificacion_Pedido"] if c in df_alb_dash.columns]
            st.dataframe(df_alb_dash[cols_d].tail(6), use_container_width=True, hide_index=True)
        else:
            st.info("Aun no hay albaranes registrados en la nube.")

elif modulo == "Produccion":
    render_produccion_completa(df_res, sorted(fechas_sel))
elif modulo == "Planificacion Mensual Menus":
    render_planificacion_mensual(platos_list)
elif modulo == "Dietas Especificas":
    render_dietas_especificas(df_centros_actual, platos_list)
elif modulo == "Recetas y Productos":
    render_recetas_y_ranking(df_p)
elif modulo == "Escandallos":
    render_escandallos(df_p)
elif modulo == "Etiquetas Termosellado":
    render_etiquetas_in_situ(df_res, sorted(fechas_sel))
elif modulo == "Pedidos":
    render_pedidos(df_res, df_p, fecha_inicio_str)
elif modulo == "Compras":
    render_compras(df_res, df_p)
elif modulo == "Albaranes":
    render_albaranes(df_res, df_p)
elif modulo == "Proveedores":
    render_proveedores()
elif modulo == "Inventario":
    render_inventario()
elif modulo == "Costes":
    render_costes()
elif modulo == "Cuenta de Explotacion":
    render_cuenta_explotacion()
elif modulo == "Calidad y APPCC":
    render_calidad_appcc(df_res, df_p)
elif modulo == "Mantenimiento Equipos":
    render_mantenimiento_equipos()
elif modulo == "Centros y Rutas":
    st.info("Edita las celdas y pulsa 'Guardar Centros en Google Sheets' para sincronizar en la nube.")
    df_editado = st.data_editor(st.session_state["df_centros"], use_container_width=True, hide_index=True, num_rows="dynamic")
    st.session_state["df_centros"] = df_editado
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Guardar Centros en Google Sheets", type="primary"):
            if guardar_hoja_nube("Centros", df_editado):
                st.success("Centros guardados correctamente en Google Sheets.")
    with c2:
        st.download_button(
            "Descargar centros.xlsx Actualizado",
            data=exportar_excel_bytes({"Centros": df_editado}),
            file_name="centros.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

