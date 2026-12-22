import streamlit as st
import pandas as pd
import os
import re
import io

@st.cache_data
def cargar_maestros():
    if os.path.exists("centros.xlsx"):
        dc = pd.read_excel("centros.xlsx")
    else:
        dc = pd.DataFrame([
            {
                "Centros": f"Centro {i:02d}", "Poblacion": "Barcelona", "tipo": "Colegio",
                "Envases": "Barqueta G/L 60", "tipo de linea": "Fria" if i % 2 == 0 else "Caliente",
                "Produccion": "Diario", "Ruta": "Ruta BCN"
            }
            for i in range(1, 47)
        ])
    dc.columns = [str(c).strip() for c in dc.columns]

    if os.path.exists("platos.xlsx"):
        dp = pd.read_excel("platos.xlsx")
    else:
        dp = pd.DataFrame([
            {
                "ee_codplato": 2109717, "ee_plato": "Patatas estofadas con verduras sin guisantes",
                "ee_peso": 303.5,
                "ee_ingredientes": "Patata Fresca Cubo Grande 65.9% -- Tomate Salsa 9.88% -- Zanahoria Dado 6.59%",
                "ee_alergias": "SULFITOS"
            }
        ])
    dp.columns = [str(c).strip() for c in dp.columns]
    dp = dp.dropna(subset=["ee_plato"]).drop_duplicates(subset=["ee_plato"])
    return dc, dp

def _asignar_proveedor_por_defecto(nombre_ing: str) -> str:
    n = nombre_ing.lower()
    if any(x in n for x in ["pollo", "ternera", "cerdo", "lomo", "carne", "jamon", "pavo", "butifarra"]):
        return "Cárnicas del Vallès"
    if any(x in n for x in ["merluza", "bacalao", "atun", "pescado", "salmon", "rape", "calamar"]):
        return "Pescados Mercabarna"
    if any(x in n for x in ["tomate", "calabacin", "patata", "cebolla", "pimiento", "zanahoria", "verdura", "espinaca", "judia", "puerro", "ajo"]):
        return "Hortalizas Frescas Gavà"
    if any(x in n for x in ["leche", "queso", "nata", "yogur", "mantequilla", "huevo"]):
        return "Lácteos del Prat"
    return "Distribuciones Secos BCN"

def _estimar_precio_y_merma(nombre_ing: str):
    n = nombre_ing.lower()
    if any(x in n for x in ["pollo", "ternera", "cerdo", "carne", "merluza", "salmon", "bacalao"]):
        return 4.85, 8.0
    if "aceite" in n:
        return 2.15, 0.0
    if any(x in n for x in ["patata", "verdura", "zanahoria", "calabacin", "cebolla", "puerro"]):
        return 0.98, 12.0
    if any(x in n for x in ["queso", "nata", "mantequilla"]):
        return 5.10, 1.0
    return 1.45, 2.0

@st.cache_data
def catalogo_proveedores_df(df_platos: pd.DataFrame = None):
    if os.path.exists("tarifas_proveedores.xlsx"):
        df_t = pd.read_excel("tarifas_proveedores.xlsx")
        df_t.columns = [str(c).strip() for c in df_t.columns]
        return df_t

    ingredientes_unicos = set()
    if df_platos is not None:
        for txt in df_platos["ee_ingredientes"].dropna():
            for parte in str(txt).split("--"):
                m = re.search(r"^(.*?)(\d+(?:\.\d+)?)\s*%", parte.strip())
                if m:
                    nom = re.sub(r"\(.*?\)", "", m.group(1)).strip(" -_")
                    if nom:
                        ingredientes_unicos.add(nom)

    if not ingredientes_unicos:
        ingredientes_unicos = {
            "Patata Fresca Cubo Grande",
            "Contramuslo Pollo Deshuesado",
            "Tomate Salsa Natural",
            "Macarrón Integral Gallo",
            "Aceite Girasol Alto Oleico"
        }

    filas = []
    for ing in sorted(ingredientes_unicos):
        precio_est, merma_est = _estimar_precio_y_merma(ing)
        filas.append({
            "Producto": ing,
            "Proveedor": _asignar_proveedor_por_defecto(ing),
            "Formato_Compra": "Formato Industrial",
            "Precio_Kg_EUR": precio_est,
            "Merma_%": merma_est,
            "Tarifa_Verificada": "Estimada (Subir Excel)"
        })
    return pd.DataFrame(filas)

