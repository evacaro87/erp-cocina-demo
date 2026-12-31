import streamlit as st
import pandas as pd
import json
from datetime import datetime
from pydantic import BaseModel
from nube import leer_hoja_nube, guardar_hoja_nube, registrar_historico_appcc
from utilidades import exportar_excel_bytes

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
        st.warning("Anade GEMINI_API_KEY en Settings > Secrets de Streamlit Cloud.")
        return pd.DataFrame()

    client = genai.Client(api_key=api_key)
    prompt = "Extrae lineas de productos de este albaran. Si no hay lote pon 'SIN LOTE'. Cantidad en decimal."
    resp = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=[types.Part.from_bytes(data=archivo_bytes, mime_type=mime_type), prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=AlbaranCompleto, temperature=0.0),
    )

    resultado = json.loads(resp.text)
    df_ext = pd.DataFrame(resultado.get("lineas", []))
    if df_ext.empty:
        return df_ext

    df_ext.insert(0, "Fecha_Recepcion", datetime.now().strftime("%d/%m/%Y"))
    df_ext["Temp_Recepcion_C"] = 3.0
    df_ext["Cantidad_Pedida_Kg"] = 0.0
    df_ext["Verificacion_Pedido"] = "No en pedido"

    df_ped = leer_hoja_nube("Pedidos_Diarios", pd.DataFrame())
    df_ref = df_ped if (not df_ped.empty and "Ingrediente" in df_ped.columns and "Kg_A_Comprar_Con_Merma" in df_ped.columns) else df_compra

    if df_ref is not None and not df_ref.empty:
        for idx, r in df_ext.iterrows():
            palabras = [w for w in str(r["Producto"]).lower().split() if len(w) > 3]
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
    foto_alb = st.file_uploader("Sube foto o PDF del albaran:", type=["jpg", "jpeg", "png", "pdf"])
    if foto_alb is not None and st.button("Analizar Albaran y Cotejar", type="primary"):
        with st.spinner("Leyendo albaran..."):
            df_compra_ref = pd.DataFrame()
            if df_p is not None:
                from datos import generar_necesidades_compra_df
                df_compra_ref = generar_necesidades_compra_df(df_res, df_p)
            df_det = _analizar_albaran_ia(foto_alb.getvalue(), foto_alb.type, df_compra_ref)
            if not df_det.empty:
                st.session_state["albaran_escaneado"] = df_det

        if "albaran_escaneado" in st.session_state and not st.session_state["albaran_escaneado"].empty:
        df_esc_edit = st.data_editor(st.session_state["albaran_escaneado"], use_container_width=True, hide_index=True)
        if st.button("Confirmar y Guardar Albaran en Google Sheets", type="primary"):
            df_hist = leer_hoja_nube("APPCC_Albaranes", pd.DataFrame())
            df_unido = pd.concat([df_hist, df_esc_edit], ignore_index=True) if not df_hist.empty else df_esc_edit
            if guardar_hoja_nube("APPCC_Albaranes", df_unido):
                from datos import actualizar_stock_inventario
                n_act = actualizar_stock_inventario(df_esc_edit, "Producto", "Cantidad_Recibida_Kg", operacion="sumar")
                del st.session_state["albaran_escaneado"]
                st.success(f"Albaran guardado y stock sumado en {n_act} productos del Inventario.")

    st.markdown("---")

    st.markdown("#### 2. Historico de Albaranes y Buscador de Lotes")
    df_alb = leer_hoja_nube("APPCC_Albaranes", pd.DataFrame())
    busq = st.text_input("Buscar por Lote, Producto o Albaran:", "")
    df_show = df_alb[df_alb.apply(lambda r: busq.lower() in str(r.values).lower(), axis=1)] if (busq and not df_alb.empty) else df_alb
    df_alb_edit = st.data_editor(df_show, use_container_width=True, hide_index=True, num_rows="dynamic" if not busq else "fixed")
    if not busq and st.button("Guardar Cambios en Albaranes"):
        if guardar_hoja_nube("APPCC_Albaranes", df_alb_edit):
            st.success("Albaranes actualizados.")

