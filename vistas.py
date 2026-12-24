import streamlit as st
import pandas as pd
from nube import leer_hoja_nube, guardar_hoja_nube

def render_calidad_appcc(df_res: pd.DataFrame):
    st.markdown("### Control Sanitario, Trazabilidad y Registros APPCC")
    t1, t2, t3, t4 = st.tabs([
        "🔍 Trazabilidad y Lotes",
        "❄️ Control de Cámaras",
        "🍟 Aceites Fritura (TPM)",
        "🧼 Limpieza y Desinfección"
    ])
    
    with t1:
        st.markdown("**Registro diario de lotes producidos y expedidos por ruta:**")
        st.dataframe(
            df_res[["Lote", "Cod_Plato", "Plato", "Centro", "Ruta", "Linea", "Total_Kg"]],
            use_container_width=True,
            hide_index=True
        )
        st.file_uploader("📎 Adjuntar Certificado Analítico o Albarán de Lote:", type=["pdf", "jpg", "png"])
        
    with t2:
        st.markdown("**Registro de temperaturas de cámaras frigoríficas (Límites: Refrigeración 0-4°C | Congelación <= -18°C):**")
        df_camaras_base = pd.DataFrame([
            {"Equipo": "01 Almacén Seco", "Temp_C": 18.5, "Limite_Max_C": 22.0, "Correcto": True},
            {"Equipo": "02 Cámara Frutas y Verduras", "Temp_C": 4.2, "Limite_Max_C": 6.0, "Correcto": True},
            {"Equipo": "03 Cámara Carnes y Lácteos", "Temp_C": 2.4, "Limite_Max_C": 4.0, "Correcto": True},
            {"Equipo": "04 Congelador 1", "Temp_C": -19.5, "Limite_Max_C": -18.0, "Correcto": True},
            {"Equipo": "05 Congelador 2", "Temp_C": -20.1, "Limite_Max_C": -18.0, "Correcto": True},
            {"Equipo": "06 Cuarto Frío / Emplatado", "Temp_C": 10.5, "Limite_Max_C": 12.0, "Correcto": True},
        ])
        df_camaras = leer_hoja_nube("APPCC_Camaras", df_camaras_base)
        df_camaras_edit = st.data_editor(df_camaras, use_container_width=True, hide_index=True)
        
        if st.button("💾 Guardar Temperaturas en Google Sheets", type="primary"):
            if guardar_hoja_nube("APPCC_Camaras", df_camaras_edit):
                st.success("✅ Temperaturas guardadas correctamente en Google Sheets.")
        
    with t3:
        st.markdown("**Control de compuestos polares en aceites de fritura (Límite legal máximo: 25% TPM):**")
        df_aceites_base = pd.DataFrame([
            {"Freidora": "01 Línea Caliente", "TPM_%": 14.0, "Accion_Requerida": "Apto para uso"},
            {"Freidora": "02 Línea Fría", "TPM_%": 22.0, "Accion_Requerida": "⚠️ Vigilar / Próximo cambio"},
        ])
        df_aceites = leer_hoja_nube("APPCC_Aceites", df_aceites_base)
        df_aceites_edit = st.data_editor(df_aceites, use_container_width=True, hide_index=True)

        if st.button("💾 Guardar Aceites en Google Sheets", type="primary"):
            if guardar_hoja_nube("APPCC_Aceites", df_aceites_edit):
                st.success("✅ Control de aceites guardado correctamente en Google Sheets.")
        
    with t4:
        st.markdown("**Checklist diario de limpieza y desinfección por partidas (Plan L+D):**")
        zonas = [
            "Almacén Seco", "Congeladores", "Cámara Frutas", "Cámara Carnes/Lácteos",
            "Cuarto Frío", "Cocina Caliente", "Zona Emplatado", "Abatidores de Temperatura", "Tren de Envasado"
        ]
        df_limpieza_base = pd.DataFrame([{"Partida / Zona": z, "Limpio_Desinfectado": True, "Operario": "Turno Mañana"} for z in zonas])
        df_limpieza = leer_hoja_nube("APPCC_Limpieza", df_limpieza_base)
        df_limpieza_edit = st.data_editor(df_limpieza, use_container_width=True, hide_index=True)

        if st.button("💾 Guardar Limpieza en Google Sheets", type="primary"):
            if guardar_hoja_nube("APPCC_Limpieza", df_limpieza_edit):
                st.success("✅ Registro de limpieza guardado correctamente en Google Sheets.")