import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import math, os
from streamlit_option_menu import option_menu
from estilos import aplicar_estilos, dibujar_barqueta_visual
from etiquetas import EtiquetaCocinaGava, extraer_ing, asignar_proveedor

st.set_page_config(page_title="GavaChef Enterprise ERP", layout="wide", initial_sidebar_state="expanded")
aplicar_estilos()

@st.cache_data
def cargar_datos(file_c, file_p):
    if file_c is not None: dc = pd.read_excel(file_c)
    elif os.path.exists("centros.xlsx"): dc = pd.read_excel("centros.xlsx")
    else:
        filas = []
        cfgs = [("Zaragoza", "Residencia", "Barqueta G/L 60", "Fria", "Lunes produce viernes / Jueves no produce", "Ruta Zaragoza (Lun/Mié)", 1, 15),
                ("Barcelona", "Empresas", "Barqueta G/L 60 si <5 barqueta pequeña", "Fria", "Lunes produce jueves", "Ruta BCN Norte (Lun/Mié/Vie)", 16, 30),
                ("L'Anoia", "Colegio", "Gastros + dietas barqueta", "Caliente", "Diario", "Ruta Anoia Caliente (7:30h)", 31, 38),
                ("Tarragona", "Guardería", "Barqueta G/L 60", "Fria", "Martes produce viernes", "Ruta Tarragona (Mié/Vie)", 39, 43),
                ("Girona", "Residencia", "Barqueta G/L 60", "Fria", "Miércoles produce lunes", "Ruta Girona (Jueves)", 44, 46)]
        for pob, tip, env, lin, prd, rut, ini, fin in cfgs:
            for n in range(ini, fin + 1):
                filas.append({"Centros": f"Centro {n:02d}", "Poblacion": pob, "tipo": tip, "Envases": env, "tipo de linea": lin, "Produccion": prd, "Ruta": rut})
        dc = pd.DataFrame(filas)
    dc.columns = [str(c).strip() for c in dc.columns]

    if file_p is not None: dp = pd.read_excel(file_p)
    elif os.path.exists("platos.xlsx"): dp = pd.read_excel("platos.xlsx")
    else:
        dp = pd.DataFrame([
            {"ee_codplato": 2258818, "ee_plato": "MACARRONES INTEGRALES CON SALSA DE VERDURAS", "ee_peso": 172, "ee_ingredientes": "Tomate Salsa 43.6% -- Macarrón Integral 37.79% -- Pisto Verduras 14.53%", "ee_alergias": "GLUTEN, APIO(T)"},
            {"ee_codplato": 2258824, "ee_plato": "POLLO ASADO AL HORNO CON PATATAS PANADERA", "ee_peso": 280, "ee_ingredientes": "Contramuslo Pollo 55.0% -- Patata Panadera 35.0% -- Cebolla 5.5%", "ee_alergias": "SULFITOS"},
            {"ee_codplato": 2258831, "ee_plato": "CREMA DE CALABACÍN Y QUESITOS SUAVES", "ee_peso": 250, "ee_ingredientes": "Calabacín Fresco 58.0% -- Patata Blanca 22.0% -- Puerro 10.0%", "ee_alergias": "LÁCTEOS"},
            {"ee_codplato": 2258845, "ee_plato": "LENTEJAS ESTOFADAS CON VERDURAS", "ee_peso": 260, "ee_ingredientes": "Lenteja Pardina 42.0% -- Zanahoria 15.0% -- Patata 18.0%", "ee_alergias": "APIO(T)"}
        ])
    dp.columns = [str(c).strip() for c in dp.columns]
    return dc, dp.dropna(subset=["ee_plato"]).drop_duplicates(subset=["ee_plato"])

with st.sidebar:
    st.markdown('<div class="brand-box"><p class="brand-title">GAVACHEF ERP</p><p class="brand-sub">Unidad Central Gavà · v6.0</p></div>', unsafe_allow_html=True)
    modulo = option_menu(None, [
        "Dashboard y Producción", "Planificación Mensual Menús", "Dietas Especiales Fijas",
        "Recetas y Productos", "Etiquetas Termosellado", "Compras e Inventario",
        "Costes y Escandallos", "Calidad y APPCC", "Expediciones y Albaranes", "Centros y Rutas"
    ], icons=["grid-1x2", "calendar-month", "heart-pulse", "journal-text", "upc-scan", "cart3", "currency-euro", "shield-check", "truck", "building"], default_index=0)
    st.markdown("---")
    with st.expander("Importar Maestros (.xlsx)", expanded=False):
        f_centros = st.file_uploader("1. Excel Centros", type=["xlsx"])
        f_platos = st.file_uploader("2. Excel Platos", type=["xlsx"])

