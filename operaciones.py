import streamlit as st
import pandas as pd
import math
from datetime import datetime, timedelta
from etiquetas import EtiquetaCocinaGava
from estilos import dibujar_barqueta_visual
from utilidades import exportar_excel_bytes
from nube import leer_hoja_nube, guardar_hoja_nube

def render_produccion_completa(df_res: pd.DataFrame, fechas_sel: list, df_p: pd.DataFrame = None):
    st.markdown("### Planificacion Integral de Produccion y Flujo Logistico")
    
    df_cal = df_res[df_res["Linea"] == "CALIENTE"].copy()
    df_fria = df_res[df_res["Linea"] == "FRIA"].copy()

    com_cal = int(df_cal["Comensales"].sum())
    com_fria = int(df_fria["Comensales"].sum())
    total_menus = com_cal + com_fria
    kg_cal = df_cal["Total_Kg"].sum()
    kg_fria = df_fria["Total_Kg"].sum()
    total_kg = kg_cal + kg_fria

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Comensales Linea Caliente", f"{com_cal:,}".replace(",", "."), f"{kg_cal:,.1f} kg | {df_cal['Centro'].nunique()} centros")
    k2.metric("Comensales Linea Fria", f"{com_fria:,}".replace(",", "."), f"{kg_fria:,.1f} kg | {df_fria['Centro'].nunique()} centros")
    k3.metric("Total Menus Cocinados", f"{total_menus:,}".replace(",", "."), "Caliente + Fria")
    k4.metric("Produccion Total Planta", f"{total_kg:,.1f} kg", f"{len(fechas_sel)} dia(s) seleccionados")

    c_lin1, c_lin2 = st.columns(2)
    with c_lin1:
        st.markdown(
            f'<div style="background:#FEF2F2; border-left:6px solid #DC2626; padding:16px; border-radius:8px; margin-bottom:12px;">'
            f'<h4 style="color:#991B1B; margin:0 0 6px 0;">LINEA CALIENTE (Cook & Serve)</h4>'
            f'<div style="font-size:1.4rem; font-weight:800; color:#7F1D1D;">{com_cal:,} comensales | {kg_cal:,.1f} kg</div>'
            f'<div style="font-size:0.85rem; color:#7F1D1B; margin-top:8px;">'
            f'<b>Pedido genero:</b> 2 dias antes (&lt;12:00h) &rarr; <b>Recepcion:</b> Dia previo<br>'
            f'<b>Cocinado y Envasado:</b> Madrugada del dia de consumo &rarr; <b>Reparto y Consumo:</b> Mismo dia'
            f'</div></div>'.replace(",", "."),
            unsafe_allow_html=True
        )
    with c_lin2:
        st.markdown(
            f'<div style="background:#EFF6FF; border-left:6px solid #2563EB; padding:16px; border-radius:8px; margin-bottom:12px;">'
            f'<h4 style="color:#1E40AF; margin:0 0 6px 0;">LINEA FRIA (Cook & Chill)</h4>'
            f'<div style="font-size:1.4rem; font-weight:800; color:#1E3A8A;">{com_fria:,} comensales | {kg_fria:,.1f} kg</div>'
            f'<div style="font-size:0.85rem; color:#1E3A8A; margin-top:8px;">'
            f'<b>Pedido genero:</b> 4 dias antes (&lt;12:00h) &rarr; <b>Recepcion:</b> 3 dias antes<br>'
            f'<b>Cocinado y Envasado:</b> 2 dias antes (Abatimiento) &rarr; <b>Reparto:</b> Dia previo &rarr; <b>Consumo:</b> Dia X'
            f'</div></div>'.replace(",", "."),
            unsafe_allow_html=True
        )
    hojas_excel = {
        "Resumen_Completo": df_res,
        "Linea_Caliente": df_cal,
        "Linea_Fria": df_fria,
        **{str(r)[:30]: g.sort_values(["Linea", "Centro"]) for r, g in df_res.groupby("Ruta")}
    }
    st.download_button(
        "Descargar Plan de Produccion, Fechas y Hojas de Ruta (.xlsx)",
        data=exportar_excel_bytes(hojas_excel),
        file_name=f"Produccion_GavaChef_{fechas_sel[0].strftime('%Y%m%d')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary"
    )

    t1, t2, t3 = st.tabs([
        "1. Linea Caliente (Detalle y Fechas)",
        "2. Linea Fria (Detalle y Fechas)",
        "3. Orden de Cocina Agrupada por Plato (Para Cocineros)"
    ])

    cols_vista = [
        "Fecha_Consumo", "Dia_Consumo", "Limite_Pedido_12h", "Recepcion_Genero",
        "Cocinado_Envasado", "Fecha_Reparto", "Centro", "Ruta", "Plato", "Comensales", "Total_Kg", "Lote"
    ]

    with t1:
        st.markdown("**Detalle Operativo Linea Caliente** (Cocinado madrugada del dia de consumo, envasado inmediato y reparto en la misma manana):")
        if not df_cal.empty:
            st.dataframe(df_cal[cols_vista], use_container_width=True, hide_index=True)
        else:
            st.info("No hay centros asignados a Linea Caliente en esta seleccion.")

    with t2:
        st.markdown("**Detalle Operativo Linea Fria** (Cocinado y envasado 48h antes del consumo, abatimiento y reparto previo segun ruta):")
        if not df_fria.empty:
            st.dataframe(df_fria[cols_vista], use_container_width=True, hide_index=True)
        else:
            st.info("No hay centros asignados a Linea Fria en esta seleccion.")

    with t3:
        st.markdown("**Hoja de Trabajo para Jefes de Partida (Agrupado por Fecha de Cocinado, Linea y Plato):**")
        df_cocina = df_res.groupby(
            ["Cocinado_Envasado", "Linea", "Fecha_Consumo", "Cod_Plato", "Plato", "Lote"],
            as_index=False
        )[["Comensales", "Total_Kg"]].sum().sort_values(["Cocinado_Envasado", "Linea", "Plato"])
        st.dataframe(df_cocina, use_container_width=True, hide_index=True)

