import io
import pandas as pd

def exportar_excel_bytes(dict_hojas):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for nombre_hoja, df in dict_hojas.items():
            hoja_limpia = str(nombre_hoja).replace("/", "-").replace(":", "")[:31]
            df.to_excel(writer, sheet_name=hoja_limpia, index=False)
    return output.getvalue()
