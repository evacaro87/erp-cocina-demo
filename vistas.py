import streamlit as st
import pandas as pd
import json
from datetime import datetime
from pydantic import BaseModel
from nube import leer_hoja_nube, guardar_hoja_nube, registrar_historico_appcc

class LineaAlbaran(BaseModel):
    Proveedor: str
    Num_Albaran: str
    Producto: str
    Lote_Proveedor: str
    Caducidad: str
    Cantidad_Recibida_Kg: float

class AlbaranCompleto(BaseModel):
    lineas: list[LineaAlbaran]

def _analizar_albaran_ia(archivo_bytes: bytes, mime_type: str, df_compra: pd.DataFrame) -> pd.DataFrame:
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        st.error("Falta anadir google-genai en requirements.txt.")
        return pd.DataFrame()

    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        st.warning("Anade GEMINI_API_KEY en Settings > Secrets de Streamlit Cloud para activar el escaner.")
        return pd.DataFrame()

    client = genai.Client(api_key=api_key)
    prompt = (
        "Extrae todas las lineas de productos de este albaran de entrega para una cocina central. "
        "Si un producto no tiene lote visible, indica 'SIN LOTE'. Si no tiene caducidad, deja vacio ''. "
        "Convierte las cantidades a numero decimal en kilos o unidades."
    )
    resp = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=[types.Part.from_bytes(data=archivo_bytes, mime_type=mime_type), prompt],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=AlbaranCompleto,
            temperature=0.0,
        ),
    )

    resultado = json.loads(resp.text)
    df_ext = pd.DataFrame(resultado.get("lineas", []))
    if df_ext.empty:
        return df_ext

    hoy_str = datetime.now().strftime("%d/%m/%Y")
    df_ext.insert(0, "Fecha_Recepcion", hoy_str)
    df_ext["Temp_Recepcion_C"] = 3.0
    df_ext["Cantidad_Pedida_Kg"] = 0.0
    df_ext["Verificacion_Pedido"] = "No en pedido"

    df_pedidos_nube = leer_hoja_nube("Pedidos_Diarios", pd.DataFrame())
    df_ref = df_pedidos_nube if (not df_pedidos_nube.empty and "Ingrediente" in df_pedidos_nube.columns and "Kg_A_Comprar_Con_Merma" in df_pedidos_nube.columns) else df_compra

    if df_ref is not None and not df_ref.empty:
        for idx, r in df_ext.iterrows():
            prod_alb = str(r["Producto"]).lower()
            palabras = [w for w in prod_alb.split() if len(w) > 3]
            match = df_ref[df_ref["Ingrediente"].str.lower().apply(lambda x: any(w in x for w in palabras))]
            if not match.empty:
                kg_ped = float(pd.to_numeric(match["Kg_A_Comprar_Con_Merma"], errors="coerce").sum())
                kg_rec = float(r.get("Cantidad_Recibida_Kg", 0))
                df_ext.at[idx, "Cantidad_Pedida_Kg"] = round(kg_ped, 2)
                dif = round(kg_rec - kg_ped, 2)
                if kg_rec < kg_ped * 0.95:
                    df_ext.at[idx, "Verificacion_Pedido"] = f"Faltan {abs(dif)} kg"
                elif kg_rec > kg_ped * 1.05:
                    df_ext.at[idx, "Verificacion_Pedido"] = f"Sobran {dif} kg"
                else:
                    df_ext.at[idx, "Verificacion_Pedido"] = "Cantidad OK"
    return df_ext

def _bloque_escaner_y_historico_albaranes(df_res: pd.DataFrame, df_p: pd.DataFrame = None):
    st.markdown("#### 1. Escaner Inteligente de Albaranes y Cotejo contra Pedidos")
    foto_alb = st.file_uploader("Sube foto o PDF del albaran para extraer lotes y verificar cantidades:", type=["jpg", "jpeg", "png", "pdf"])
    
    if foto_alb is not None:
        if st.button("Analizar Albaran y Cotejar con Pedidos", type="primary"):
            with st.spinner("Leyendo productos, lotes y comparando con pedidos..."):
                df_compra_ref = pd.DataFrame()
                if df_p is not None:
                    from datos import generar_necesidades_compra_df
                    df_compra_ref = generar_necesidades_compra_df(df_res, df_p)
                df_detectado = _analizar_albaran_ia(foto_alb.getvalue(), foto_alb.type, df_compra_ref)
                if not df_detectado.empty:
                    st.session_state["albaran_escaneado"] = df_detectado

    if "albaran_escaneado" in st.session_state and not st.session_state["albaran_escaneado"].empty:
        st.success("Albaran leido. Revisa los lotes, introduce la temperatura medida y guarda en Google Sheets:")
        df_esc_edit = st.data_editor(
            st.session_state["albaran_escaneado"],
            column_config={
                "Temp_Recepcion_C": st.column_config.NumberColumn("Temp. Recepcion (C)", min_value=-25.0, max_value=30.0, step=0.1),
                "Verificacion_Pedido": st.column_config.TextColumn("Cotejo Pedido", disabled=True),
            },
            use_container_width=True,
            hide_index=True
        )
        if st.button("Confirmar y Guardar Albaran en Google Sheets", type="primary"):
            df_hist_alb = leer_hoja_nube("APPCC_Albaranes", pd.DataFrame())
            df_unido = pd.concat([df_hist_alb, df_esc_edit], ignore_index=True) if not df_hist_alb.empty else df_esc_edit
            if guardar_hoja_nube("APPCC_Albaranes", df_unido):
                del st.session_state["albaran_escaneado"]
                st.success("Albaran, lotes y temperaturas guardados correctamente en Google Sheets.")

    st.markdown("---")
    st.markdown("#### 2. Registro Historico de Albaranes y Buscador de Lotes")
    hoy_str = datetime.now().strftime("%d/%m/%Y")
    df_alb_base = pd.DataFrame([
        {"Fecha_Recepcion": hoy_str, "Proveedor": "Carnicas del Valles", "Num_Albaran": "ALB-2026-001", "Producto": "Contramuslo Pollo", "Lote_Proveedor": "L2612-A89", "Caducidad": "30/12/2026", "Cantidad_Recibida_Kg": 25.0, "Temp_Recepcion_C": 2.1, "Cantidad_Pedida_Kg": 25.0, "Verificacion_Pedido": "Cantidad OK"},
    ])
    df_alb = leer_hoja_nube("APPCC_Albaranes", df_alb_base)
    busq_lote = st.text_input("Buscar por Lote de Proveedor, Producto o N Albaran:", "")
    df_alb_mostrar = df_alb[df_alb.apply(lambda r: busq_lote.lower() in str(r.values).lower(), axis=1)] if busq_lote else df_alb

    df_alb_edit = st.data_editor(df_alb_mostrar, use_container_width=True, hide_index=True, num_rows="dynamic" if not busq_lote else "fixed")
    if not busq_lote and st.button("Guardar Cambios Manuales en Albaranes"):
        if guardar_hoja_nube("APPCC_Albaranes", df_alb_edit):
            st.success("Tabla de albaranes actualizada.")

