import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, date
import math
from streamlit_option_menu import option_menu
from estilos import aplicar_estilos
from datos import cargar_maestros
from finanzas import render_compras, render_inventario, render_escandallos, render_costes, render_cuenta_explotacion
from operaciones import render_planificacion_mensual, render_dietas_especificas, render_recetas_y_ranking, render_etiquetas_in_situ

st.set_page_config(page_title="GavaChef Enterprise ERP", layout="wide", initial_sidebar_state="expanded")
aplicar_estilos()

df_c, df_p = cargar_maestros()
platos_list = df_p["ee_plato"].tolist()

# Calendario anual completo (365 dias) para seleccion unica o multiple con Ctrl
anio_actual = datetime.now().year
dias_anuales = [date(anio_actual, 1, 1) + timedelta(days=i) for i in range(365)]
hoy = datetime.now().date()
if hoy not in dias_anuales: hoy = dias_anuales[0]

with st.sidebar:
    st.markdown('<div class="brand-box"><p class="brand-title">GAVACHEF ERP</p><p class="brand-sub">Unidad Central Gavà · v7.0</p></div>', unsafe_allow_html=True)
    modulo = option_menu(None, [
        "Dashboard y Producción",
        "Planificación Mensual Menús",
        "Dietas Específicas",
        "Recetas y Productos",
        "Escandallos",
        "Etiquetas Termosellado",
        "Compras",
        "Inventario",
        "Costes",
        "Cuenta de Explotación",
        "Calidad y APPCC",
        "Centros y Rutas"
    ], icons=["grid-1x2", "calendar-month", "heart-pulse", "journal-text", "calculator", "upc-scan", "cart3", "box-seam", "graph-up-arrow", "pie-chart", "shield-check", "building"], default_index=0)

# Cabecera superior con Calendario Anual Multiseleccion (Ctrl + Clic) en TODAS las secciones
st.markdown(f'<div class="erp-header"><div><div class="breadcrumb">GavaChef ERP / Planta Gavà / {modulo}</div><h1 class="page-title">{modulo}</h1></div><div class="status-pill">RGSEAA 26.013781/B · {len(df_c)} Centros · {len(df_p)} Recetas</div></div>', unsafe_allow_html=True)

fechas_sel = st.multiselect(
    "📅 Calendario Anual de Operaciones (Selecciona 1 día o mantén pulsado CTRL para seleccionar varios días a la vez):",
    options=dias_anuales,
    default=[hoy],
    format_func=lambda d: d.strftime("%d/%m/%Y (%A)")
)
if not fechas_sel: fechas_sel = [hoy]

# Base de produccion calculada segun dias seleccionados
mult_dias = len(fechas_sel)
res_prod = []
for idx, r in df_c.iterrows():
    plato_asig = platos_list[idx % len(platos_list)]
    ip = df_p[df_p["ee_plato"] == plato_asig].iloc[0]
    pg = float(ip["ee_peso"]) if pd.notna(ip["ee_peso"]) and float(ip["ee_peso"]) > 0 else 220.0
    com = (45 if "guarderia" in str(r["tipo"]).lower() else 55) * mult_dias
    kg = round((com * pg) / 1000, 2)
    es_f = "fria" in str(r["tipo de linea"]).lower()
    res_prod.append({
        "Centro": r["Centros"], "Comarca": r["Poblacion"], "Tipologia": r["tipo"],
        "Ruta": r["Ruta"], "Linea": "FRIA" if es_f else "CALIENTE",
        "Plato": plato_asig, "Cod_Plato": ip["ee_codplato"],
        "Comensales": com, "Total_Kg": kg, "Lote": f"L{fechas_sel[0].strftime('%y%m%d')}-{ip['ee_codplato']}"
    })
df_res = pd.DataFrame(res_prod)

if modulo == "Dashboard y Producción":
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Días Seleccionados", f"{mult_dias} día(s)", fechas_sel[0].strftime("%d/%m/%Y"))
    k2.metric("Menús Acumulados", int(df_res["Comensales"].sum()))
    k3.metric("Producción Total (Kg)", f"{df_res['Total_Kg'].sum():,.1f} kg")
    k4.metric("Centros Activos", len(df_res))
    t1, t2 = st.tabs(["🔥 Línea Caliente", "❄️ Línea Fría"])
    with t1: st.dataframe(df_res[df_res["Linea"] == "CALIENTE"], use_container_width=True, hide_index=True)
    with t2: st.dataframe(df_res[df_res["Linea"] == "FRIA"], use_container_width=True, hide_index=True)
elif modulo == "Planificación Mensual Menús":
    render_planificacion_mensual(platos_list)
elif modulo == "Dietas Específicas":
    render_dietas_especificas(df_c, platos_list)
elif modulo == "Recetas y Productos":
    render_recetas_y_ranking(df_p)
elif modulo == "Escandallos":
    render_escandallos(df_p)
elif modulo == "Etiquetas Termosellado":
    render_etiquetas_in_situ(df_res, fechas_sel)
elif modulo == "Compras":
    render_compras()
elif modulo == "Inventario":
    render_inventario()
elif modulo == "Costes":
    render_costes()
elif modulo == "Cuenta de Explotación":
    render_cuenta_explotacion()
elif modulo == "Calidad y APPCC":
    st.dataframe(df_res[["Lote", "Cod_Plato", "Plato", "Centro", "Ruta", "Linea"]], use_container_width=True, hide_index=True)
else:
    st.data_editor(df_c, use_container_width=True, hide_index=True)