df_c, df_p = cargar_datos(f_centros, f_platos)
st.markdown(f'<div class="erp-header"><div><div class="breadcrumb">GavaChef ERP / {modulo}</div><h1 class="page-title">{modulo}</h1></div><div class="status-pill">RGSEAA 26.013781/B · {len(df_c)} Centros · {len(df_p)} Recetas</div></div>', unsafe_allow_html=True)

platos_list = df_p["ee_plato"].tolist()
if "dietas_df" not in st.session_state or len(st.session_state.dietas_df) != len(df_c):
    df_d = df_c[["Centros", "Poblacion", "tipo", "tipo de linea", "Ruta"]].copy()
    df_d["Triturado"] = [4 if "residencia" in str(t).lower() else 0 for t in df_d["tipo"]]
    df_d["Sin_Gluten"], df_d["Sin_Lactosa"], df_d["Astringente"] = 2, 1, 0
    st.session_state.dietas_df = df_d

if "plan_df" not in st.session_state or len(st.session_state.plan_df) != len(df_c):
    df_t = df_c.copy()
    df_t["Plato"] = [platos_list[i % len(platos_list)] for i in range(len(df_t))]
    df_t["Comensales"] = [45 if "guarderia" in str(t).lower() else 55 for t in df_t["tipo"]]
    st.session_state.plan_df = df_t

df_ed = st.session_state.plan_df.merge(st.session_state.dietas_df[["Centros", "Triturado", "Sin_Gluten", "Sin_Lactosa", "Astringente"]], on="Centros", how="left")
fecha_elab, res_prod, compras_list, etiqs_list = datetime.now(), [], [], []

for _, r in df_ed.iterrows():
    tot_d = int(r[["Triturado", "Sin_Gluten", "Sin_Lactosa", "Astringente"]].sum())
    tot_rac = int(r["Comensales"]) + tot_d
    if tot_rac <= 0: continue
    ip = df_p[df_p["ee_plato"] == r["Plato"]].iloc[0]
    pg = float(ip["ee_peso"]) if pd.notna(ip["ee_peso"]) and float(ip["ee_peso"]) > 0 else 200.0
    kg = round((tot_rac * pg) / 1000, 2)
    es_f = "fria" in str(r["tipo de linea"]).lower()
    env = str(r["Envases"])
    env_f, b_tot = ("Barqueta Pequeña (<5)", tot_rac) if ("menor a 5" in env.lower() and tot_rac < 5) else (env, max(1, math.ceil(kg / 3.5)))
    pb, cad = round(kg / b_tot, 2), (fecha_elab + timedelta(days=7) if es_f else fecha_elab)
    lote = f"L{fecha_elab.strftime('%y%m%d')}-{ip['ee_codplato']}"
    res_prod.append({"Centro": r["Centros"], "Comarca": r["Poblacion"], "Tipologia": r["tipo"], "Ruta": r["Ruta"], "Linea": "FRIA" if es_f else "CALIENTE", "Plato": r["Plato"], "Cod_Plato": ip["ee_codplato"], "Comensales": int(r["Comensales"]), "Dietas": tot_d, "Total_Kg": kg, "Envase": env_f, "Bandejas": b_tot, "Coste_EUR": round(tot_rac * 1.35, 2), "Lote": lote, "Caducidad": cad.strftime("%d-%m-%Y")})
    for nom, _, kg_i in extraer_ing(ip["ee_ingredientes"], kg):
        compras_list.append({"Producto": nom, "Proveedor": asignar_proveedor(nom), "Kg": kg_i})
    for b in range(1, b_tot + 1):
        etiqs_list.append((es_f, {"centro": r["Centros"], "poblacion": r["Poblacion"], "plato": r["Plato"], "ingredientes": ip["ee_ingredientes"], "peso_bandeja": f"{pb:.2f}", "fecha_cad": cad.strftime("%d-%m-%Y"), "lote": lote, "num_actual": b, "num_total": b_tot}))

