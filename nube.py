import streamlit as st
import pandas as pd
from datetime import datetime
from streamlit_gsheets import GSheetsConnection

def conectar_gsheets():
    try:
        return st.connection("gsheets", type=GSheetsConnection)
    except Exception:
        return None

def leer_hoja_nube(nombre_hoja: str, df_respaldo: pd.DataFrame) -> pd.DataFrame:
    conn = conectar_gsheets()
    if conn is None:
        return df_respaldo
    try:
        df = conn.read(worksheet=nombre_hoja, ttl=5)
        if df is not None and not df.empty:
            return df.dropna(how="all")
    except Exception:
        pass
    return df_respaldo

def guardar_hoja_nube(nombre_hoja: str, df: pd.DataFrame) -> bool:
    conn = conectar_gsheets()
    if conn is None:
        return False
    try:
        conn.update(worksheet=nombre_hoja, data=df)
        st.cache_data.clear()
        return True
    except Exception as e:
        st.error(f"Error guardando en Google Sheets ({nombre_hoja}): {e}")
        return False

def registrar_historico_appcc(tipo_control: str, df_registro: pd.DataFrame):
    df_nuevo = df_registro.copy()
    df_nuevo.insert(0, "Fecha_Hora", datetime.now().strftime("%d/%m/%Y %H:%M"))
    df_nuevo.insert(1, "Control", tipo_control)
    df_hist_actual = leer_hoja_nube("APPCC_Historico", pd.DataFrame())
    df_total = pd.concat([df_hist_actual, df_nuevo], ignore_index=True) if not df_hist_actual.empty else df_nuevo
    guardar_hoja_nube("APPCC_Historico", df_total)
