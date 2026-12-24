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
    filas = []
    ahora = datetime.now().strftime("%d/%m/%Y %H:%M")
    for _, r in df_registro.iterrows():
        if tipo_control == "Cámaras":
            elem = r.get("Equipo", "")
            val = f"{r.get('Temp_C', '')} °C (Máx: {r.get('Limite_Max_C', '')}°C)"
            ok = "Correcto" if r.get("Correcto") else "⚠️ Revisar"
        elif tipo_control == "Aceites TPM":
            elem = r.get("Freidora", "")
            val = f"{r.get('TPM_%', '')}% TPM"
            ok = r.get("Accion_Requerida", "")
        else:
            elem = r.get("Partida / Zona", "")
            val = f"Operario: {r.get('Operario', '')}"
            ok = "Limpio" if r.get("Limpio_Desinfectado") else "⚠️ Pendiente"
        filas.append({"Fecha_Hora": ahora, "Control": tipo_control, "Elemento_Zona": elem, "Registro": val, "Estado": ok})
    
    df_nuevo = pd.DataFrame(filas)
    df_hist_actual = leer_hoja_nube("APPCC_Historico", pd.DataFrame())
    cols_limpias = ["Fecha_Hora", "Control", "Elemento_Zona", "Registro", "Estado"]
    if not df_hist_actual.empty and set(cols_limpias).issubset(df_hist_actual.columns):
        df_total = pd.concat([df_hist_actual[cols_limpias], df_nuevo], ignore_index=True)
    else:
        df_total = df_nuevo
    guardar_hoja_nube("APPCC_Historico", df_total)
