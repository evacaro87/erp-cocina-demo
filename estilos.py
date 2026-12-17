import streamlit as st

def aplicar_estilos():
    st.markdown("""
    <style>
    @import url('https://googleapis.com');
    html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif; color: #1E293B; }
    .stApp { background-color: #F8FAFC; }
    section[data-testid="stSidebar"] { background-color: #FFFFFF; border-right: 1px solid #E2E8F0; }
    .brand-box { padding: 8px 4px 16px 4px; border-bottom: 1px solid #E2E8F0; margin-bottom: 16px; }
    .brand-title { font-size: 1.15rem; font-weight: 700; color: #0F172A; margin: 0; }
    .brand-sub { font-size: 0.75rem; color: #64748B; margin: 2px 0 0 0; font-weight: 500; }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 10px;
        padding: 16px 18px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    div[data-testid="stMetricLabel"] { font-size: 0.75rem; font-weight: 600; text-transform: uppercase; color: #64748B; }
    div[data-testid="stMetricValue"] { font-size: 1.55rem; font-weight: 700; color: #0F172A; }
    .erp-header {
        background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 10px;
        padding: 16px 24px; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center;
    }
    .breadcrumb { font-size: 0.75rem; color: #64748B; font-weight: 500; margin-bottom: 4px; }
    .page-title { font-size: 1.35rem; font-weight: 700; color: #0F172A; margin: 0; }
    .status-pill { background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 5px 12px; border-radius: 6px; font-size: 0.75rem; font-weight: 600; }
    .order-card { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 10px; padding: 14px 18px; margin-bottom: 10px; }
    .tag-fria { background: #E0F2FE; color: #0369A1; padding: 3px 10px; border-radius: 99px; font-size: 0.72rem; font-weight: 700; }
    .tag-caliente { background: #FEE2E2; color: #B91C1C; padding: 3px 10px; border-radius: 99px; font-size: 0.72rem; font-weight: 700; }
    .tag-alerg { background: #FEF3C7; color: #92400E; padding: 3px 8px; border-radius: 4px; font-size: 0.75rem; font-weight: 600; margin-right: 4px; }
    .menu-day-card { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 12px; height: 100%; }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    </style>
    """, unsafe_allow_html=True)

def dibujar_barqueta_visual(nombre_plato, peso_g):
    color = "#D97706" if any(x in nombre_plato.lower() for x in ["macarron", "pasta", "arroz", "lenteja", "pollo"]) else "#16A34A"
    return f"""
    <div style="background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px; padding:16px; text-align:center;">
        <svg viewBox="0 0 320 220" width="100%" style="max-width:300px; margin:auto;">
            <rect x="20" y="25" width="280" height="170" rx="22" fill="#1E293B" stroke="#0F172A" stroke-width="4"/>
            <rect x="34" y="38" width="252" height="144" rx="14" fill="#334155"/>
            <ellipse cx="160" cy="110" rx="108" ry="56" fill="{color}" opacity="0.92"/>
            <circle cx="130" cy="95" r="8" fill="#15803D" opacity="0.8"/>
            <circle cx="185" cy="115" r="7" fill="#DC2626" opacity="0.8"/>
            <rect x="85" y="162" width="150" height="22" rx="4" fill="#0F172A" opacity="0.85"/>
            <text x="160" y="176" fill="#F8FAFC" font-size="10" font-family="sans-serif" font-weight="bold" text-anchor="middle">BARQUETA G/L 60 · {peso_g}g</text>
        </svg>
        <div style="font-size:0.78rem; color:#64748B; margin-top:8px;">Vista previa emplatado en barqueta sin termosellar</div>
    </div>
    """
