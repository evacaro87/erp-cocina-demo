import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from utilidades import exportar_excel_bytes
from datos import (
    catalogo_proveedores_df,
    inventario_5_secciones_df,
    calcular_escandallo_plato,
    generar_necesidades_compra_df,
)
from nube import leer_hoja_nube, guardar_hoja_nube

def render_compras(df_res: pd.DataFrame = None, df_p: pd.DataFrame = None):
    st.markdown("### Gestión de Compras, Necesidades de Producción y Tarifas")
    df_cat_base = catalogo_proveedores_df(df_p).copy()
    df_cat = leer_hoja_nube("Tarifas_Proveedores", df_cat_base).copy()

    min_precios = df_cat.groupby("Producto")["Precio_Kg_EUR"].transform("min")
    df_cat["Mejor_Precio"] = df_cat["Precio_Kg_EUR"] == min_precios

    t1, t2, t3 = st.tabs([
        "🛒 Lista de Compra (Según Producción)",
        "🔍 Comparativa Multi-Proveedor",
        "📥 Tarifas Reales (Editable en la Nube)"
    ])

    with t1:
        if df_res is not None and df_p is not None:
            df_nec = generar_necesidades_compra_df(df_res, df_p)
            if not df_nec.empty:
                c1, c2, c3 = st.columns(3)
                c1.metric("Ingredientes Necesarios", len(df_nec))
                c2.metric("Total Materia Prima (Kg)", f"{df_nec['Kg_A_Comprar_Con_Merma'].sum():,.1f} kg")
                c3.metric("Presupuesto Compra Estimado", f"{df_nec['Coste_Estimado_EUR'].sum():,.2f} €")

                prov_filtro = st.selectbox("Filtrar pedido por Proveedor:", ["Todos"] + sorted(df_nec["Proveedor"].unique().tolist()))
                df_ver = df_nec if prov_filtro == "Todos" else df_nec[df_nec["Proveedor"] == prov_filtro]
                st.dataframe(df_ver, use_container_width=True, hide_index=True)

                hojas_pedido = {"Resumen_Total": df_nec}
                for prov, grupo in df_nec.groupby("Proveedor"):
                    hojas_pedido[prov] = grupo
                excel_pedido = exportar_excel_bytes(hojas_pedido)
                st.download_button(
                    "⬇️ Descargar Pedido de Compra en Excel (por Proveedor)",
                    data=excel_pedido,
                    file_name="Pedido_Compras_GavaChef.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary"
                )
        else:
            st.info("Selecciona días en el calendario para calcular las necesidades de compra.")

    with t2:
        prods = sorted(df_cat["Producto"].unique().tolist())
        prod_sel = st.selectbox("Escribe las primeras letras del producto:", prods)
        df_p_filt = df_cat[df_cat["Producto"] == prod_sel].sort_values("Precio_Kg_EUR").copy()
        df_p_filt["Estado_Tarifa"] = df_p_filt["Mejor_Precio"].apply(lambda x: "🟢 MEJOR PRECIO" if x else "Tarifa Estándar")
        st.dataframe(
            df_p_filt[["Estado_Tarifa", "Proveedor", "Formato_Compra", "Precio_Kg_EUR", "Merma_%"]].style.apply(
                lambda r: ["background-color: #DCFCE7; font-weight: bold" if r["Estado_Tarifa"] == "🟢 MEJOR PRECIO" else "" for _ in r], axis=1
            ),
            use_container_width=True, hide_index=True
        )

    with t3:
        st.info("💡 Edita precios por kilo, proveedores o mermas directamente aquí y pulsa Guardar para sincronizar con Google Sheets.")
        cols_tarifa = [c for c in ["Producto", "Proveedor", "Formato_Compra", "Precio_Kg_EUR", "Merma_%"] if c in df_cat.columns]
        df_plantilla = df_cat[cols_tarifa].copy()
        df_tarifas_edit = st.data_editor(df_plantilla, use_container_width=True, hide_index=True, num_rows="dynamic")

        c_b1, c_b2 = st.columns(2)
        with c_b1:
            if st.button("💾 Guardar Tarifas en Google Sheets", type="primary"):
                if guardar_hoja_nube("Tarifas_Proveedores", df_tarifas_edit):
                    st.success("✅ Tarifas guardadas correctamente en Google Sheets.")
        with c_b2:
            excel_tarifas = exportar_excel_bytes({"Tarifas": df_tarifas_edit})
            st.download_button(
                "⬇️ Descargar Plantilla tarifas_proveedores.xlsx",
                data=excel_tarifas,
                file_name="tarifas_proveedores.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

def render_inventario():
    st.markdown("### Inventario Valorado por Zonas de Almacenamiento")
    df_inv_base = inventario_5_secciones_df().copy()
    df_inv = leer_hoja_nube("Inventario", df_inv_base).copy()
    df_inv["Valor_Stock_EUR"] = (df_inv["Stock_Actual"] * df_inv["Coste_Unit_EUR"]).round(2)

    secciones = [
        "Todas las secciones",
        "Almacén seco",
        "Consumibles",
        "Productos de limpieza",
        "Nevera carnes, lacteos y embutidos",
        "Nevera fruta y verdura"
    ]
    sec_sel = st.selectbox("Filtrar por Zona / Cámara:", secciones)
    df_show = df_inv if sec_sel == "Todas las secciones" else df_inv[df_inv["Seccion"] == sec_sel]
    
    c1, c2 = st.columns(2)
    c1.metric("Referencias en Zona", len(df_show))
    c2.metric("Valoración Stock Actual", f"{df_show['Valor_Stock_EUR'].sum():,.2f} €")

    df_inv_edit = st.data_editor(
        df_show,
        column_config={"Valor_Stock_EUR": st.column_config.NumberColumn("Valor Stock (€)", disabled=True)},
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic" if sec_sel == "Todas las secciones" else "fixed"
    )

    if st.button("💾 Guardar Inventario en Google Sheets", type="primary"):
        if sec_sel == "Todas las secciones":
            df_a_guardar = df_inv_edit.copy()
        else:
            df_resto = df_inv[df_inv["Seccion"] != sec_sel]
            df_a_guardar = pd.concat([df_resto, df_inv_edit], ignore_index=True)
        df_a_guardar["Valor_Stock_EUR"] = (df_a_guardar["Stock_Actual"] * df_a_guardar["Coste_Unit_EUR"]).round(2)
        if guardar_hoja_nube("Inventario", df_a_guardar):
            st.success("✅ Inventario guardado correctamente en Google Sheets.")

def render_escandallos(df_p):
    st.markdown("### Escandallos Técnicos y Cálculo de Food Cost (con Merma)")
    platos = df_p["ee_plato"].tolist()
    c1, c2 = st.columns([3, 1])
    plato_sel = c1.selectbox("Busca receta (escribe primeras letras):", platos)
    pvp_sin_iva = c2.number_input("Precio Venta Menú/Plato sin IVA (€):", value=2.95, min_value=0.10, step=0.10)
    
    fila = df_p[df_p["ee_plato"] == plato_sel].iloc[0]
    df_desg, coste_rac, fc_pct, marg_eur, marg_pct = calcular_escandallo_plato(fila, pvp_sin_iva, df_p)
    
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Coste Total Escandallo / Ración", f"{coste_rac:.3f} €", f"Gramaje neto: {fila['ee_peso']} g")
    k2.metric("Precio Venta (sin IVA)", f"{pvp_sin_iva:.2f} €")
    
    delta_fc = "Dentro de objetivo (<32%)" if fc_pct <= 32.0 else "Por encima de objetivo (>32%)"
    color_fc = "normal" if fc_pct <= 32.0 else "inverse"
    k3.metric("Food Cost (%)", f"{fc_pct:.1f} %", delta_fc, delta_color=color_fc)
    k4.metric("Margen Bruto Unitario", f"{marg_eur:.3f} €", f"{marg_pct:.1f} % margen")
    
    st.markdown("**Desglose de Ingredientes (Cantidad Bruta incluye % Merma · Tarifa mejor proveedor)**")
    st.dataframe(df_desg, use_container_width=True, hide_index=True)

def render_costes():
    st.markdown("### Control Analítico de Costes: Objetivo Ideal vs Realidad")
    mes_sel = st.selectbox("Mes de análisis de costes:", ["Diciembre 2026", "Noviembre 2026", "Octubre 2026", "Septiembre 2026"])
    
    dias = [f"Día {i}" for i in range(1, 21)]
    coste_ideal = [1.32] * 20
    coste_real = [1.35, 1.38, 1.31, 1.42, 1.36, 1.34, 1.33, 1.45, 1.39, 1.35, 1.32, 1.31, 1.37, 1.40, 1.36, 1.33, 1.34, 1.38, 1.35, 1.33]
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=dias, y=coste_ideal, name="Coste Idóneo Objetivo (€/menú)", line=dict(color="#16A34A", width=3, dash="dash")))
    fig.add_trace(go.Scatter(x=dias, y=coste_real, name=f"Coste Real Ejecutado ({mes_sel})", line=dict(color="#2563EB", width=3)))
    fig.update_layout(title="Evolución Diaria Coste por Menú: Idóneo vs Real (€)", height=320, margin=dict(l=20, r=20, t=40, b=20))
    st.plotly_chart(fig, use_container_width=True)

    df_inv = leer_hoja_nube("Inventario", inventario_5_secciones_df()).copy()
    df_inv["Total_EUR"] = (df_inv["Stock_Actual"] * df_inv["Coste_Unit_EUR"]).round(2)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Coste por Sección de Inventario**")
        st.dataframe(df_inv.groupby("Seccion", as_index=False)["Total_EUR"].sum(), use_container_width=True, hide_index=True)
    with c2:
        st.markdown("**Gasto Acumulado por Proveedor (Mes en curso)**")
        df_gp = pd.DataFrame([
            {"Proveedor": "Cárnicas del Vallès", "Gasto_Mes_EUR": 14250.00},
            {"Proveedor": "Hortalizas Frescas Gavà", "Gasto_Mes_EUR": 8420.50},
            {"Proveedor": "Distribuciones Secos BCN", "Gasto_Mes_EUR": 7890.00},
            {"Proveedor": "Envases Industriales BCN", "Gasto_Mes_EUR": 5120.00},
            {"Proveedor": "Pescados Mercabarna", "Gasto_Mes_EUR": 6340.00},
        ])
        st.dataframe(df_gp, use_container_width=True, hide_index=True)

def render_cuenta_explotacion():
    st.markdown("### Cuenta de Explotación Mensual (P&L Cocina Central)")
    mes_pyl = st.selectbox("Seleccionar Mes y Año:", ["Diciembre 2026", "Noviembre 2026", "Octubre 2026"])
    factor = 1.0 if "Diciembre" in mes_pyl else (0.94 if "Noviembre" in mes_pyl else 1.03)
    
    ventas_sin_iva = round(142000.0 * factor, 2)
    ventas_con_iva = round(ventas_sin_iva * 1.10, 2)
    mat_prima_real = round(42800.0 * factor, 2)
    mat_prima_teorica = round(41180.0 * factor, 2)
    personal = round(46500.0 * factor, 2)
    gastos_gen = round(18400.0 * factor, 2)
    beneficio_neto = round(ventas_sin_iva - (mat_prima_real + personal + gastos_gen), 2)

    k1, k2, k3, k4, k5 = st.columns(5)