def render_planificacion_mensual(platos_list):
    st.markdown("### Planificacion Mensual de Menus y Coste Ideal")
    c1, c2, c3 = st.columns(3)
    lin = c1.selectbox("Linea de Produccion:", ["Linea Fria", "Linea Caliente"])
    tip = c2.selectbox("Tipologia Cliente:", ["Colegio", "Residencia", "Empresas"])
    sem = c3.selectbox("Semana del Mes:", ["Semana 1", "Semana 2", "Semana 3", "Semana 4"])
    mult = 1.0 if tip == "Colegio" else (1.15 if tip == "Residencia" else 1.35)
    
    h1, h2, h3, h4 = st.columns(4)
    h1.metric("Coste Ideal 1 Plato", f"{0.48*mult:.2f} EUR", "Escandallo optimo")
    h2.metric("Coste Ideal 2 Plato", f"{0.76*mult:.2f} EUR", "Proteina + guarnicion")
    h3.metric("Coste Ideal Postre/Pan", f"{0.22*mult:.2f} EUR", "Fruta / Lacteo + Pan")
    h4.metric("Coste Ideal Menu Diario", f"{1.46*mult:.2f} EUR", f"{tip} - {lin}")

    dias = ["Lunes", "Martes", "Miercoles", "Jueves", "Viernes"]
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
            st.markdown(f'<div class="menu-day-card"><strong>{r["Dia"]} ({sem})</strong><hr style="margin:6px 0; border-color:#E2E8F0;"><div style="font-size:0.78rem; min-height:54px;"><strong>1:</strong> {p1[:42]}{"..." if len(p1)>42 else ""}<br><span style="color:#16A34A; font-weight:600;">{0.48*mult:.2f} EUR</span></div><div style="font-size:0.78rem; min-height:54px; margin-top:6px;"><strong>2:</strong> {p2[:42]}{"..." if len(p2)>42 else ""}<br><span style="color:#16A34A; font-weight:600;">{0.76*mult:.2f} EUR</span></div><hr style="margin:6px 0; border-color:#E2E8F0;"><div style="font-weight:700; font-size:0.85rem; color:#0F172A;">Total Menu: {1.46*mult:.2f} EUR</div></div>', unsafe_allow_html=True)

    with st.expander("Editar y Guardar Menus de esta Semana en Google Sheets"):
        df_plan_edit = st.data_editor(
            df_actual[["Dia", "Primer_Plato", "Segundo_Plato"]],
            column_config={
                "Dia": st.column_config.TextColumn("Dia", disabled=True),
                "Primer_Plato": st.column_config.SelectboxColumn("1 Plato", options=platos_list, width="large"),
                "Segundo_Plato": st.column_config.SelectboxColumn("2 Plato", options=platos_list, width="large"),
            },
            use_container_width=True, hide_index=True
        )
        if st.button("Guardar Planificacion Semanal en Google Sheets", type="primary"):
            df_plan_edit["Linea"], df_plan_edit["Tipologia"], df_plan_edit["Semana"] = lin, tip, sem
            df_resto = df_plan_all[~filtro] if not df_plan_all.empty else pd.DataFrame()
            df_final = pd.concat([df_resto, df_plan_edit], ignore_index=True)
            if guardar_hoja_nube("Planificacion_Mensual", df_final):
                st.success("Menus guardados en Google Sheets.")