def render_albaranes(df_res: pd.DataFrame, df_p: pd.DataFrame = None):
    st.markdown("### Recepcion de Mercancias y Escaner de Albaranes")
    _bloque_escaner_y_historico_albaranes(df_res, df_p)

def _bloque_escaner_y_historico_albaranes(df_res: pd.DataFrame, df_p: pd.DataFrame = None):
    st.markdown("#### 1. Escaner Inteligente de Albaranes y Cotejo contra Pedidos")
    foto_alb = st.file_uploader("Sube foto o PDF del albaran:", type=["jpg", "jpeg", "png", "pdf"])
    if foto_alb is not None and st.button("Analizar Albaran y Cotejar", type="primary"):
        with st.spinner("Leyendo albaran..."):
            df_compra_ref = pd.DataFrame()
            if df_p is not None:
                from datos import generar_necesidades_compra_df
                df_compra_ref = generar_necesidades_compra_df(df_res, df_p)
            df_det = _analizar_albaran_ia(foto_alb.getvalue(), foto_alb.type, df_compra_ref)
            if not df_det.empty:
                st.session_state["albaran_escaneado"] = df_det

    if "albaran_escaneado" in st.session_state and not st.session_state["albaran_escaneado"].empty:
        df_esc_edit = st.data_editor(st.session_state["albaran_escaneado"], use_container_width=True, hide_index=True)
        if st.button("Confirmar y Guardar Albaran en Google Sheets", type="primary"):
            df_hist = leer_hoja_nube("APPCC_Albaranes", pd.DataFrame())
            df_unido = pd.concat([df_hist, df_esc_edit], ignore_index=True) if not df_hist.empty else df_esc_edit
            if guardar_hoja_nube("APPCC_Albaranes", df_unido):
                from datos import actualizar_stock_inventario
                n_act = actualizar_stock_inventario(df_esc_edit, "Producto", "Cantidad_Recibida_Kg", operacion="sumar")
                del st.session_state["albaran_escaneado"]
                st.success(f"Albaran guardado y stock sumado en {n_act} productos del Inventario.")

    st.markdown("---")
    st.markdown("#### 2. Historico de Albaranes y Buscador de Lotes")
    df_alb = leer_hoja_nube("APPCC_Albaranes", pd.DataFrame())
    busq = st.text_input("Buscar por Lote, Producto o Albaran:", "")
    df_show = df_alb[df_alb.apply(lambda r: busq.lower() in str(r.values).lower(), axis=1)] if (busq and not df_alb.empty) else df_alb
    df_alb_edit = st.data_editor(df_show, use_container_width=True, hide_index=True, num_rows="dynamic" if not busq else "fixed")
    if not busq and st.button("Guardar Cambios en Albaranes"):
        if guardar_hoja_nube("APPCC_Albaranes", df_alb_edit):
            st.success("Albaranes actualizados.")

def render_albaranes(df_res: pd.DataFrame, df_p: pd.DataFrame = None):
    st.markdown("### Recepcion de Mercancias y Escaner de Albaranes")
    _bloque_escaner_y_historico_albaranes(df_res, df_p)

