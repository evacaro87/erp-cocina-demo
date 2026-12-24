import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from utilidades import exportar_excel_bytes
from datos import catalogo_proveedores_df, inventario_5_secciones_df, calcular_escandallo_plato, generar_necesidades_compra_df
from nube import leer_hoja_nube, guardar_hoja_nube

def render_pedidos(df_res: pd.DataFrame = None, df_p: pd.DataFrame = None, fecha_str: str = ""):
    st.markdown("### Gestion de Pedidos Diarios (Sincronizado ERP y Excel)")
    st.info("Calcula las necesidades segun la produccion del dia, ajusta cantidades en pantalla o sube un Excel modificado para fusionarlo y guardarlo en Google Sheets.")

    df_guardado = leer_hoja_nube("Pedidos_Diarios", pd.DataFrame())
    df_calc = pd.DataFrame()
    if df_res is not None and df_p is not None:
        df_calc = generar_necesidades_compra_df(df_res, df_p).copy()
        if not df_calc.empty:
            df_calc.insert(0, "Fecha_Pedido", fecha_str)
            df_calc["Estado"] = "Pendiente"

    t1, t2 = st.tabs(["Pedido Activo del Dia (Editable)", "Importar / Sincronizar desde Excel"])

    with t1:
        origen = st.radio(
            "Base de datos a cargar:",
            ["Calcular automaticamente segun produccion seleccionada", "Cargar ultimo pedido guardado en Google Sheets"],
            horizontal=True
        )
        df_base = df_calc if ("Calcular" in origen and not df_calc.empty) else df_guardado

        if df_base is not None and not df_base.empty:
            c1, c2, c3 = st.columns(3)
            c1.metric("Lineas de Pedido", len(df_base))
            col_kg = "Kg_A_Comprar_Con_Merma" if "Kg_A_Comprar_Con_Merma" in df_base.columns else df_base.columns[0]
            col_eur = "Coste_Estimado_EUR" if "Coste_Estimado_EUR" in df_base.columns else df_base.columns[0]
            if "Kg_A_Comprar_Con_Merma" in df_base.columns:
                c2.metric("Total Kilos Pedidos", f"{pd.to_numeric(df_base['Kg_A_Comprar_Con_Merma'], errors='coerce').sum():,.1f} kg")
            if "Coste_Estimado_EUR" in df_base.columns:
                c3.metric("Importe Total Pedido", f"{pd.to_numeric(df_base['Coste_Estimado_EUR'], errors='coerce').sum():,.2f} EUR")

            df_ped_edit = st.data_editor(df_base, use_container_width=True, hide_index=True, num_rows="dynamic")

            b1, b2 = st.columns(2)
            with b1:
                if st.button("Guardar y Sincronizar Pedido en Google Sheets", type="primary"):
                    if guardar_hoja_nube("Pedidos_Diarios", df_ped_edit):
                        st.success("Pedido guardado en la nube. Ya puedes cotejarlo en Albaranes o descargarlo en Excel.")
            with b2:
                hojas_exp = {"Pedido_Completo": df_ped_edit}
                if "Proveedor" in df_ped_edit.columns:
                    for prov, grp in df_ped_edit.groupby("Proveedor"):
                        hojas_exp[str(prov)[:30]] = grp
                st.download_button(
                    "Descargar Pedido en Excel (.xlsx)",
                    data=exportar_excel_bytes(hojas_exp),
                    file_name=f"Pedido_GavaChef_{fecha_str.replace('/', '-')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
        else:
            st.warning("No hay datos de pedido todavia. Selecciona dias en el calendario superior.")

    with t2:
        st.markdown("#### Actualizar Pedido desde archivo Excel externo")
        st.write("Sube tu archivo Excel modificado (.xlsx). El sistema actualizara los kilos/precios de los productos existentes, anadira las filas nuevas y lo guardara en Google Sheets.")
        archivo_xlsx = st.file_uploader("Seleccionar archivo Excel (.xlsx):", type=["xlsx"])
        if archivo_xlsx is not None:
            try:
                df_excel = pd.read_excel(archivo_xlsx)
                st.write("Vista previa del Excel subido:")
                st.dataframe(df_excel, use_container_width=True, hide_index=True)

                modo_sync = st.radio(
                    "Como quieres guardar este Excel en el ERP?",
                    ["Fusionar con el pedido actual (actualiza cantidades y anade nuevos)", "Reemplazar todo el pedido actual por este Excel"]
                )
                if st.button("Aplicar Cambios del Excel y Guardar en Nube", type="primary"):
                    if "Reemplazar" in modo_sync or df_guardado.empty:
                        df_final = df_excel
                    else:
                        clave = "Ingrediente" if ("Ingrediente" in df_excel.columns and "Ingrediente" in df_guardado.columns) else df_excel.columns[0]
                        df_combinado = pd.concat([df_guardado, df_excel], ignore_index=True)
                        df_final = df_combinado.drop_duplicates(subset=[clave], keep="last").reset_index(drop=True)

                    if guardar_hoja_nube("Pedidos_Diarios", df_final):
                        st.success("Excel sincronizado y guardado correctamente en Google Sheets y en el ERP.")
            except Exception as e:
                st.error(f"Error al leer el archivo Excel: {e}")

def render_compras(df_res: pd.DataFrame = None, df_p: pd.DataFrame = None):
    st.markdown("### Gestion de Compras, Necesidades de Produccion y Tarifas")
    df_cat = leer_hoja_nube("Tarifas_Proveedores", catalogo_proveedores_df(df_p).copy()).copy()
    df_cat["Mejor_Precio"] = df_cat["Precio_Kg_EUR"] == df_cat.groupby("Producto")["Precio_Kg_EUR"].transform("min")

    t1, t2, t3 = st.tabs(["Lista de Compra (Segun Produccion)", "Comparativa Multi-Proveedor", "Tarifas Reales (Editable en Nube)"])
    with t1:
        if df_res is not None and df_p is not None:
            df_nec = generar_necesidades_compra_df(df_res, df_p)
            if not df_nec.empty:
                c1, c2, c3 = st.columns(3)
                c1.metric("Ingredientes Necesarios", len(df_nec))
                c2.metric("Total Materia Prima (Kg)", f"{df_nec['Kg_A_Comprar_Con_Merma'].sum():,.1f} kg")
                c3.metric("Presupuesto Compra Estimado", f"{df_nec['Coste_Estimado_EUR'].sum():,.2f} EUR")
                prov_f = st.selectbox("Filtrar pedido por Proveedor:", ["Todos"] + sorted(df_nec["Proveedor"].unique().tolist()))
                st.dataframe(df_nec if prov_f == "Todos" else df_nec[df_nec["Proveedor"] == prov_f], use_container_width=True, hide_index=True)
                hojas = {"Resumen_Total": df_nec, **{p: g for p, g in df_nec.groupby("Proveedor")}}
                st.download_button("Descargar Pedido de Compra en Excel", data=exportar_excel_bytes(hojas), file_name="Pedido_Compras_GavaChef.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
        else:
            st.info("Selecciona dias en el calendario para calcular las necesidades de compra.")

    with t2:
        prod_sel = st.selectbox("Escribe las primeras letras del producto:", sorted(df_cat["Producto"].unique().tolist()))
        df_pf = df_cat[df_cat["Producto"] == prod_sel].sort_values("Precio_Kg_EUR").copy()
        df_pf["Estado_Tarifa"] = df_pf["Mejor_Precio"].apply(lambda x: "MEJOR PRECIO" if x else "Tarifa Estandar")
        st.dataframe(df_pf[["Estado_Tarifa", "Proveedor", "Formato_Compra", "Precio_Kg_EUR", "Merma_%"]].style.apply(lambda r: ["background-color: #DCFCE7; font-weight: bold" if r["Estado_Tarifa"] == "MEJOR PRECIO" else "" for _ in r], axis=1), use_container_width=True, hide_index=True)

    with t3:
        st.info("Edita precios por kilo, proveedores o mermas directamente aqui y pulsa Guardar para sincronizar con Google Sheets.")
        cols = [c for c in ["Producto", "Proveedor", "Formato_Compra", "Precio_Kg_EUR", "Merma_%"] if c in df_cat.columns]
        df_t_edit = st.data_editor(df_cat[cols].copy(), use_container_width=True, hide_index=True, num_rows="dynamic")
        b1, b2 = st.columns(2)
        with b1:
            if st.button("Guardar Tarifas en Google Sheets", type="primary"):
                if guardar_hoja_nube("Tarifas_Proveedores", df_t_edit):
                    st.success("Tarifas guardadas correctamente en Google Sheets.")
        with b2:
            st.download_button("Descargar tarifas_proveedores.xlsx", data=exportar_excel_bytes({"Tarifas": df_t_edit}), file_name="tarifas_proveedores.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

def render_inventario():
    st.markdown("### Inventario Valorado por Zonas de Almacenamiento")
    df_inv = leer_hoja_nube("Inventario", inventario_5_secciones_df().copy()).copy()
    df_inv["Valor_Stock_EUR"] = (df_inv["Stock_Actual"] * df_inv["Coste_Unit_EUR"]).round(2)
    sec_sel = st.selectbox("Filtrar por Zona / Camara:", ["Todas las secciones", "Almacen seco", "Consumibles", "Productos de limpieza", "Nevera carnes, lacteos y embutidos", "Nevera fruta y verdura"])
    df_show = df_inv if sec_sel == "Todas las secciones" else df_inv[df_inv["Seccion"] == sec_sel]
    c1, c2 = st.columns(2)
    c1.metric("Referencias en Zona", len(df_show))
    c2.metric("Valoracion Stock Actual", f"{df_show['Valor_Stock_EUR'].sum():,.2f} EUR")
    df_edit = st.data_editor(df_show, column_config={"Valor_Stock_EUR": st.column_config.NumberColumn("Valor Stock (EUR)", disabled=True)}, use_container_width=True, hide_index=True, num_rows="dynamic" if sec_sel == "Todas las secciones" else "fixed")
    if st.button("Guardar Inventario en Google Sheets", type="primary"):
        df_g = df_edit.copy() if sec_sel == "Todas las secciones" else pd.concat([df_inv[df_inv["Seccion"] != sec_sel], df_edit], ignore_index=True)
        df_g["Valor_Stock_EUR"] = (df_g["Stock_Actual"] * df_g["Coste_Unit_EUR"]).round(2)
        if guardar_hoja_nube("Inventario", df_g):
            st.success("Inventario guardado correctamente en Google Sheets.")

def render_escandallos(df_p):
