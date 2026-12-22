import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datos import catalogo_proveedores_df, inventario_5_secciones_df, calcular_escandallo_plato

def render_compras():
    st.markdown("### Gestión de Compras y Comparativa Multi-Proveedor")
    df_cat = catalogo_proveedores_df().copy()
    min_precios = df_cat.groupby("Producto")["Precio_Kg_EUR"].transform("min")
    df_cat["Mejor_Precio"] = df_cat["Precio_Kg_EUR"] == min_precios

    t1, t2 = st.tabs(["🔍 Buscador por Producto (Comparativa)", "🚚 Buscador por Proveedor"])
    with t1:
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
    with t2:
        provs = sorted(df_cat["Proveedor"].unique().tolist())
        prov_sel = st.selectbox("Selecciona un Proveedor:", provs)
        df_pr_filt = df_cat[df_cat["Proveedor"] == prov_sel][["Producto", "Formato_Compra", "Precio_Kg_EUR", "Merma_%"]]
        st.data_editor(df_pr_filt, use_container_width=True, hide_index=True)

def render_inventario():
    st.markdown("### Inventario Valorado por Zonas de Almacenamiento")
    df_inv = inventario_5_secciones_df().copy()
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
    st.data_editor(df_show, use_container_width=True, hide_index=True)

def render_escandallos(df_p):
    st.markdown("### Escandallos Técnicos y Cálculo de Food Cost (con Merma)")
    platos = df_p["ee_plato"].tolist()
    c1, c2 = st.columns([3, 1])
    plato_sel = c1.selectbox("Busca receta (escribe primeras letras):", platos)
    pvp_sin_iva = c2.number_input("Precio Venta Menú/Plato sin IVA (€):", value=2.95, min_value=0.10, step=0.10)
    
    fila = df_p[df_p["ee_plato"] == plato_sel].iloc[0]
    df_desg, coste_rac, fc_pct, marg_eur, marg_pct = calcular_escandallo_plato(fila, pvp_sin_iva)
    
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Coste Total Escandallo / Ración", f"{coste_rac:.3f} €", f"Gramaje neto: {fila['ee_peso']} g")
    k2.metric("Precio Venta (sin IVA)", f"{pvp_sin_iva:.2f} €")
    
    # Semáforo automático de Food Cost (<32% óptimo)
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

    df_inv = inventario_5_secciones_df().copy()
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
    k1.metric("Ventas Totales (sin IVA)", f"{ventas_sin_iva:,.0f} €", f"Con IVA (10%): {ventas_con_iva:,.0f} €")
    k2.metric("Materia Prima Real", f"{mat_prima_real:,.0f} €", f"{(mat_prima_real/ventas_sin_iva)*100:.1f}% s/ventas (Teórico: {mat_prima_teorica:,.0f}€)")
    k3.metric("Coste de Personal", f"{personal:,.0f} €", f"{(personal/ventas_sin_iva)*100:.1f}% sobre ventas")
    k4.metric("Gastos Generales", f"{gastos_gen:,.0f} €", f"{(gastos_gen/ventas_sin_iva)*100:.1f}% sobre ventas")
    k5.metric("Beneficio Neto Ejercicio", f"{beneficio_neto:,.0f} €", f"{(beneficio_neto/ventas_sin_iva)*100:.1f}% Margen Neto")

    fig_w = go.Figure(go.Waterfall(
        orientation="v",
        measure=["absolute", "relative", "relative", "relative", "total"],
        x=["Ventas (sin IVA)", "Materia Prima", "Personal", "Gastos Generales", "Beneficio Neto"],
        y=[ventas_sin_iva, -mat_prima_real, -personal, -gastos_gen, beneficio_neto],
        connector={"line": {"color": "#94A3B8"}},
        decreasing={"marker": {"color": "#EF4444"}},
        increasing={"marker": {"color": "#2563EB"}},
        totals={"marker": {"color": "#16A34A"}}
    ))
    fig_w.update_layout(title=f"Cascada de Resultados ({mes_pyl})", height=360, margin=dict(l=20, r=20, t=40, b=20))
    st.plotly_chart(fig_w, use_container_width=True)