@st.cache_data
def inventario_5_secciones_df():
    return pd.DataFrame([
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

def _buscar_precio_y_merma(nombre_ing: str, df_cat: pd.DataFrame):
    nom_low = nombre_ing.lower().strip()
    exacta = df_cat[df_cat["Producto"].str.lower().str.strip() == nom_low]
    if not exacta.empty:
        mejor = exacta.sort_values("Precio_Kg_EUR").iloc[0]
        return float(mejor["Precio_Kg_EUR"]), float(mejor["Merma_%"]), mejor["Proveedor"]

    coincidencias = df_cat[df_cat["Producto"].str.lower().apply(
        lambda p: any(palabra in p for palabra in nom_low.split() if len(palabra) > 3)
    )]
    if not coincidencias.empty:
        mejor = coincidencias.sort_values("Precio_Kg_EUR").iloc[0]
        return float(mejor["Precio_Kg_EUR"]), float(mejor["Merma_%"]), mejor["Proveedor"]
    
    p_est, m_est = _estimar_precio_y_merma(nombre_ing)
    return p_est, m_est, _asignar_proveedor_por_defecto(nombre_ing)

def calcular_escandallo_plato(fila_plato, precio_venta_sin_iva=2.85, df_platos_all=None):
    peso_g = float(fila_plato["ee_peso"]) if pd.notna(fila_plato["ee_peso"]) and float(fila_plato["ee_peso"]) > 0 else 250.0
    peso_kg = peso_g / 1000.0
    df_cat = catalogo_proveedores_df(df_platos_all)
    desglose = []
    coste_racion = 0.0

    for parte in str(fila_plato.get("ee_ingredientes", "")).split("--"):
        m = re.search(r"^(.*?)(\d+(?:\.\d+)?)\s*%", parte.strip())
        if m:
            nom = re.sub(r"\(.*?\)", "", m.group(1)).strip(" -_")
            pct = float(m.group(2))
            cant_neta_kg = peso_kg * (pct / 100.0)
            precio_kg, merma_pct, proveedor = _buscar_precio_y_merma(nom, df_cat)
            
            cant_bruta_kg = round(cant_neta_kg * (1.0 + merma_pct / 100.0), 4)
            coste_real = round(cant_bruta_kg * precio_kg, 4)
            coste_racion += coste_real
            
            desglose.append({
                "Ingrediente": nom,
                "Proveedor_Ref": proveedor,
                "%_Formula": pct,
                "Cant_Bruta_Kg": cant_bruta_kg,
                "Precio_Kg_EUR": precio_kg,
                "Merma_%": merma_pct,
                "Coste_Real_EUR": coste_real
            })

    coste_racion = round(max(coste_racion, 0.35), 3)
    food_cost_pct = round((coste_racion / precio_venta_sin_iva) * 100, 1)
    margen_eur = round(precio_venta_sin_iva - coste_racion, 3)
    margen_pct = round((margen_eur / precio_venta_sin_iva) * 100, 1)
    return pd.DataFrame(desglose), coste_racion, food_cost_pct, margen_eur, margen_pct

def generar_necesidades_compra_df(df_res: pd.DataFrame, df_platos: pd.DataFrame) -> pd.DataFrame:
    df_cat = catalogo_proveedores_df(df_platos)
    totales_ing = {}

    for _, prod_row in df_res.iterrows():
        plato_nom = prod_row["Plato"]
        kg_producir = float(prod_row["Total_Kg"])
        match_p = df_platos[df_platos["ee_plato"] == plato_nom]
        if match_p.empty:
            continue
        ing_str = str(match_p.iloc[0].get("ee_ingredientes", ""))
        for parte in ing_str.split("--"):
            m = re.search(r"^(.*?)(\d+(?:\.\d+)?)\s*%", parte.strip())
            if m:
                nom = re.sub(r"\(.*?\)", "", m.group(1)).strip(" -_")
                pct = float(m.group(2))
                kg_netos = kg_producir * (pct / 100.0)
                precio_kg, merma_pct, prov = _buscar_precio_y_merma(nom, df_cat)
                kg_brutos = kg_netos * (1.0 + merma_pct / 100.0)
                
                clave = (prov, nom)
                if clave not in totales_ing:
                    totales_ing[clave] = {
                        "Proveedor": prov,
                        "Ingrediente": nom,
                        "Kg_Netos": 0.0,
                        "Kg_A_Comprar_Con_Merma": 0.0,
                        "Precio_Kg_EUR": precio_kg
                    }
                totales_ing[clave]["Kg_Netos"] += kg_netos
                totales_ing[clave]["Kg_A_Comprar_Con_Merma"] += kg_brutos

    if not totales_ing:
        return pd.DataFrame()

    df_out = pd.DataFrame(list(totales_ing.values()))
    df_out["Kg_Netos"] = df_out["Kg_Netos"].round(2)
    df_out["Kg_A_Comprar_Con_Merma"] = df_out["Kg_A_Comprar_Con_Merma"].round(2)
    df_out["Coste_Estimado_EUR"] = (df_out["Kg_A_Comprar_Con_Merma"] * df_out["Precio_Kg_EUR"]).round(2)

    df_out = pd.DataFrame(list(totales_ing.values()))
    df_out["Kg_Netos"] = df_out["Kg_Netos"].round(2)
    df_out["Kg_A_Comprar_Con_Merma"] = df_out["Kg_A_Comprar_Con_Merma"].round(2)
    df_out["Coste_Estimado_EUR"] = (df_out["Kg_A_Comprar_Con_Merma"] * df_out["Precio_Kg_EUR"]).round(2)
    return df_out.sort_values(["Proveedor", "Ingrediente"])
