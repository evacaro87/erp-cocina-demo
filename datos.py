import streamlit as st
import pandas as pd
import os
import re
from nube import leer_hoja_nube

def cargar_maestros():
    if os.path.exists("centros.xlsx"):
        dc_res = pd.read_excel("centros.xlsx")
    else:
        dc_res = pd.DataFrame([{"Centros": f"Centro {i:02d}", "Poblacion": "Barcelona", "tipo": "Colegio", "Envases": "Barqueta G/L 60", "tipo de linea": "Fria" if i % 2 == 0 else "Caliente", "Produccion": "Diario", "Ruta": "Ruta BCN"} for i in range(1, 47)])
    dc_res.columns = [str(c).strip() for c in dc_res.columns]
    dc = leer_hoja_nube("Centros", dc_res)
    dc.columns = [str(c).strip() for c in dc.columns]

    if os.path.exists("platos.xlsx"):
        dp_res = pd.read_excel("platos.xlsx")
    else:
        dp_res = pd.DataFrame([{"ee_codplato": 2109717, "ee_plato": "Patatas estofadas con verduras sin guisantes", "ee_peso": 303.5, "ee_ingredientes": "Patata Fresca Cubo Grande 65.9% -- Tomate Salsa 9.88% -- Zanahoria Dado 6.59%", "ee_alergias": "SULFITOS"}])
    dp_res.columns = [str(c).strip() for c in dp_res.columns]
    dp = leer_hoja_nube("Recetas", dp_res)
    dp.columns = [str(c).strip() for c in dp.columns]
    dp = dp.dropna(subset=["ee_plato"]).drop_duplicates(subset=["ee_plato"])
    return dc, dp

def _asignar_proveedor_por_defecto(nombre_ing: str) -> str:
    n = nombre_ing.lower()
    if any(x in n for x in ["pollo", "ternera", "cerdo", "lomo", "carne", "jamon", "pavo", "butifarra"]): return "Cárnicas del Vallès"
    if any(x in n for x in ["merluza", "bacalao", "atun", "pescado", "salmon", "rape", "calamar"]): return "Pescados Mercabarna"
    if any(x in n for x in ["tomate", "calabacin", "patata", "cebolla", "pimiento", "zanahoria", "verdura", "espinaca", "judia", "puerro", "ajo"]): return "Hortalizas Frescas Gavà"
    if any(x in n for x in ["leche", "queso", "nata", "yogur", "mantequilla", "huevo"]): return "Lácteos del Prat"
    return "Distribuciones Secos BCN"

def _estimar_precio_y_merma(nombre_ing: str):
    n = nombre_ing.lower()
    if any(x in n for x in ["pollo", "ternera", "cerdo", "carne", "merluza", "salmon", "bacalao"]): return 4.85, 8.0
    if "aceite" in n: return 2.15, 0.0
    if any(x in n for x in ["patata", "verdura", "zanahoria", "calabacin", "cebolla", "puerro"]): return 0.98, 12.0
    if any(x in n for x in ["queso", "nata", "mantequilla"]): return 5.10, 1.0
    return 1.45, 2.0

def catalogo_proveedores_df(df_platos: pd.DataFrame = None):
    if os.path.exists("tarifas_proveedores.xlsx"):
        df_base = pd.read_excel("tarifas_proveedores.xlsx")
        df_base.columns = [str(c).strip() for c in df_base.columns]
    else:
        ings = set()
        if df_platos is not None:
            for txt in df_platos["ee_ingredientes"].dropna():
                for parte in str(txt).split("--"):
                    m = re.search(r"^(.*?)(\d+(?:\.\d+)?)\s*%", parte.strip())
                    if m:
                        nom = re.sub(r"\(.*?\)", "", m.group(1)).strip(" -_")
                        if nom: ings.add(nom)
        if not ings:
            ings = {"Patata Fresca Cubo Grande", "Contramuslo Pollo Deshuesado", "Tomate Salsa Natural", "Macarrón Integral Gallo", "Aceite Girasol Alto Oleico"}
        filas = [{"Producto": ing, "Proveedor": _asignar_proveedor_por_defecto(ing), "Formato_Compra": "Formato Industrial", "Precio_Kg_EUR": _estimar_precio_y_merma(ing)[0], "Merma_%": _estimar_precio_y_merma(ing)[1], "Tarifa_Verificada": "Estimada"} for ing in sorted(ings)]
        df_base = pd.DataFrame(filas)
    df_nube = leer_hoja_nube("Tarifas_Proveedores", df_base)
    df_nube.columns = [str(c).strip() for c in df_nube.columns]
    return df_nube

