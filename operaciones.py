import streamlit as st
import pandas as pd
import math
from datetime import datetime, timedelta
from etiquetas import EtiquetaCocinaGava
from estilos import dibujar_barqueta_visual
from nube import leer_hoja_nube, guardar_hoja_nube

def render_planificacion_mensual(platos_list):
    st.markdown("### Planificación Mensual de Menús y Coste Ideal")
    c1, c2, c3 = st.columns(3)
    lin = c1.selectbox("Línea de Producción:", ["Línea Fría", "Línea Caliente"])
    tip = c2.selectbox("Tipología Cliente:", ["Colegio", "Residencia", "Empresas"])
    sem = c3.selectbox("Semana del Mes:", ["Semana 1", "Semana 2", "Semana 3", "Semana 4"])
    mult = 1.0 if tip == "Colegio" else (1.15 if tip == "Residencia" else 1.35)
    
    h1, h2, h3, h4 = st.columns(4)
    h1.metric("Coste Ideal 1º Plato", f"{0.48*mult:.2f} €", "Escandallo óptimo")
    h2.metric("Coste Ideal 2º Plato", f"{0.76*mult:.2f} €", "Proteína + guarnición")
    h3.metric("Coste Ideal Postre/Pan", f"{0.22*mult:.2f} €", "Fruta / Lácteo + Pan")
    h4.metric("Coste Ideal Menú Diario", f"{1.46*mult:.2f} €", f"{tip} · {lin}")

    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
    df_plan_base = pd.DataFrame([
        {"Linea": lin, "Tipologia": tip, "Semana": sem, "Dia": d, "Primer_Plato": platos_list[(i*2)%len(platos_list)], "Segundo_Plato": platos_list[(i*2+1)%len(platos_list)]}
        for i, d in enumerate(dias)
    ])
    df_plan_all = leer_hoja_nube("Planificacion_Mensual", df_plan_base)
    filtro = (df_plan_all["Linea"] == lin) & (df_plan_all["Tipologia"] == tip) & (df_plan_all["Semana"] == sem)
    df_actual = df_plan_all[filtro].copy() if filtro.any() else df_plan_base.copy()

    st.markdown("<br>", unsafe_allow_html=True)
    cols = st.columns(5)
    for i, r in df_actual.reset_index(drop=True).iterrows():
        with cols[i % 5]:
            p1, p2 = str(r["Primer_Plato"]), str(r["Segundo_Plato"])
            st.markdown(f'<div class="menu-day-card"><strong>{r["Dia"]} ({sem})</strong><hr style="margin:6px 0; border-color:#E2E8F0;"><div style="font-size:0.78rem; min-height:54px;"><strong>1º:</strong> {p1[:42]}{"..." if len(p1)>42 else ""}<br><span style="color:#16A34A; font-weight:600;">{0.48*mult:.2f} €</span></div><div style="font-size:0.78rem; min-height:54px; margin-top:6px;"><strong>2º:</strong> {p2[:42]}{"..." if len(p2)>42 else ""}<br><span style="color:#16A34A; font-weight:600;">{0.76*mult:.2f} €</span></div><hr style="margin:6px 0; border-color:#E2E8F0;"><div style="font-weight:700; font-size:0.85rem; color:#0F172A;">Total Menú: {1.46*mult:.2f} €</div></div>', unsafe_allow_html=True)

    with st.expander("✏️ Editar y Guardar Menús de esta Semana en Google Sheets"):
        df_plan_edit = st.data_editor(
            df_actual[["Dia", "Primer_Plato", "Segundo_Plato"]],
            column_config={
                "Dia": st.column_config.TextColumn("Día", disabled=True),
                "Primer_Plato": st.column_config.SelectboxColumn("1º Plato", options=platos_list, width="large"),
                "Segundo_Plato": st.column_config.SelectboxColumn("2º Plato", options=platos_list, width="large"),
            },
            use_container_width=True, hide_index=True
        )
        if st.button("💾 Guardar Planificación Semanal en Google Sheets", type="primary"):
            df_plan_edit["Linea"], df_plan_edit["Tipologia"], df_plan_edit["Semana"] = lin, tip, sem
            df_resto = df_plan_all[~filtro] if not df_plan_all.empty else pd.DataFrame()
            df_final = pd.concat([df_resto, df_plan_edit], ignore_index=True)
            if guardar_hoja_nube("Planificacion_Mensual", df_final):
                st.success("✅ Menús guardados en Google Sheets.")

