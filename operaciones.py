import streamlit as st
import pandas as pd
import math
from datetime import datetime, timedelta
from etiquetas import EtiquetaCocinaGava
from estilos import dibujar_barqueta_visual

def render_planificacion_mensual(platos_list):
    st.markdown("### Planificación Mensual de Menús y Coste Ideal")
    c1, c2, c3 = st.columns(3)
    lin = c1.selectbox("Línea de Producción:", ["Línea Fría", "Línea Caliente"])
    tip = c2.selectbox("Tipología Cliente:", ["Colegio", "Residencia", "Empresas"])
    sem = c3.selectbox("Semana del Mes:", ["Semana 1", "Semana 2", "Semana 3", "Semana 4"])
    mult = 1.0 if tip == "Colegio" else (1.15 if tip == "Residencia" else 1.35)
    
    # Cabecera con Coste Ideal por Plato y Menu Diario
    h1, h2, h3, h4 = st.columns(4)
    h1.metric("Coste Ideal 1º Plato", f"{0.48*mult:.2f} €", "Escandallo óptimo")
    h2.metric("Coste Ideal 2º Plato", f"{0.76*mult:.2f} €", "Proteína + guarnición")
    h3.metric("Coste Ideal Postre/Pan", f"{0.22*mult:.2f} €")
    h4.metric("Coste Ideal Menú Diario", f"{1.46*mult:.2f} €", f"{tip} · {lin}")

    cols = st.columns(5)
    for i, dia in enumerate(["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]):
        p1, p2 = platos_list[(i*2)%len(platos_list)], platos_list[(i*2+1)%len(platos_list)]
        with cols[i]:
            st.markdown(f'<div class="menu-day-card"><strong>{dia} ({sem})</strong><hr style="margin:6px 0;"><div style="font-size:0.78rem;"><strong>1º:</strong> {p1[:35]}...<br><span style="color:#16A34A; font-weight:600;">{0.48*mult:.2f} €</span></div><br><div style="font-size:0.78rem;"><strong>2º:</strong> {p2[:35]}...<br><span style="color:#16A34A; font-weight:600;">{0.76*mult:.2f} €</span></div><hr style="margin:6px 0;"><div style="font-weight:700; font-size:0.85rem;">Total Menú: {1.46*mult:.2f} €</div></div>', unsafe_allow_html=True)

def render_dietas_especificas(df_c, platos_list):
    st.markdown("### Gestión de Dietas Específicas (Producción Diaria y Asignación Fija)")
    if "dietas_maestro" not in st.session_state or len(st.session_state.dietas_maestro) != len(df_c):
        df_d = df_c[["Centros", "Poblacion", "tipo de linea"]].copy()
        df_d.columns = ["Centro", "Comarca", "Linea"]
        df_d["Tipo_Dieta"] = ["Triturado" if i%3==0 else ("Sin Gluten" if i%3==1 else "Sin Lactosa") for i in range(len(df_d))]
        df_d["Plato_Asignado"] = [platos_list[i % len(platos_list)] for i in range(len(df_d))]
        df_d["Raciones_Fijas"] = [4 if i%2==0 else 0 for i in range(len(df_d))]
        st.session_state.dietas_maestro = df_d

    t1, t2 = st.tabs(["📋 Producción Diaria Activa (Raciones > 0)", "⚙️ Configuración Fija Predeterminada por Centro"])
    with t1:
        df_act = st.session_state.dietas_maestro[st.session_state.dietas_maestro["Raciones_Fijas"] > 0]
        st.dataframe(df_act, use_container_width=True, hide_index=True)
    with t2:
        st.session_state.dietas_maestro = st.data_editor(
            st.session_state.dietas_maestro,
            column_config={"Plato_Asignado": st.column_config.SelectboxColumn("Plato Asignado", options=platos_list, width="large")},
            use_container_width=True, hide_index=True
        )

def render_recetas_y_ranking(df_p):
    platos = df_p["ee_plato"].tolist()
    c_sel, c_top1, c_top2 = st.columns([2, 1, 1])
    with c_sel:
        plato_sel = st.selectbox(f"🔎 Selecciona o escribe las primeras letras ({len(platos)} recetas):", platos)
    with c_top1:
        st.markdown("**🔥 Top Más Cocinados**")
        st.caption("1. Macarrones Boloñesa (1.850 rac/sem)\n2. Crema Calabacín (1.620 rac/sem)\n3. Pollo Asado Horno (1.490 rac/sem)")
    with c_top2:
        st.markdown("**💰 Top Más Rentables**")
        st.caption("1. Crema Calabacín (Margen 74%)\n2. Lentejas Estofadas (Margen 71%)\n3. Macarrones Verduras (Margen 68%)")

    pi = df_p[df_p["ee_plato"] == plato_sel].iloc[0]
    col_i, col_d = st.columns([1, 2])
    with col_i:
        st.markdown(dibujar_barqueta_visual(pi["ee_plato"], pi["ee_peso"]), unsafe_allow_html=True)
    with col_d:
        st.subheader(pi["ee_plato"])
        st.write(f"**Código:** {pi['ee_codplato']} | **Gramaje Ración:** {pi['ee_peso']} g | **Alérgenos:** {pi['ee_alergias']}")
        for ing in str(pi["ee_ingredientes"]).split("--"):
            st.write("- " + ing.strip())

def render_etiquetas_in_situ(df_res, fechas_sel):
    st.markdown("### Estación de Termosellado (100x120 mm) · Ajuste Dinámico de Capacidad por Plato")
    c1, c2 = st.columns(2)
    linea_filtro = c1.radio("Filtrar Línea de Impresión:", ["Línea Fría", "Línea Caliente"], horizontal=True)
    c2.info(f"Días seleccionados en calendario global: **{len(fechas_sel)} día(s)**")
    
    cod_lin = "FRIA" if "Fría" in linea_filtro else "CALIENTE"
    df_et = df_res[df_res["Linea"] == cod_lin].copy()
    if df_et.empty:
        st.warning("No hay producción asignada para esta línea en los filtros actuales.")
        return

    # Agrupar por plato para ajustar in situ cuantos kg caben por barqueta segun el volumen del alimento
    df_agrup = df_et.groupby(["Plato", "Cod_Plato", "Lote"], as_index=False).agg({"Comensales": "sum", "Total_Kg": "sum"})
    df_agrup["Capacidad_Barqueta_Kg"] = [1.8 if "sopa" in p.lower() or "crema" in p.lower() else (2.4 if "pollo" in p.lower() else 3.2) for p in df_agrup["Plato"]]
    
    st.markdown("**Ajusta in situ los kilos que caben por barqueta según el volumen del plato (ej. sopa vs contramuslos):**")
    df_ajustado = st.data_editor(
        df_agrup,
        column_config={"Capacidad_Barqueta_Kg": st.column_config.NumberInputColumn("Kg por Barqueta (Editable)", min_value=0.2, max_value=10.0, step=0.2)},
        use_container_width=True, hide_index=True
    )
    df_ajustado["Etiquetas_A_Imprimir"] = [max(1, math.ceil(r["Total_Kg"] / r["Capacidad_Barqueta_Kg"])) for _, r in df_ajustado.iterrows()]
    st.metric("Total Etiquetas Calculadas tras Ajuste", int(df_ajustado["Etiquetas_A_Imprimir"].sum()))

    if st.button("🖨️ Generar PDF Oficial (100x120 mm)", type="primary"):
        pdf = EtiquetaCocinaGava()
        f_elab = fechas_sel[0] if fechas_sel else datetime.now().date()
        f_cad = (f_elab + timedelta(days=7)).strftime("%d-%m-%Y") if cod_lin == "FRIA" else f_elab.strftime("%d-%m-%Y")
        for _, r in df_ajustado.iterrows():
            tot_b = int(r["Etiquetas_A_Imprimir"])
            peso_b = round(r["Total_Kg"] / tot_b, 2)
            for b in range(1, tot_b + 1):
                pdf.dibujar({"centro": "VARIOS / RUTA", "poblacion": "GAVÀ", "plato": r["Plato"], "ingredientes": "Ver ficha técnica oficial", "peso_bandeja": f"{peso_b:.2f}", "fecha_cad": f_cad, "lote": r["Lote"], "num_actual": b, "num_total": tot_b}, cod_lin == "FRIA")
        st.download_button("⬇️ Descargar Rollo Etiquetas PDF", data=bytes(pdf.output()), file_name="Etiquetas_Gava_Ajustadas.pdf", mime="application/pdf")