def render_dietas_especificas(df_c, platos_list):
    st.markdown("### Gestion de Dietas Especificas (Produccion Diaria y Asignacion Fija)")
    if "dietas_maestro" not in st.session_state:
        df_d_base = df_c[["Centros", "Poblacion", "tipo de linea"]].copy()
        df_d_base.columns = ["Centro", "Comarca", "Linea"]
        df_d_base["Tipo_Dieta"] = ["Triturado" if i % 3 == 0 else ("Sin Gluten" if i % 3 == 1 else "Sin Lactosa") for i in range(len(df_d_base))]
        df_d_base["Plato_Asignado"] = [platos_list[i % len(platos_list)] for i in range(len(df_d_base))]
        df_d_base["Raciones_Fijas"] = [4 if i % 2 == 0 else 0 for i in range(len(df_d_base))]
        st.session_state.dietas_maestro = leer_hoja_nube("Dietas", df_d_base)

    t1, t2 = st.tabs(["Produccion Diaria Activa (Raciones > 0)", "Configuracion Fija Predeterminada por Centro"])
    with t1:
        df_act = st.session_state.dietas_maestro[st.session_state.dietas_maestro["Raciones_Fijas"] > 0]
        k1, k2 = st.columns(2)
        k1.metric("Centros con Dietas Activas", len(df_act))
        k2.metric("Total Menus Especiales / Dia", int(df_act["Raciones_Fijas"].sum()))
        st.dataframe(df_act, use_container_width=True, hide_index=True)
    with t2:
        st.info("Modifica las raciones fijas o el plato asignado y pulsa el boton para guardar en Google Sheets.")
        st.session_state.dietas_maestro = st.data_editor(st.session_state.dietas_maestro, column_config={"Plato_Asignado": st.column_config.SelectboxColumn("Plato Asignado", options=platos_list, width="large"), "Raciones_Fijas": st.column_config.NumberColumn("Raciones Fijas", min_value=0, max_value=100, step=1)}, use_container_width=True, hide_index=True)
        if st.button("Guardar Dietas en Google Sheets", type="primary"):
            if guardar_hoja_nube("Dietas", st.session_state.dietas_maestro):
                st.success("Dietas guardadas correctamente en Google Sheets.")