def render_proveedores():
    st.markdown("### Listado Maestro de Proveedores Homologados")
    df_base = pd.DataFrame([
        {"Proveedor": "Carnicas del Valles S.L.", "NIF": "B61234567", "RGSEAA": "10.04521/B", "Categoria": "Carnes y Aves", "Temp_Max_C": 4.0, "Estado": "Homologado", "Ultima_Eval": "15/11/2026", "Contacto": "937123456"},
        {"Proveedor": "Hortalizas Frescas Gava S.A.", "NIF": "A62345678", "RGSEAA": "21.08934/B", "Categoria": "Frutas y Verduras", "Temp_Max_C": 6.0, "Estado": "Homologado", "Ultima_Eval": "20/11/2026", "Contacto": "936621122"},
        {"Proveedor": "Pescados Mercabarna S.L.", "NIF": "B63456789", "RGSEAA": "12.03319/B", "Categoria": "Pescados", "Temp_Max_C": 2.0, "Estado": "Homologado", "Ultima_Eval": "02/12/2026", "Contacto": "935567890"},
        {"Proveedor": "Distribuciones Secos BCN", "NIF": "B64567890", "RGSEAA": "20.11204/B", "Categoria": "Secos y Conservas", "Temp_Max_C": 22.0, "Estado": "Homologado", "Ultima_Eval": "10/10/2026", "Contacto": "934412233"},
        {"Proveedor": "Quimica Industrial Limpieza", "NIF": "B65678901", "RGSEAA": "37.00912/B", "Categoria": "Limpieza y Biocidas", "Temp_Max_C": 25.0, "Estado": "Homologado", "Ultima_Eval": "05/12/2026", "Contacto": "933309988"},
    ])
    df_prov = leer_hoja_nube("Proveedores_Homologados", df_base)
    df_edit = st.data_editor(df_prov, column_config={"Estado": st.column_config.SelectboxColumn("Estado", options=["Homologado", "Condicional", "Suspendido"])}, use_container_width=True, hide_index=True, num_rows="dynamic")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Guardar Proveedores Homologados", type="primary"):
            if guardar_hoja_nube("Proveedores_Homologados", df_edit):
                registrar_historico_appcc("Proveedores Homologados", df_edit)
                st.success("Proveedores guardados.")
    with c2:
        st.download_button("Descargar Proveedores (.xlsx)", data=exportar_excel_bytes({"Proveedores": df_edit}), file_name="Proveedores_Homologados.xlsx")

def render_mantenimiento_equipos():
    st.markdown("### Plan de Mantenimiento Preventivo, Calibracion y Averias")
    t1, t2 = st.tabs(["Plan Preventivo y Sondas", "Parte de Incidencias y Averias"])
    with t1:
        df_base = pd.DataFrame([
            {"Codigo": "EQ-01", "Equipo": "Horno Conveccion Rational", "Zona": "Cocina Caliente", "Frecuencia": "Trimestral", "Ultima_Rev": "15/11/2026", "Proxima_Rev": "15/02/2027", "Estado": "Operativo"},
            {"Codigo": "EQ-02", "Equipo": "Abatidor Temperatura 20B", "Zona": "Linea Fria", "Frecuencia": "Trimestral", "Ultima_Rev": "20/11/2026", "Proxima_Rev": "20/02/2027", "Estado": "Operativo"},
            {"Codigo": "EQ-03", "Equipo": "Termoselladora Linea 1", "Zona": "Envasado", "Frecuencia": "Mensual", "Ultima_Rev": "10/12/2026", "Proxima_Rev": "10/01/2027", "Estado": "Operativo"},
            {"Codigo": "EQ-04", "Equipo": "Sondas Pincho Digitales", "Zona": "Calidad", "Frecuencia": "Calibracion Anual", "Ultima_Rev": "12/09/2026", "Proxima_Rev": "12/09/2027", "Estado": "Calibrado OK"},
        ])
        df_m = leer_hoja_nube("Mantenimiento_Equipos", df_base)
        df_me = st.data_editor(df_m, use_container_width=True, hide_index=True, num_rows="dynamic")
        if st.button("Guardar Plan Mantenimiento", type="primary"):
            if guardar_hoja_nube("Mantenimiento_Equipos", df_me):
                registrar_historico_appcc("Mantenimiento Equipos", df_me)
                st.success("Mantenimiento guardado.")
    with t2:
        df_av = leer_hoja_nube("Mantenimiento_Averias", pd.DataFrame([{"Fecha": datetime.now().strftime("%d/%m/%Y"), "Equipo": "Termoselladora", "Incidencia": "Ajuste resistencia", "Solucion": "Regulada a 165C", "Resuelto": True}]))
        df_ave = st.data_editor(df_av, use_container_width=True, hide_index=True, num_rows="dynamic")
        if st.button("Guardar Parte Averias", type="primary"):
            if guardar_hoja_nube("Mantenimiento_Averias", df_ave):
                registrar_historico_appcc("Averias Equipos", df_ave)
                st.success("Averias guardadas.")