def inventario_5_secciones_df():
    df_base = pd.DataFrame([
        {"Seccion": "Almacén seco", "Producto": "Macarrón Integral Gallo (Saco 12kg)", "Stock_Actual": 144.0, "Unidad": "Kg", "Coste_Unit_EUR": 1.58},
        {"Seccion": "Almacén seco", "Producto": "Tomate Salsa (Lata 5kg)", "Stock_Actual": 180.0, "Unidad": "Kg", "Coste_Unit_EUR": 1.32},
        {"Seccion": "Almacén seco", "Producto": "Aceite Girasol Alto Oleico (25L)", "Stock_Actual": 125.0, "Unidad": "L", "Coste_Unit_EUR": 2.15},
        {"Seccion": "Consumibles", "Producto": "Barqueta Termosellado G/L 60", "Stock_Actual": 1920.0, "Unidad": "Uds", "Coste_Unit_EUR": 0.24},
        {"Seccion": "Consumibles", "Producto": "Bobina Film Termosellado Gas", "Stock_Actual": 14.0, "Unidad": "Rollos", "Coste_Unit_EUR": 38.50},
        {"Seccion": "Consumibles", "Producto": "Etiquetas Térmicas 100x120 mm", "Stock_Actual": 8500.0, "Unidad": "Uds", "Coste_Unit_EUR": 0.03},
        {"Seccion": "Productos de limpieza", "Producto": "Desengrasante Alcalino Espumante 20L", "Stock_Actual": 60.0, "Unidad": "L", "Coste_Unit_EUR": 2.40},
        {"Seccion": "Productos de limpieza", "Producto": "Desinfectante Bactericida APPCC 20L", "Stock_Actual": 40.0, "Unidad": "L", "Coste_Unit_EUR": 2.85},
        {"Seccion": "Nevera carnes, lacteos y embutidos", "Producto": "Contramuslo Pollo (4x2,5kg)", "Stock_Actual": 95.0, "Unidad": "Kg", "Coste_Unit_EUR": 4.65},
        {"Seccion": "Nevera carnes, lacteos y embutidos", "Producto": "Quesitos Fundidos / Lácteos", "Stock_Actual": 32.0, "Unidad": "Kg", "Coste_Unit_EUR": 5.20},
        {"Seccion": "Nevera fruta y verdura", "Producto": "Patata Fresca Cubo Grande", "Stock_Actual": 210.0, "Unidad": "Kg", "Coste_Unit_EUR": 0.88},
        {"Seccion": "Nevera fruta y verdura", "Producto": "Zanahoria Dado y Calabacín", "Stock_Actual": 85.0, "Unidad": "Kg", "Coste_Unit_EUR": 1.15},
    ])
    return leer_hoja_nube("Inventario", df_base)

def _buscar_precio_y_merma(nombre_ing: str, df_cat: pd.DataFrame):
    nom_low = nombre_ing.lower().strip()
    ex = df_cat[df_cat["Producto"].str.lower().str.strip() == nom_low]
    if not ex.empty:
        m = ex.sort_values("Precio_Kg_EUR").iloc[0]
        return float(m["Precio_Kg_EUR"]), float(m["Merma_%"]), m["Proveedor"]
    coinc = df_cat[df_cat["Producto"].str.lower().apply(lambda p: any(w in p for w in nom_low.split() if len(w) > 3))]
    if not coinc.empty:
        m = coinc.sort_values("Precio_Kg_EUR").iloc[0]
        return float(m["Precio_Kg_EUR"]), float(m["Merma_%"]), m["Proveedor"]
    p_est, m_est = _estimar_precio_y_merma(nombre_ing)
    return p_est, m_est, _asignar_proveedor_por_defecto(nombre_ing)

def calcular_escandallo_plato(fila_plato, precio_venta_sin_iva=2.85, df_platos_all=None):
    peso_g = float(fila_plato["ee_peso"]) if pd.notna(fila_plato["ee_peso"]) and float(fila_plato["ee_peso"]) > 0 else 250.0
    peso_kg = peso_g / 1000.0
    df_cat = catalogo_proveedores_df(df_platos_all)
    desglose, coste_racion = [], 0.0
    for parte in str(fila_plato.get("ee_ingredientes", "")).split("--"):
        m = re.search(r"^(.*?)(\d+(?:\.\d+)?)\s*%", parte.strip())
        if m:
            nom = re.sub(r"\(.*?\)", "", m.group(1)).strip(" -_")
            pct = float(m.group(2))
            p_kg, merma, prov = _buscar_precio_y_merma(nom, df_cat)
            c_bruta = round((peso_kg * (pct / 100.0)) * (1.0 + merma / 100.0), 4)
            c_real = round(c_bruta * p_kg, 4)
            coste_racion += c_real
            desglose.append({"Ingrediente": nom, "Proveedor_Ref": prov, "%_Formula": pct, "Cant_Bruta_Kg": c_bruta, "Precio_Kg_EUR": p_kg, "Merma_%": merma, "Coste_Real_EUR": c_real})
    coste_racion = round(max(coste_racion, 0.35), 3)
    fc_pct = round((coste_racion / precio_venta_sin_iva) * 100, 1)
    marg_eur = round(precio_venta_sin_iva - coste_racion, 3)
    marg_pct = round((marg_eur / precio_venta_sin_iva) * 100, 1)
    return pd.DataFrame(desglose), coste_racion, fc_pct, marg_eur, marg_pct