def render_albaranes(df_res: pd.DataFrame, df_p: pd.DataFrame = None):
    st.markdown("### Recepcion de Mercancias y Escaner de Albaranes")
    _bloque_escaner_y_historico_albaranes(df_res, df_p)

def render_calidad_appcc(df_res: pd.DataFrame, df_p: pd.DataFrame = None):
    st.markdown("### Control Sanitario, Trazabilidad y Registros APPCC")
    t1, t2, t3, t4, t5 = st.tabs([
        "Trazabilidad y Albaranes IA",
        "Control de Camaras",
        "Aceites Fritura (TPM)",
        "Limpieza y Desinfeccion",
        "Historico Auditoria"
    ])
    
    with t1:
        _bloque_escaner_y_historico_albaranes(df_res, df_p)
        st.markdown("---")
        st.markdown("#### 3. Trazabilidad de Lotes Producidos y Expedidos por Ruta")
        st.dataframe(df_res[["Lote", "Cod_Plato", "Plato", "Centro", "Ruta", "Linea", "Total_Kg"]], use_container_width=True, hide_index=True)
        
    with t2:
        st.markdown("**Registro de temperaturas de camaras frigorificas:**")
        df_cam_base = pd.DataFrame([
            {"Equipo": "01 Almacen Seco", "Temp_C": 18.5, "Limite_Max_C": 22.0, "Correcto": True},
            {"Equipo": "02 Camara Frutas y Verduras", "Temp_C": 4.2, "Limite_Max_C": 6.0, "Correcto": True},
            {"Equipo": "03 Camara Carnes y Lacteos", "Temp_C": 2.4, "Limite_Max_C": 4.0, "Correcto": True},
            {"Equipo": "04 Congelador 1", "Temp_C": -19.5, "Limite_Max_C": -18.0, "Correcto": True},
            {"Equipo": "05 Congelador 2", "Temp_C": -20.1, "Limite_Max_C": -18.0, "Correcto": True},
            {"Equipo": "06 Cuarto Frio / Emplatado", "Temp_C": 10.5, "Limite_Max_C": 12.0, "Correcto": True},
        ])
        df_cam = leer_hoja_nube("APPCC_Camaras", df_cam_base)
        df_cam_edit = st.data_editor(df_cam, use_container_width=True, hide_index=True)
        if st.button("Guardar Temperaturas + Sellar Historico", type="primary"):
            if guardar_hoja_nube("APPCC_Camaras", df_cam_edit):
                registrar_historico_appcc("Camaras", df_cam_edit)
                st.success("Temperaturas guardadas y selladas correctamente.")
        
    with t3:
        st.markdown("**Control de compuestos polares en aceites de fritura:**")
        df_ac_base = pd.DataFrame([
            {"Freidora": "01 Linea Caliente", "TPM_%": 14.0, "Accion_Requerida": "Apto para uso"},
            {"Freidora": "02 Linea Fria", "TPM_%": 22.0, "Accion_Requerida": "Vigilar / Proximo cambio"},
        ])
        df_ac = leer_hoja_nube("APPCC_Aceites", df_ac_base)
        df_ac_edit = st.data_editor(df_ac, use_container_width=True, hide_index=True)
        if st.button("Guardar Aceites + Sellar Historico", type="primary"):
            if guardar_hoja_nube("APPCC_Aceites", df_ac_edit):
                registrar_historico_appcc("Aceites TPM", df_ac_edit)
                st.success("Control de aceites guardado correctamente.")
        
    with t4:
        st.markdown("**Checklist diario de limpieza y desinfeccion por partidas:**")
        zonas = ["Almacen Seco", "Congeladores", "Camara Frutas", "Camara Carnes", "Cuarto Frio", "Cocina Caliente", "Zona Emplatado", "Abatidores", "Tren de Envasado"]
        df_limp_base = pd.DataFrame([{"Partida / Zona": z, "Limpio_Desinfectado": True, "Operario": "Turno Manana"} for z in zonas])
        df_limp = leer_hoja_nube("APPCC_Limpieza", df_limp_base)
        df_limp_edit = st.data_editor(df_limp, use_container_width=True, hide_index=True)
        if st.button("Guardar Limpieza + Sellar Historico", type="primary"):
            if guardar_hoja_nube("APPCC_Limpieza", df_limp_edit):
                registrar_historico_appcc("Limpieza", df_limp_edit)
                st.success("Limpieza guardada correctamente.")