df_res = pd.DataFrame(res_prod)

if modulo == "Dashboard y Producción":
    c1, c2, c3, c4 = st.columns(4)
    d_coc = c1.selectbox("Día Cocinado:", ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"])
    d_env = c2.selectbox("Día Envasado:", ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"], index=1)
    s_rut = c3.selectbox("Ruta:", ["Todas"] + sorted(df_res["Ruta"].dropna().unique().tolist()))
    s_lin = c4.selectbox("Línea:", ["Todas", "FRIA", "CALIENTE"])
    df_v = df_res.copy()
    if s_rut != "Todas": df_v = df_v[df_v["Ruta"] == s_rut]
    if s_lin != "Todas": df_v = df_v[df_v["Linea"] == s_lin]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Menús + Dietas", int(df_v["Comensales"].sum() + df_v["Dietas"].sum()))
    k2.metric("Total Kg Cocina", f"{df_v['Total_Kg'].sum():.1f} kg")
    k3.metric("Etiquetas", int(df_v["Bandejas"].sum()))
    k4.metric("Coste Est.", f"{df_v['Coste_EUR'].sum():.2f} €")
    t1, t2 = st.tabs(["🔥 Línea Caliente", "❄️ Línea Fría"])
    with t1:
        for _, row in df_v[df_v["Linea"] == "CALIENTE"].iterrows():
            st.markdown(f'<div class="order-card"><strong>{row["Centro"]} · {row["Comarca"]}</strong> | {row["Plato"]} | <strong>{row["Total_Kg"]} kg</strong> ({row["Bandejas"]} uds)</div>', unsafe_allow_html=True)
    with t2:
        for _, row in df_v[df_v["Linea"] == "FRIA"].iterrows():
            st.markdown(f'<div class="order-card"><strong>{row["Centro"]} · {row["Comarca"]}</strong> | {row["Plato"]} | <strong>{row["Total_Kg"]} kg</strong> ({row["Bandejas"]} uds) | Cad: {row["Caducidad"]}</div>', unsafe_allow_html=True)

elif modulo == "Planificación Mensual Menús":
    c1, c2 = st.columns(2)
    m_lin = c1.selectbox("Línea:", ["Línea Fría", "Línea Caliente"])
    m_tip = c2.selectbox("Tipología:", ["Colegio", "Residencia", "Empresas"])
    cols = st.columns(5)
    for i, dia in enumerate(["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]):
        with cols[i]:
            st.markdown(f'<div class="menu-day-card"><strong>{dia}</strong><br><br>1º: {platos_list[i%len(platos_list)][:30]}<br><strong>0.55 €</strong><br><br>2º: {platos_list[(i+1)%len(platos_list)][:30]}<br><strong>0.85 €</strong><br><hr>Total Menú: <strong>1.40 €</strong></div>', unsafe_allow_html=True)

elif modulo == "Dietas Especiales Fijas":
    df_act = st.session_state.dietas_df[st.session_state.dietas_df[["Triturado", "Sin_Gluten", "Sin_Lactosa", "Astringente"]].sum(axis=1) > 0]
    ed = st.data_editor(df_act, use_container_width=True, hide_index=True)
    st.session_state.dietas_df.update(ed)

elif modulo == "Recetas y Productos":
    b = st.text_input(f"Buscar entre las {len(platos_list)} recetas:")
    filt = [p for p in platos_list if b.lower() in p.lower()] if b else platos_list
    ps = st.selectbox("Receta:", filt if filt else platos_list)
    pi = df_p[df_p["ee_plato"] == ps].iloc[0]
    c1, c2 = st.columns([1, 2])
    with c1: st.markdown(dibujar_barqueta_visual(pi["ee_plato"], pi["ee_peso"]), unsafe_allow_html=True)
    with c2:
        st.subheader(pi["ee_plato"])
        st.write(f"Código: {pi['ee_codplato']} | Ración: {pi['ee_peso']} g | Alérgenos: {pi['ee_alergias']}")
        for ing in str(pi["ee_ingredientes"]).split("--"): st.write("- " + ing.strip())

else:
    from vistas import mostrar_modulo_extra
    mostrar_modulo_extra(modulo, etiqs_list, compras_list, df_res, df_c)