def render_recetas_y_ranking(df_p):
        if df_p is not None and st.button("Confirmar Produccion y Descontar Materia Prima del Inventario"):
        from datos import generar_necesidades_compra_df, actualizar_stock_inventario
        from nube import registrar_historico_appcc
        df_consumo = generar_necesidades_compra_df(df_res, df_p)
        n_rest = actualizar_stock_inventario(df_consumo, "Ingrediente", "Kg_Netos", operacion="restar")
        registrar_historico_appcc("Consumo Stock Produccion", df_consumo[["Ingrediente", "Kg_Netos"]] if not df_consumo.empty else pd.DataFrame())
        st.success(f"Produccion confirmada: se han descontado {n_rest} ingredientes del Inventario y sellado en el historico.")

    t1, t2 = st.tabs(["Consultar Ficha Tecnica", "Editar / Anadir Recetas en Google Sheets"])
    with t1:
        platos = df_p["ee_plato"].tolist()
        c_sel, c_top1, c_top2 = st.columns([2, 1, 1])
        with c_sel:
            plato_sel = st.selectbox(f"Selecciona o escribe las primeras letras ({len(platos)} recetas):", platos)
        with c_top1:
            st.markdown("**Top Mas Cocinados**")
            st.caption("1. Macarrones Bolonesa (1.850 rac/sem)\n2. Crema Calabacin (1.620 rac/sem)\n3. Pollo Asado Horno (1.490 rac/sem)")
        with c_top2:
            st.markdown("**Top Mas Rentables**")
            st.caption("1. Crema Calabacin (Margen 74%)\n2. Lentejas Estofadas (Margen 71%)\n3. Macarrones Verduras (Margen 68%)")

        pi = df_p[df_p["ee_plato"] == plato_sel].iloc[0]
        col_i, col_d = st.columns([1, 2])
        with col_i:
            st.markdown(dibujar_barqueta_visual(pi["ee_plato"], pi["ee_peso"]), unsafe_allow_html=True)
        with col_d:
            st.subheader(pi["ee_plato"])
            st.write(f"**Codigo Ficha:** `{pi['ee_codplato']}`  |  **Gramaje Racion:** `{pi['ee_peso']} g`")
            alerg = str(pi.get("ee_alergias", "")).strip()
            if alerg and alerg.lower() not in ["nan", "none", "ninguno", ""]:
                tags = "".join([f'<span class="tag-alerg">Alergeno: {a.strip()}</span>' for a in alerg.split(",") if a.strip()])
                st.markdown(f"**Alergenos declarados:**<br>{tags}", unsafe_allow_html=True)
            else:
                st.markdown('<span style="background:#DCFCE7; color:#166534; padding:3px 10px; border-radius:4px; font-size:0.75rem; font-weight:600;">Sin alergenos obligatorios declarados</span>', unsafe_allow_html=True)
            st.markdown("---")
            st.markdown("**Composicion y Porcentajes de Formula:**")
            for ing in str(pi["ee_ingredientes"]).split("--"):
                if ing.strip(): st.write("- " + ing.strip())

    with t2:
        st.info("Anade nuevas filas al final o edita gramajes, alergenos e ingredientes y guarda directamente en Google Sheets.")
        df_p_edit = st.data_editor(df_p, use_container_width=True, hide_index=True, num_rows="dynamic")
        if st.button("Guardar Recetas en Google Sheets", type="primary"):
            if guardar_hoja_nube("Recetas", df_p_edit):
                st.success("Recetas guardadas y sincronizadas en Google Sheets.")

def render_etiquetas_in_situ(df_res, fechas_sel):
    st.markdown("### Estacion de Termosellado (100x120 mm) - Ajuste Dinamico de Capacidad por Plato")
    c1, c2 = st.columns(2)
    lin_f = c1.radio("Filtrar Linea de Impresion:", ["Linea Fria", "Linea Caliente"], horizontal=True)
    cod_lin = "FRIA" if "Fria" in lin_f else "CALIENTE"
    df_et = df_res[df_res["Linea"] == cod_lin].copy()
    f_consumo = min(fechas_sel) if fechas_sel else datetime.now().date()
    f_elab = (f_consumo - timedelta(days=2)) if "Fria" in lin_f else f_consumo
    f_cad = (f_elab + timedelta(days=7)) if "Fria" in lin_f else f_elab
    c2.info(f"**Consumo Cliente:** {f_consumo.strftime('%d/%m/%Y')} | **Envasado:** {f_elab.strftime('%d/%m/%Y')} | **Caducidad:** {f_cad.strftime('%d/%m/%Y')}")

    if df_et.empty:
        st.warning("No hay produccion asignada para esta linea en los filtros actuales.")
        return

    df_agrup = df_et.groupby(["Plato", "Cod_Plato", "Lote"], as_index=False).agg({"Comensales": "sum", "Total_Kg": "sum"})
    df_agrup["Capacidad_Barqueta_Kg"] = [1.8 if any(x in p.lower() for x in ["sopa", "crema", "caldo"]) else (2.4 if "pollo" in p.lower() else 3.2) for p in df_agrup["Plato"]]
    df_aj = st.data_editor(df_agrup, column_config={"Capacidad_Barqueta_Kg": st.column_config.NumberColumn("Kg por Barqueta (Editable)", min_value=0.2, max_value=10.0, step=0.2), "Total_Kg": st.column_config.NumberColumn("Total Kg", disabled=True), "Comensales": st.column_config.NumberColumn("Raciones", disabled=True)}, use_container_width=True, hide_index=True)
    df_aj["Etiquetas_A_Imprimir"] = [max(1, math.ceil(r["Total_Kg"] / r["Capacidad_Barqueta_Kg"])) for _, r in df_aj.iterrows()]
    st.metric("Total Etiquetas Calculadas tras Ajuste", int(df_aj["Etiquetas_A_Imprimir"].sum()))