def render_calidad_appcc(df_res: pd.DataFrame, df_p: pd.DataFrame = None):
    st.markdown("### Control Sanitario, Trazabilidad y Registros APPCC")
    t1, t2, t3, t4, t5, t6, t7, t8 = st.tabs([
        "Trazabilidad",
        "Camaras",
        "Agua Potable",
        "Limpieza y Productos",
        "Plagas (DDD)",
        "Mantenimiento Equipos",
        "Aceites",
        "Historico"
    ])
    with t1:
        _bloque_escaner_y_historico_albaranes(df_res, df_p)
        st.dataframe(df_res[["Lote", "Cod_Plato", "Plato", "Centro", "Ruta", "Linea", "Total_Kg"]], use_container_width=True, hide_index=True)
    with t2:
        df_cam = leer_hoja_nube("APPCC_Camaras", pd.DataFrame([{"Equipo": "01 Almacen Seco", "Temp_C": 18.5, "Max_C": 22.0, "OK": True}, {"Equipo": "02 Camara Verduras", "Temp_C": 4.2, "Max_C": 6.0, "OK": True}, {"Equipo": "03 Camara Carnes", "Temp_C": 2.4, "Max_C": 4.0, "OK": True}, {"Equipo": "04 Congelador 1", "Temp_C": -19.5, "Max_C": -18.0, "OK": True}]))
        df_ce = st.data_editor(df_cam, use_container_width=True, hide_index=True)
        if st.button("Guardar Camaras + Sellar", type="primary"):
            if guardar_hoja_nube("APPCC_Camaras", df_ce):
                registrar_historico_appcc("Camaras", df_ce)
                st.success("Camaras guardadas.")
    with t3:
        st.markdown("#### 1. Control Diario Agua (Organoleptico, Cloro 0.2-1.0 ppm y Turbidez <= 1.0 UNF)")
        hoy_s = datetime.now().strftime("%d/%m/%Y")
        df_ad = leer_hoja_nube("APPCC_Agua_Diario", pd.DataFrame([{"Fecha": hoy_s, "Punto": "Grifo Cocina Caliente", "Olor": "Normal", "Color": "Incoloro", "Sabor": "Normal", "Cloro_ppm": 0.45, "Turbidez_UNF": 0.30, "Apto": True}, {"Fecha": hoy_s, "Punto": "Grifo Cuarto Frio", "Olor": "Normal", "Color": "Incoloro", "Sabor": "Normal", "Cloro_ppm": 0.42, "Turbidez_UNF": 0.28, "Apto": True}]))
        df_ade = st.data_editor(df_ad, use_container_width=True, hide_index=True, num_rows="dynamic")
        if st.button("Guardar Agua Diario + Sellar", type="primary"):
            if guardar_hoja_nube("APPCC_Agua_Diario", df_ade):
                registrar_historico_appcc("Agua Diario", df_ade)
                st.success("Control diario agua guardado.")
        st.markdown("#### 2. Control Semanal de pH (Rango legal 6.5 - 9.5)")
        df_as = leer_hoja_nube("APPCC_Agua_Semanal_pH", pd.DataFrame([{"Fecha": hoy_s, "Punto": "Grifo Cocina Caliente", "pH": 7.4, "Conforme": True}, {"Fecha": hoy_s, "Punto": "Grifo Cuarto Frio", "pH": 7.3, "Conforme": True}]))
        df_ase = st.data_editor(df_as, use_container_width=True, hide_index=True, num_rows="dynamic")
        if st.button("Guardar pH Semanal + Sellar", type="primary"):
            if guardar_hoja_nube("APPCC_Agua_Semanal_pH", df_ase):
                registrar_historico_appcc("Agua Semanal pH", df_ase)
                st.success("pH semanal guardado.")
    with t4:
        st.markdown("#### 1. Checklist Diario Limpieza por Partidas")
        zonas = ["Almacen Seco", "Congeladores", "Camara Verduras", "Camara Carnes", "Cuarto Frio", "Cocina Caliente", "Envasado"]
        df_le = st.data_editor(leer_hoja_nube("APPCC_Limpieza", pd.DataFrame([{"Zona": z, "Limpio": True, "Operario": "Turno Manana"} for z in zonas])), use_container_width=True, hide_index=True)
        if st.button("Guardar Checklist Limpieza + Sellar", type="primary"):
            if guardar_hoja_nube("APPCC_Limpieza", df_le):
                registrar_historico_appcc("Limpieza Partidas", df_le)
                st.success("Limpieza guardada.")
        st.markdown("#### 2. Productos Quimicos de Limpieza y Desinfeccion")
        df_pl = leer_hoja_nube("APPCC_Productos_Limpieza", pd.DataFrame([{"Producto": "Desengrasante Alcalino", "Principio_Activo": "Hidroxido sodico", "Dosificacion": "5%-10%", "Registro_Biocida": "Detergente", "Zona": "Hornos/Campanas"}, {"Producto": "Desinfectante Clorado", "Principio_Activo": "Hipoclorito sodico", "Dosificacion": "2% (20ml/L)", "Registro_Biocida": "20-20/40-09812 HA", "Zona": "Superficies"}, {"Producto": "Desinfectante Vegetales", "Principio_Activo": "Hipoclorito alimentario", "Dosificacion": "70 ppm", "Registro_Biocida": "20-20/40-05411 HA", "Zona": "Verduras"}]))
        df_ple = st.data_editor(df_pl, use_container_width=True, hide_index=True, num_rows="dynamic")
        if st.button("Guardar Productos Limpieza"):
            if guardar_hoja_nube("APPCC_Productos_Limpieza", df_ple):
                registrar_historico_appcc("Productos Limpieza", df_ple)
                st.success("Productos guardados.")
    with t5:
        st.markdown("#### Control de Plagas (DDD - Desratizacion y Desinsectacion)")
        df_pg = leer_hoja_nube("APPCC_Control_Plagas", pd.DataFrame([{"Punto": "TR-01 Muelle Recepcion", "Dispositivo": "Portacebos Roedores", "Empresa_ROESB": "ROESB 0412-CAT", "Fecha_Rev": datetime.now().strftime("%d/%m/%Y"), "Actividad": "Sin actividad", "Accion": "Ninguna"}, {"Punto": "IN-01 Cocina Caliente", "Dispositivo": "Insectocaptor UV", "Empresa_ROESB": "ROESB 0412-CAT", "Fecha_Rev": datetime.now().strftime("%d/%m/%Y"), "Actividad": "Sin actividad", "Accion": "Lamina limpia"}]))
        df_pge = st.data_editor(df_pg, use_container_width=True, hide_index=True, num_rows="dynamic")
        if st.button("Guardar Control Plagas + Sellar", type="primary"):
            if guardar_hoja_nube("APPCC_Control_Plagas", df_pge):
                registrar_historico_appcc("Control Plagas DDD", df_pge)
                st.success("Control plagas guardado.")
    with t6:
        render_mantenimiento_equipos()
    with t7:
        df_ae = st.data_editor(leer_hoja_nube("APPCC_Aceites", pd.DataFrame([{"Freidora": "01 Linea Caliente", "TPM_%": 14.0, "Estado": "Apto"}, {"Freidora": "02 Linea Fria", "TPM_%": 22.0, "Estado": "Vigilar"}])), use_container_width=True, hide_index=True)
        if st.button("Guardar Aceites + Sellar", type="primary"):
            if guardar_hoja_nube("APPCC_Aceites", df_ae):
                registrar_historico_appcc("Aceites TPM", df_ae)
                st.success("Aceites guardados.")
    with t8:
        df_hist = leer_hoja_nube("APPCC_Historico", pd.DataFrame())
        st.dataframe(df_hist.iloc[::-1] if not df_hist.empty else pd.DataFrame(), use_container_width=True, hide_index=True)