def render_dietas_especificas(df_c, platos_list):
    st.markdown("### Gestión de Dietas Específicas (Producción Diaria y Asignación Fija)")
    if "dietas_maestro" not in st.session_state:
        df_d_base = df_c[["Centros", "Poblacion", "tipo de linea"]].copy()
        df_d_base.columns = ["Centro", "Comarca", "Linea"]
        df_d_base["Tipo_Dieta"] = ["Triturado" if i % 3 == 0 else ("Sin Gluten" if i % 3 == 1 else "Sin Lactosa") for i in range(len(df_d_base))]
        df_d_base["Plato_Asignado"] = [platos_list[i % len(platos_list)] for i in range(len(df_d_base))]
        df_d_base["Raciones_Fijas"] = [4 if i % 2 == 0 else 0 for i in range(len(df_d_base))]
        st.session_state.dietas_maestro = leer_hoja_nube("Dietas", df_d_base)

    t1, t2 = st.tabs(["📋 Producción Diaria Activa (Raciones > 0)", "⚙️ Configuración Fija Predeterminada por Centro"])
    with t1:
        df_act = st.session_state.dietas_maestro[st.session_state.dietas_maestro["Raciones_Fijas"] > 0]
        k1, k2 = st.columns(2)
        k1.metric("Centros con Dietas Activas", len(df_act))
        k2.metric("Total Menús Especiales / Día", int(df_act["Raciones_Fijas"].sum()))
        st.dataframe(df_act, use_container_width=True, hide_index=True)
    with t2:
        st.info("💡 Modifica las raciones fijas o el plato asignado y pulsa el botón para guardar en Google Sheets.")
        st.session_state.dietas_maestro = st.data_editor(st.session_state.dietas_maestro, column_config={"Plato_Asignado": st.column_config.SelectboxColumn("Plato Asignado", options=platos_list, width="large"), "Raciones_Fijas": st.column_config.NumberColumn("Raciones Fijas", min_value=0, max_value=100, step=1)}, use_container_width=True, hide_index=True)
        if st.button("💾 Guardar Dietas en Google Sheets", type="primary"):
            if guardar_hoja_nube("Dietas", st.session_state.dietas_maestro):
                st.success("✅ Dietas guardadas correctamente en Google Sheets.")

def render_recetas_y_ranking(df_p):
    t1, t2 = st.tabs(["📖 Consultar Ficha Técnica", "✏️ Editar / Añadir Recetas en Google Sheets"])
    with t1:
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
            st.write(f"**Código Ficha:** `{pi['ee_codplato']}`  |  **Gramaje Ración:** `{pi['ee_peso']} g`")
            alerg = str(pi.get("ee_alergias", "")).strip()
            if alerg and alerg.lower() not in ["nan", "none", "ninguno", ""]:
                tags = "".join([f'<span class="tag-alerg">⚠️ {a.strip()}</span>' for a in alerg.split(",") if a.strip()])
                st.markdown(f"**Alérgenos declarados:**<br>{tags}", unsafe_allow_html=True)
            else:
                st.markdown('<span style="background:#DCFCE7; color:#166534; padding:3px 10px; border-radius:4px; font-size:0.75rem; font-weight:600;">✅ Sin alérgenos obligatorios declarados</span>', unsafe_allow_html=True)
            st.markdown("---")
            st.markdown("**Composición y Porcentajes de Fórmula:**")
            for ing in str(pi["ee_ingredientes"]).split("--"):
                if ing.strip(): st.write("• " + ing.strip())

    with t2:
        st.info("💡 Añade nuevas filas al final o edita gramajes, alérgenos e ingredientes y guarda directamente en Google Sheets.")
        df_p_edit = st.data_editor(df_p, use_container_width=True, hide_index=True, num_rows="dynamic")
        if st.button("💾 Guardar Recetas en Google Sheets", type="primary"):
            if guardar_hoja_nube("Recetas", df_p_edit):
                st.success("✅ Recetas guardadas y sincronizadas en Google Sheets.")

