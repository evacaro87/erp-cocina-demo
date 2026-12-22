from fpdf import FPDF
import re

def _limpiar_texto_pdf(texto: str) -> str:
    """Convierte caracteres Unicode a latin-1 seguro para evitar errores en FPDF."""
    reemplazos = {
        "≥": ">=", "≤": "<=", "€": "EUR", "·": "-",
        "–": "-", "—": "-", "“": '"', "”": '"', "’": "'"
    }
    txt = str(texto)
    for k, v in reemplazos.items():
        txt = txt.replace(k, v)
    return txt.encode("latin-1", "replace").decode("latin-1")

class EtiquetaCocinaGava(FPDF):
    def __init__(self):
        super().__init__(orientation="P", unit="mm", format=(100, 120))
        self.set_auto_page_break(auto=False)

    def dibujar(self, d, es_fria):
        self.add_page()
        # Marco exterior de seguridad para impresora térmica
        self.rect(3, 3, 94, 114)
        
        self.set_xy(4, 4)
        self.set_font("Helvetica", "B", 9.5)
        if es_fria:
            self.set_fill_color(15, 23, 42)
            self.set_text_color(255, 255, 255)
            self.cell(92, 7.5, _limpiar_texto_pdf("LÍNEA FRÍA - ENVASADO CON GAS PROTECTOR"), border=1, ln=True, align="C", fill=True)
            self.set_text_color(0, 0, 0)
        else:
            self.set_fill_color(226, 232, 240)
            self.cell(92, 7.5, _limpiar_texto_pdf("LÍNEA CALIENTE - CONSUMO EN EL DÍA"), border=1, ln=True, align="C", fill=True)
            
        # Nombre del plato
        self.set_xy(5, 14)
        self.set_font("Helvetica", "B", 10)
        self.multi_cell(90, 4.5, _limpiar_texto_pdf(str(d["plato"]).upper()))
        
        # Ingredientes
        self.set_xy(5, self.get_y() + 2)
        self.set_font("Helvetica", "", 6.5)
        ing_txt = "INGREDIENTES: " + str(d["ingredientes"])[:320]
        self.multi_cell(90, 3.1, _limpiar_texto_pdf(ing_txt))
        
        # Bloque sanitario y conservación
        self.line(4, 63, 96, 63)
        self.set_xy(5, 65)
        self.set_font("Helvetica", "B", 7.5)
        if es_fria:
            self.cell(90, 4.5, _limpiar_texto_pdf(f"CADUCIDAD: {d['fecha_cad']}  |  LOTE: {d['lote']}"), ln=True)
            self.set_x(5)
            self.set_font("Helvetica", "", 7)
            self.cell(90, 4, _limpiar_texto_pdf("Conservar refrigerado entre 0°C y 4°C. Regenerar a >70°C."), ln=True)
        else:
            self.cell(90, 4.5, _limpiar_texto_pdf(f"CONSUMO INMEDIATO ({d['fecha_cad']})  |  LOTE: {d['lote']}"), ln=True)
            self.set_x(5)
            self.set_font("Helvetica", "", 7)
            self.cell(90, 4, _limpiar_texto_pdf("Mantener en caliente >= 65°C hasta su servicio."), ln=True)
            
        self.set_x(5)
        self.set_font("Helvetica", "B", 7)
        self.cell(90, 4.5, _limpiar_texto_pdf("ELABORADO POR: GAVACHEF CENTRAL · RGSEAA 26.013781/B"), ln=True)

        # Bloque logístico inferior
        self.line(4, 92, 96, 92)
        self.set_xy(5, 94)
        self.set_font("Helvetica", "B", 9.5)
        linea_txt = "FRÍA" if es_fria else "CALIENTE"
        self.cell(90, 5, _limpiar_texto_pdf(f"{linea_txt} | {d['centro']} ({d['poblacion']})"), ln=True)
        self.set_x(5)
        self.set_font("Helvetica", "B", 10.5)
        self.cell(90, 6.5, _limpiar_texto_pdf(f"PESO NETO: {d['peso_bandeja']} kg   |   BARQUETA {d['num_actual']}/{d['num_total']}"), ln=True)

def extraer_ing(txt, kg):
    res = []
    for p in str(txt).split("--"):
        m = re.search(r"^(.*?)(\d+(?:\.\d+)?)\s*%", p.strip())
        if m:
            res.append((re.sub(r"\(.*?\)", "", m.group(1)).strip(" -_"), float(m.group(2)), round(kg * float(m.group(2)) / 100.0, 3)))
    return res

def asignar_proveedor(nombre_ing):
    n = nombre_ing.lower()
    if any(x in n for x in ["pollo", "ternera", "cerdo", "lomo", "carne"]):
        return "Cárnicas del Vallès"
    if any(x in n for x in ["merluza", "bacalao", "atun", "pescado", "salmon"]):
        return "Pescados Mercabarna"
    if any(x in n for x in ["tomate", "calabacin", "patata", "cebolla", "pimiento", "zanahoria", "verdura"]):
        return "Hortalizas Frescas Gavà"
    if any(x in n for x in ["leche", "queso", "nata", "yogur", "mantequilla"]):
        return "Lácteos del Prat"
    return "Distribuciones Secos BCN"