def generar_necesidades_compra_df(df_res: pd.DataFrame, df_platos: pd.DataFrame) -> pd.DataFrame:
    df_cat = catalogo_proveedores_df(df_platos)
    totales = {}
    for _, row in df_res.iterrows():
        match_p = df_platos[df_platos["ee_plato"] == row["Plato"]]
        if match_p.empty: continue
        for parte in str(match_p.iloc[0].get("ee_ingredientes", "")).split("--"):
            m = re.search(r"^(.*?)(\d+(?:\.\d+)?)\s*%", parte.strip())
            if m:
                nom = re.sub(r"\(.*?\)", "", m.group(1)).strip(" -_")
                pct = float(m.group(2))
                kg_net = float(row["Total_Kg"]) * (pct / 100.0)
                p_kg, merma, prov = _buscar_precio_y_merma(nom, df_cat)
                kg_brut = kg_net * (1.0 + merma / 100.0)
                k = (prov, nom)
                if k not in totales:
                    totales[k] = {"Proveedor": prov, "Ingrediente": nom, "Kg_Netos": 0.0, "Kg_A_Comprar_Con_Merma": 0.0, "Precio_Kg_EUR": p_kg}
                totales[k]["Kg_Netos"] += kg_net
                totales[k]["Kg_A_Comprar_Con_Merma"] += kg_brut
    if not totales: return pd.DataFrame()
    df_out = pd.DataFrame(list(totales.values()))
    df_out["Kg_Netos"] = df_out["Kg_Netos"].round(2)
    df_out["Kg_A_Comprar_Con_Merma"] = df_out["Kg_A_Comprar_Con_Merma"].round(2)
    df_out["Coste_Estimado_EUR"] = (df_out["Kg_A_Comprar_Con_Merma"] * df_out["Precio_Kg_EUR"]).round(2)
    return df_out.sort_values(["Proveedor", "Ingrediente"])

def actualizar_stock_inventario(df_movs: pd.DataFrame, col_prod: str, col_cant: str, operacion: str = "sumar") -> int:
    from nube import guardar_hoja_nube
    if df_movs is None or df_movs.empty:
        return 0
    df_inv = inventario_5_secciones_df().copy()
    modificados = 0
    for _, r in df_movs.iterrows():
        prod = str(r.get(col_prod, "")).strip()
        cant = float(pd.to_numeric(r.get(col_cant, 0), errors="coerce") or 0)
        if not prod or cant <= 0:
            continue
        palabras = [w for w in prod.lower().split() if len(w) > 3]
        idx_match = -1
        for i, ri in df_inv.iterrows():
            p_inv = str(ri["Producto"]).lower()
            if prod.lower() in p_inv or p_inv in prod.lower() or (palabras and any(w in p_inv for w in palabras)):
                idx_match = i
                break
        if idx_match >= 0:
            actual = float(pd.to_numeric(df_inv.at[idx_match, "Stock_Actual"], errors="coerce") or 0)
            nuevo = round(actual + cant, 2) if operacion == "sumar" else round(max(0.0, actual - cant), 2)
            df_inv.at[idx_match, "Stock_Actual"] = nuevo
            modificados += 1
        elif operacion == "sumar":
            n_low = prod.lower()
            sec = "Nevera carnes, lacteos y embutidos" if any(x in n_low for x in ["pollo", "ternera", "cerdo", "carne", "pescado", "merluza", "queso", "leche"]) else ("Nevera fruta y verdura" if any(x in n_low for x in ["patata", "tomate", "zanahoria", "verdura", "calabacin", "cebolla", "fruta"]) else "Almacen seco")
            p_est, _ = _estimar_precio_y_merma(prod)
            nueva_fila = pd.DataFrame([{"Seccion": sec, "Producto": prod, "Stock_Actual": round(cant, 2), "Unidad": "Kg", "Coste_Unit_EUR": p_est}])
            df_inv = pd.concat([df_inv, nueva_fila], ignore_index=True)
            modificados += 1
    if modificados > 0:
        df_inv["Valor_Stock_EUR"] = (pd.to_numeric(df_inv["Stock_Actual"], errors="coerce") * pd.to_numeric(df_inv["Coste_Unit_EUR"], errors="coerce")).round(2)
        guardar_hoja_nube("Inventario", df_inv)
    return modificados
