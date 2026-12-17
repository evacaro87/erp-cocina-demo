import streamlit as st
import pandas as pd
import os, re, math
from datetime import datetime, timedelta

@st.cache_data
def cargar_maestros():
    if os.path.exists("centros.xlsx"):
        dc = pd.read_excel("centros.xlsx")
    else:
        dc = pd.DataFrame([{"Centros": f"Centro {i:02d}", "Poblacion": "Barcelona", "tipo": "Colegio", "Envases": "Barqueta G/L 60", "tipo de linea": "Fria" if i%2==0 else "Caliente", "Produccion": "Diario", "Ruta": "Ruta BCN"} for i in range(1, 47)])
    dc.columns = [str(c).strip() for c in dc.columns]

    if os.path.exists("platos.xlsx"):
        dp = pd.read_excel("platos.xlsx")
    else:
        dp = pd.DataFrame([{"ee_codplato": 2109717, "ee_plato": "Patatas estofadas con verduras sin guisantes", "ee_peso": 303.5, "ee_ingredientes": "Patata Fresca Cubo Grande 65.9% -- Tomate Salsa 9.88% -- Zanahoria Dado 6.59%", "ee_alergias": "SULFITOS"}])
    dp.columns = [str(c).strip() for c in dp.columns]
    dp = dp.dropna(subset=["ee_plato"]).drop_duplicates(subset=["ee_plato"])
    return dc, dp

def catalogo_proveedores_df():
    return pd.DataFrame([
        {"Producto": "Patata Fresca Cubo Grande", "Proveedor": "Hortalizas Frescas Gavà", "Formato_Compra": "Saco 25 kg (lavada)", "Precio_Kg_EUR": 0.88, "Merma_%": 12.0},
        {"Producto": "Patata Fresca Cubo Grande", "Proveedor": "Mercabarna Hortofrutícola", "Formato_Compra": "Caja 15 kg (2 bolsas x 7,5 kg)", "Precio_Kg_EUR": 0.94, "Merma_%": 10.0},
        {"Producto": "Contramuslo Pollo Deshuesado", "Proveedor": "Cárnicas del Vallès", "Formato_Compra": "Caja 10 kg (4 bolsas x 2,5 kg)", "Precio_Kg_EUR": 4.65, "Merma_%": 8.0},
        {"Producto": "Contramuslo Pollo Deshuesado", "Proveedor": "Avícola Catalana", "Formato_Compra": "Bandeja industrial 12 kg", "Precio_Kg_EUR": 4.90, "Merma_%": 8.0},
        {"Producto": "Tomate Salsa Natural", "Proveedor": "Distribuciones Secos BCN", "Formato_Compra": "Pack 6 latas x 5 kg (30 kg)", "Precio_Kg_EUR": 1.32, "Merma_%": 2.0},
        {"Producto": "Tomate Salsa Natural", "Proveedor": "Conservas del Ebro", "Formato_Compra": "Caja 24 briks x 1 kg", "Precio_Kg_EUR": 1.45, "Merma_%": 1.0},
        {"Producto": "Macarrón Integral Gallo", "Proveedor": "Distribuciones Secos BCN", "Formato_Compra": "Saco 12 kg (4 bolsas x 3 kg)", "Precio_Kg_EUR": 1.58, "Merma_%": 0.0},
        {"Producto": "Aceite Girasol Alto Oleico", "Proveedor": "Aceites del Mediterráneo", "Formato_Compra": "Garrafa 25 Litros", "Precio_Kg_EUR": 2.15, "Merma_%": 0.0},
        {"Producto": "Aceite Girasol Alto Oleico", "Proveedor": "Distribuciones Secos BCN", "Formato_Compra": "Caja 3 garrafas x 5 L", "Precio_Kg_EUR": 2.28, "Merma_%": 0.0},
        {"Producto": "Barqueta Termosellado G/L 60", "Proveedor": "Envases Industriales BCN", "Formato_Compra": "Caja 240 unidades", "Precio_Kg_EUR": 0.24, "Merma_%": 1.0},
    ])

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

def calcular_escandallo_plato(fila_plato, precio_venta_sin_iva=2.85):
    peso_g = float(fila_plato["ee_peso"]) if pd.notna(fila_plato["ee_peso"]) and float(fila_plato["ee_peso"]) > 0 else 250.0
    peso_kg = peso_g / 1000.0
    desglose = []
    coste_racion = 0.0
    for parte in str(fila_plato.get("ee_ingredientes", "")).split("--"):
        m = re.search(r"^(.*?)(\d+(?:\.\d+)?)\s*%", parte.strip())
        if m:
            nom = re.sub(r"\(.*?\)", "", m.group(1)).strip(" -_")
            pct = float(m.group(2))
            cant_bruta_kg = round(peso_kg * (pct / 100.0), 4)
            precio_kg = 4.65 if "pollo" in nom.lower() else (2.15 if "aceite" in nom.lower() else (0.88 if "patata" in nom.lower() else 1.45))
            merma_pct = 12.0 if any(x in nom.lower() for x in ["patata", "verdura", "zanahoria"]) else (8.0 if "pollo" in nom.lower() else 2.0)
            coste_real = round(cant_bruta_kg * precio_kg * (1.0 + merma_pct / 100.0), 4)
            coste_racion += coste_real
            desglose.append({"Ingrediente": nom, "%_Formula": pct, "Cant_Bruta_Kg": cant_bruta_kg, "Precio_Kg_EUR": precio_kg, "Merma_%": merma_pct, "Coste_Real_EUR": coste_real})
    coste_racion = round(max(coste_racion, 0.42), 3)
    food_cost_pct = round((coste_racion / precio_venta_sin_iva) * 100, 1)
    margen_eur = round(precio_venta_sin_iva - coste_racion, 3)
    margen_pct = round((margen_eur / precio_venta_sin_iva) * 100, 1)
    return pd.DataFrame(desglose), coste_racion, food_cost_pct, margen_eur, margen_pct