def render_etiquetas_in_situ(df_res, fechas_sel):
    st.markdown("### Estación de Termosellado (100x120 mm) · Ajuste Dinámico de Capacidad por Plato")
    c1, c2 = st.columns(2)
    lin_f = c1.radio("Filtrar Línea de Impresión:", ["Línea Fría", "Línea Caliente"], horizontal=True)
    cod_lin = "FRÍA" if "Fría" in lin_f else "CALIENTE"
    df_et = df_res[df_res["Linea"].str.replace("Í", "I") == cod_lin.replace("Í", "I")].copy()
    f_elab = min(fechas_sel) if fechas_sel else datetime.now().date()
    f_cad = f_elab + timedelta(days=7) if "Fría" in lin_f else f_elab
    c2.info(f"📅 **Elaboración:** {f_elab.strftime('%d/%m/%Y')} · **Caducidad:** {f_cad.strftime('%d/%m/%Y')} ({'+7 días (Abatimiento < 3°C)' if 'Fría' in lin_f else 'Consumo en el día (> 65°C)'})")

    if df_et.empty:
        st.warning("No hay producción asignada para esta línea en los filtros actuales.")
        return

    df_agrup = df_et.groupby(["Plato", "Cod_Plato", "Lote"], as_index=False).agg({"Comensales": "sum", "Total_Kg": "sum"})
    df_agrup["Capacidad_Barqueta_Kg"] = [1.8 if any(x in p.lower() for x in ["sopa", "crema", "caldo"]) else (2.4 if "pollo" in p.lower() else 3.2) for p in df_agrup["Plato"]]
    df_aj = st.data_editor(df_agrup, column_config={"Capacidad_Barqueta_Kg": st.column_config.NumberColumn("Kg por Barqueta (Editable)", min_value=0.2, max_value=10.0, step=0.2), "Total_Kg": st.column_config.NumberColumn("Total Kg", disabled=True), "Comensales": st.column_config.NumberColumn("Raciones", disabled=True)}, use_container_width=True, hide_index=True)
    df_aj["Etiquetas_A_Imprimir"] = [max(1, math.ceil(r["Total_Kg"] / r["Capacidad_Barqueta_Kg"])) for _, r in df_aj.iterrows()]
    st.metric("Total Etiquetas Calculadas tras Ajuste", int(df_aj["Etiquetas_A_Imprimir"].sum()))
        if st.button("🖨️ Generar PDF Oficial (100x120 mm)", type="primary"):
        pdf = EtiquetaCocinaGava()
        for _, r in df_aj.iterrows():
            tot_b = int(r["Etiquetas_A_Imprimir"])
            peso_b = round(r["Total_Kg"] / tot_b, 2)
            for b in range(1, tot_b + 1):
                pdf.dibujar({
                    "centro": "VARIOS / RUTA",
                    "poblacion": "GAVÀ",
                    "plato": r["Plato"],
                    "ingredientes": "Ver ficha técnica oficial",
                    "peso_bandeja": f"{peso_b:.2f}",
                    "fecha_cad": f_cad.strftime("%d-%m-%Y"),
                    "lote": r["Lote"],
                    "num_actual": b,
                    "num_total": tot_b
                }, "Fría" in lin_f)
        st.download_button(
            "⬇️ Descargar Rollo Etiquetas PDF",
            data=bytes(pdf.output()),
            file_name=f"Etiquetas_Gava_{cod_lin}_{f_elab.strftime('%Y%m%d')}.pdf",
            mime="application/pdf"
        )


