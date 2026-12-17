import streamlit as st
import pandas as pd
from etiquetas import EtiquetaCocinaGava

def mostrar_modulo_extra(modulo, etiqs_list, compras_list, df_res, df_c):
    if modulo == "Etiquetas Termosellado":
        if st.button("Generar PDF Oficial (100x120 mm)", type="primary"):
            pdf = EtiquetaCocinaGava()
            for es_f, d in etiqs_list:
                pdf.dibujar(d, es_f)
            st.download_button("Descargar PDF", data=bytes(pdf.output()), file_name="Etiquetas_Gava.pdf", mime="application/pdf")

    elif modulo == "Compras e Inventario":
        dc = pd.DataFrame(compras_list).groupby(["Proveedor", "Producto"], as_index=False)["Kg"].sum()
        c1, c2 = st.columns(2)
        sp = c1.selectbox("Proveedor:", ["Todos"] + sorted(dc["Proveedor"].unique().tolist()))
        sr = c2.selectbox("Producto:", ["Todos"] + sorted(dc["Producto"].unique().tolist()))
        if sp != "Todos": dc = dc[dc["Proveedor"] == sp]
        if sr != "Todos": dc = dc[dc["Producto"] == sr]
        st.dataframe(dc, use_container_width=True, hide_index=True)

    elif modulo == "Costes y Escandallos":
        st.dataframe(df_res[["Centro", "Comarca", "Tipologia", "Linea", "Plato", "Comensales", "Dietas", "Total_Kg", "Coste_EUR"]], use_container_width=True, hide_index=True)

    elif modulo == "Calidad y APPCC":
        t1, t2, t3, t4 = st.tabs(["Trazabilidad", "Cámaras", "Aceites", "Limpieza Nave"])
        with t1:
            st.dataframe(df_res[["Lote", "Cod_Plato", "Plato", "Centro", "Ruta", "Linea", "Caducidad"]], use_container_width=True, hide_index=True)
            st.file_uploader("Adjuntar Certificado Lote:", type=["pdf", "jpg", "png"])
        with t2:
            st.data_editor(pd.DataFrame([{"Equipo": e, "Temp_C": 3.0, "OK": True} for e in ["01 Almacén Seco", "02 Cámara Frutas", "03 Cámara Carnes y Lácteos", "04 Congelador 1", "05 Congelador 2", "06 Cuarto Frío"]]), use_container_width=True, hide_index=True)
        with t3:
            st.data_editor(pd.DataFrame([{"Freidora": "01 Caliente", "TPM_%": 14.0}, {"Freidora": "02 Fría", "TPM_%": 22.0}]), use_container_width=True, hide_index=True)
        with t4:
            st.data_editor(pd.DataFrame([{"Partida": z, "Limpio_Desinfectado": True} for z in ["Almacén Seco", "Congeladores", "Cámara Frutas", "Cámara Carnes/Lácteos", "Cuarto Frío", "Cocina", "Emplatado", "Abatidor", "Envasado"]]), use_container_width=True, hide_index=True)

    elif modulo == "Expediciones y Albaranes":
        st.dataframe(df_res.groupby(["Ruta", "Centro", "Comarca", "Linea", "Envase"], as_index=False)[["Comensales", "Dietas", "Total_Kg", "Bandejas"]].sum(), use_container_width=True, hide_index=True)

    else:
        st.data_editor(df_c, use_container_width=True, hide_index=True)
