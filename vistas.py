import streamlit as st
import pandas as pd
from datetime import datetime
from nube import leer_hoja_nube, guardar_hoja_nube, registrar_historico_appcc

def render_calidad_appcc(df_res: pd.DataFrame):
    st.markdown("### Control Sanitario, Trazabilidad y Registros APPCC")
    t1, t2, t3, t4, t5 = st.tabs([
        "🔍 Trazabilidad y Albaranes",
        "❄️ Control de Cámaras",
        "🍟 Aceites Fritura (TPM)",
        "🧼 Limpieza y Desinfección",
        "📜 Histórico Auditoría"
    ])
    
    with t1:
        st.markdown("#### 1. Recepción Rápida de Albaranes y Lotes de Proveedor")
        st.info("💡 Añade tantas filas como productos vengan en el albarán (puedes poner distintos lotes para un mismo nº de albarán) y pulsa Guardar.")
        
        hoy_str = datetime.now().strftime("%d/%m/%Y")
        df_alb_base = pd.DataFrame([
            {"Fecha_Recepcion": hoy_str, "Proveedor": "Cárnicas del Vallès", "Num_Albaran": "ALB-2026-001", "Producto": "Contramuslo Pollo", "Lote_Proveedor": "L2612-A89", "Caducidad": "30/12/2026", "Temp_Recepcion_C": 2.1, "Enlace_Foto_Drive": ""},
            {"Fecha_Recepcion": hoy_str, "Proveedor": "Cárnicas del Vallès", "Num_Albaran": "ALB-2026-001", "Producto": "Lomo Cerdo Fresco", "Lote_Proveedor": "L2612-B14", "Caducidad": "02/01/2027", "Temp_Recepcion_C": 2.4, "Enlace_Foto_Drive": ""},
        ])
        df_alb = leer_hoja_nube("APPCC_Albaranes", df_alb_base)
        
        busq_lote = st.text_input("🔎 Buscar por Lote de Proveedor, Producto o Nº Albarán (en caso de alerta sanitaria):", "")
        df_alb_mostrar = df_alb[df_alb.apply(lambda r: busq_lote.lower() in str(r.values).lower(), axis=1)] if busq_lote else df_alb

        df_alb_edit = st.data_editor(
            df_alb_mostrar,
            use_container_width=True,
            hide_index=True,
            num_rows="dynamic" if not busq_lote else "fixed"
        )

        c_b1, c_b2 = st.columns([1, 2])
        with c_b1:
            if not busq_lote and st.button("💾 Guardar Albaranes y Lotes en Google Sheets", type="primary"):
                if guardar_hoja_nube("APPCC_Albaranes", df_alb_edit):
                    st.success("✅ Lotes de albarán guardados en Google Sheets.")
        with c_b2:
            foto_temp = st.file_uploader("📸 Subir foto/PDF de albarán (vista rápida en pantalla):", type=["pdf", "jpg", "png"], label_visibility="collapsed")
            if foto_temp is not None:
                st.success(f"Archivo '{foto_temp.name}' cargado. Para archivo permanente en la nube, guárdalo en tu carpeta de Google Drive y pega el enlace en la tabla.")

        st.markdown("---")
        st.markdown("#### 2. Trazabilidad de Lotes Producidos y Expedidos por Ruta")
        st.dataframe(df_res[["Lote", "Cod_Plato", "Plato", "Centro", "Ruta", "Linea", "Total_Kg"]], use_container_width=True, hide_index=True)
        
    with t2:
        st.markdown("**Registro de temperaturas de cámaras frigoríficas (Refrigeración 0-4°C | Congelación <= -18°C):**")
        df_cam_base = pd.DataFrame([
            {"Equipo": "01 Almacén Seco", "Temp_C": 18.5, "Limite_Max_C": 22.0, "Correcto": True},
            {"Equipo": "02 Cámara Frutas y Verduras", "Temp_C": 4.2, "Limite_Max_C": 6.0, "Correcto": True},
            {"Equipo": "03 Cámara Carnes y Lácteos", "Temp_C": 2.4, "Limite_Max_C": 4.0, "Correcto": True},
            {"Equipo": "04 Congelador 1", "Temp_C": -19.5, "Limite_Max_C": -18.0, "Correcto": True},
            {"Equipo": "05 Congelador 2", "Temp_C": -20.1, "Limite_Max_C": -18.0, "Correcto": True},
            {"Equipo": "06 Cuarto Frío / Emplatado", "Temp_C": 10.5, "Limite_Max_C": 12.0, "Correcto": True},
        ])
        df_cam = leer_hoja_nube("APPCC_Camaras", df_cam_base)
        df_cam_edit = st.data_editor(df_cam, use_container_width=True, hide_index=True)
        if st.button("💾 Guardar Temperaturas + Sellar Histórico", type="primary"):
            if guardar_hoja_nube("APPCC_Camaras", df_cam_edit):
                registrar_historico_appcc("Cámaras", df_cam_edit)
                st.success("✅ Temperaturas guardadas y selladas con fecha/hora en el histórico.")
        
    with t3:
        st.markdown("**Control de compuestos polares en aceites de fritura (Límite legal máximo: 25% TPM):**")
        df_ac_base = pd.DataFrame([
            {"Freidora": "01 Línea Caliente", "TPM_%": 14.0, "Accion_Requerida": "Apto para uso"},
            {"Freidora": "02 Línea Fría", "TPM_%": 22.0, "Accion_Requerida": "⚠️ Vigilar / Próximo cambio"},
        ])
        df_ac = leer_hoja_nube("APPCC_Aceites", df_ac_base)
        df_ac_edit = st.data_editor(df_ac, use_container_width=True, hide_index=True)
        if st.button("💾 Guardar Aceites + Sellar Histórico", type="primary"):
            if guardar_hoja_nube("APPCC_Aceites", df_ac_edit):
                registrar_historico_appcc("Aceites TPM", df_ac_edit)
                st.success("✅ Control de aceites guardado y sellado con fecha/hora.")
        
    with t4:
        st.markdown("**Checklist diario de limpieza y desinfección por partidas (Plan L+D):**")
        zonas = ["Almacén Seco", "Congeladores", "Cámara Frutas", "Cámara Carnes/Lácteos", "Cuarto Frío", "Cocina Caliente", "Zona Emplatado", "Abatidores de Temperatura", "Tren de Envasado"]
        df_limp_base = pd.DataFrame([{"Partida / Zona": z, "Limpio_Desinfectado": True, "Operario": "Turno Mañana"} for z in zonas])
        df_limp = leer_hoja_nube("APPCC_Limpieza", df_limp_base)
        df_limp_edit = st.data_editor(df_limp, use_container_width=True, hide_index=True)
        if st.button("💾 Guardar Limpieza + Sellar Histórico", type="primary"):
            if guardar_hoja_nube("APPCC_Limpieza", df_limp_edit):
                registrar_historico_appcc("Limpieza L+D", df_limp_edit)
                st.success("✅ Limpieza guardada y sellada con fecha/hora.")

    with t5:
        st.markdown("**Registro histórico inalterable para Inspección Sanitaria:**")
        df_hist = leer_hoja_nube("APPCC_Historico", pd.DataFrame())
        if df_hist.empty:
            st.info("Aún no hay registros sellados. Pulsa guardar en Cámaras, Aceites o Limpieza para crear el primer sello.")
        else:
            st.dataframe(df_hist.iloc[::-1], use_container_width=True, hide_index=True)
