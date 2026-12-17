from fpdf import FPDF
import re

class EtiquetaCocinaGava(FPDF):
    def __init__(self):
        super().__init__(orientation="P", unit="mm", format=(100, 120))
        self.set_auto_page_break(auto=False)

    def dibujar(self, d, es_fria):
        self.add_page()
        self.set_xy(4, 4)
        self.set_font("Helvetica", "B", 10)
        if es_fria:
            self.set_fill_color(0, 0, 0)
            self.set_text_color(255, 255, 255)
            self.cell(92, 7, "LINEA FRIA - ENVASADO CON GAS", border=1, ln=True, align="C", fill=True)
            self.set_text_color(0, 0, 0)
        else:
            self.cell(92, 7, "LINEA CALIENTE - CONSUMO EN EL DIA", border=1, ln=True, align="C")
        self.set_xy(5, 14)
        self.set_font("Helvetica", "B", 9.5)
        self.multi_cell(90, 4.2, str(d["plato"]).upper())
        self.set_xy(5, self.get_y() + 2)
        self.set_font("Helvetica", "", 6.5)
        self.multi_cell(90, 3, "INGREDIENTES: " + str(d["ingredientes"])[:300])
        self.set_xy(5, 65)
        self.set_font("Helvetica", "B", 8)
        info = f"CADUCIDAD: {d['fecha_cad']} | Lote: {d['lote']}" if es_fria else "Consumo en el dia (>= 65 C)"
        self.cell(90, 5, info + " | RGSEAA 26.013781/B", ln=True)
        self.set_xy(5, 95)
        self.set_font("Helvetica", "B", 10)
        linea_txt = "FRIA" if es_fria else "CALIENTE"
        self.cell(90, 5, f"{linea_txt} | CENTRO {d['centro']} ({d['poblacion']})", ln=True)
        self.set_x(5)
        self.cell(90, 6, f"NETO: {d['peso_bandeja']} kg - BANDEJA {d['num_actual']}/{d['num_total']}", ln=True)

def extraer_ing(txt, kg):
    res = []
    for p in str(txt).split("--"):
        m = re.search(r"^(.*?)(\d+(?:\.\d+)?)\s*%", p.strip())
        if m:
            res.append((re.sub(r"\(.*?\)", "", m.group(1)).strip(" -_"), float(m.group(2)), round(kg * float(m.group(2))/100.0, 3)))
    return res

def asignar_proveedor(nombre_ing):
    n = nombre_ing.lower()
    if any(x in n for x in ["pollo", "ternera", "cerdo", "lomo", "carne"]): return "Cárnicas del Vallès"
    if any(x in n for x in ["merluza", "bacalao", "atun", "pescado", "salmon"]): return "Pescados Mercabarna"
    if any(x in n for x in ["tomate", "calabacin", "patata", "cebolla", "pimiento", "zanahoria", "verdura"]): return "Hortalizas Frescas Gavà"
    if any(x in n for x in ["leche", "queso", "nata", "yogur", "mantequilla"]): return "Lácteos del Prat"
    return "Distribuciones Secos BCN"
