import streamlit as st, csv, os
import glob, hashlib, hmac, html, secrets, shutil, tempfile, threading, time
import plotly.graph_objects as go

# --- LIENS DE PAIEMENT (Chariow : Wave / Orange Money / Carte) ---
LIEN_PAY_ESS = os.environ.get("LIEN_PAY_ESS", "https://chariow.com")
LIEN_PAY_FIN = os.environ.get("LIEN_PAY_FIN", "https://chariow.com")
LIEN_PAY_PRE = os.environ.get("LIEN_PAY_PRE", "https://chariow.com")
from pdf2image import convert_from_path
from PIL import Image, ImageDraw, ImageFilter
from moteur import compute_model, build_all, fmt

st.set_page_config(page_title="MatrixPlan Express — Ingénierie Financière & Business Plan SYSCOHADA | Mami Awa Diop", page_icon="🏛️", layout="wide")
# --- DESIGN « FINTECH LUXE » ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Playfair+Display:wght@600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');
#MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stSidebar"], [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stHeaderActionElements"] {display:none !important;}
html {scroll-behavior:smooth;}
.stApp {background:#F8FAFC; color:#0B132B; font-family:'Inter',sans-serif;}
.block-container, [data-testid="stMainBlockContainer"] {max-width:1180px; padding:1.2rem 1.5rem 3rem;}
h1,h2,h3,h4 {font-family:'Plus Jakarta Sans',sans-serif !important; color:#0B132B !important; letter-spacing:-.02em;}
[data-testid="stWidgetLabel"] p {color:#334155; font-weight:600;}
.nav {display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; padding:4px 2px 14px;}
.brand {font:800 1.2rem 'Plus Jakarta Sans',sans-serif; color:#0B132B;}
.brand i {display:inline-block; width:12px; height:12px; background:#D97706; transform:rotate(45deg); margin-right:10px;}
.normes {font-size:.82rem; color:#64748B;}
.stTabs [role="tablist"] {gap:4px; flex-wrap:wrap; background:#FFF; border:1px solid #E2E8F0; border-radius:14px; padding:6px; box-shadow:0 8px 24px rgba(11,19,43,.05);}
.stTabs [role="tab"] {flex:1 1 210px; justify-content:center; height:auto; min-height:44px; padding:8px 12px; border-radius:9px;}
.stTabs [role="tab"] p {font-weight:600; color:#475569;}
.stTabs [role="tab"][aria-selected="true"] {background:#0B132B;}
.stTabs [role="tab"][aria-selected="true"] p {color:#FFF;}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {display:none;}
.stApp, [data-testid="stMain"] {overflow-x:hidden;}
.hero {margin:10px calc(50% - 50vw) 0; padding:clamp(40px,7vw,96px) max(20px, calc(50vw - 566px)) 40px; border-bottom:3px solid #D97706;
 background:radial-gradient(620px 420px at 82% 12%, rgba(245,158,11,.22), transparent 70%), radial-gradient(700px 500px at 8% 95%, rgba(59,130,246,.22), transparent 70%), #0B132B;}
.hero .badge {display:inline-block; border:1px solid #D97706; color:#F59E0B; border-radius:99px; padding:6px 14px; font-size:.8rem; font-weight:600;}
.hero h1 {font-family:'Playfair Display',serif !important; color:#FFF !important; font-size:clamp(2rem,5vw,3.6rem); line-height:1.15; max-width:820px; margin:22px 0 16px; padding:0;}
.hero p {color:#CBD5E1; max-width:640px; font-size:1.08rem; line-height:1.7;}
.acts {display:flex; flex-wrap:wrap; gap:12px; margin-top:26px;}
.btn {display:inline-block; text-align:center; padding:13px 22px; border-radius:10px; font-weight:700; text-decoration:none !important; border:1px solid #D97706;}
.btn.or {background:#F59E0B; color:#0B132B !important;}
.btn.ghost {color:#FFF !important; border-color:#475569;}
.btn.line {color:#0B132B !important; border-color:#CBD5E1;}
.stats {display:grid; grid-template-columns:repeat(4,1fr); margin-top:48px; border-radius:16px; background:rgba(255,255,255,.07); border:1px solid rgba(255,255,255,.16); backdrop-filter:blur(14px);}
.stats div {padding:18px 20px; color:#CBD5E1; font-size:.85rem;}
.stats b {display:block; color:#F59E0B; font:700 1.6rem 'Playfair Display',serif;}
.sec {margin:64px 0 18px; scroll-margin-top:20px;}
.sec h2 {font-family:'Playfair Display',serif !important; font-size:clamp(1.5rem,3vw,2.2rem); margin:0 0 6px; padding:0;}
.sec p, .note {color:#64748B; max-width:720px; line-height:1.6;}
.note {font-size:.82rem;}
.badges {display:flex; flex-wrap:wrap; gap:10px;}
.badges span {background:#FFF; border:1px solid #E2E8F0; border-top:2px solid #D97706; border-radius:10px; padding:12px 18px; font-weight:700; font-size:.9rem;}
.tableau {overflow-x:auto; border:1px solid #E2E8F0; border-radius:16px; background:#FFF;}
.tableau table {width:100%; border-collapse:collapse; margin:0;}
.tableau th, .tableau td {padding:14px 16px; border:0; border-bottom:1px solid #E2E8F0; text-align:left; font-size:.92rem;}
.tableau thead th {background:#0B132B; color:#FFF;}
.tableau td:last-child {background:#FFFBEB; font-weight:600;}
.card ul {list-style:none; padding:0; margin:0;}
.card li {margin:0 0 8px; padding:0; color:#334155; font-size:.9rem; line-height:1.5;}
.checks li::before {content:"✓"; color:#059669; font-weight:800; margin-right:8px;}
.best .checks li::before {color:#D97706;}
.founder {background:#0B132B; border-radius:20px; padding:clamp(24px,4vw,44px); border-left:5px solid #D97706;}
.founder h3 {color:#FFF !important; font-family:'Playfair Display',serif !important; font-size:1.7rem; margin:0; padding:0;}
.founder p {color:#CBD5E1; line-height:1.7; max-width:780px;}
.founder .role {color:#F59E0B; font-weight:600; margin:4px 0 14px;}
.foot {margin-top:64px; background:#0B132B; border-radius:20px; padding:32px; display:grid; grid-template-columns:repeat(3,1fr); gap:24px;}
.foot, .foot b, .foot a {color:#CBD5E1; font-size:.88rem; line-height:1.7;}
.foot b {display:block; color:#F59E0B;}
.grid {display:grid; grid-template-columns:repeat(3,1fr); gap:18px; margin:10px 0 28px;}
.card {background:#FFF; border:1px solid #E2E8F0; border-radius:16px; padding:22px; box-shadow:0 10px 30px rgba(11,19,43,.05); display:flex; flex-direction:column; gap:10px;}
.card h3 {font-size:1.1rem; margin:0; padding:0;}
.card p {color:#475569; margin:0; line-height:1.6; font-size:.93rem;}
.mock {height:120px; border-radius:10px; border:1px solid #E2E8F0;}
.pdf {background:linear-gradient(#0B132B,#0B132B) 30% 18px/34% 10px no-repeat, repeating-linear-gradient(transparent 0 11px,#CBD5E1 11px 14px) 50% 40px/66% 66px no-repeat, #F8FAFC;}
.deck {background:linear-gradient(#F59E0B,#F59E0B) 18px 22px/45% 8px no-repeat, linear-gradient(#FFF,#FFF) 40% 75px/8% 30px no-repeat, linear-gradient(#FFF,#FFF) 55% 65px/8% 50px no-repeat, linear-gradient(#F59E0B,#F59E0B) 70% 45px/8% 70px no-repeat, #0B132B;}
.xls {background:linear-gradient(#D97706,#D97706) 0 0/100% 24px no-repeat, repeating-linear-gradient(90deg,transparent 0 63px,#E2E8F0 63px 64px), repeating-linear-gradient(#FFF 0 23px,#E2E8F0 23px 24px);}
.step b {font:800 2rem 'Plus Jakarta Sans',sans-serif; color:#D97706;}
.price {font:800 1.7rem 'Plus Jakarta Sans',sans-serif; color:#0B132B;}
.card.best {border:2px solid #D97706; box-shadow:0 18px 44px rgba(217,119,6,.16);}
.tag {align-self:flex-start; background:#FEF3C7; color:#92400E; font-size:.75rem; font-weight:700; padding:4px 10px; border-radius:99px;}
.card .btn {margin-top:auto;}
[data-testid="stMetric"] {background:#FFF; border:1px solid #E2E8F0; border-radius:14px; padding:14px 16px;}
[data-testid="stMetricValue"] {color:#0B132B; font:800 1.35rem 'Plus Jakarta Sans',sans-serif;}
.stButton button, .stDownloadButton button, .stLinkButton a {width:100%; min-height:48px; border-radius:10px; background:#0B132B; border:1px solid #0B132B;}
.stButton button p, .stDownloadButton button p, .stLinkButton a p {color:#FFF; font-weight:700;}
.stButton button:hover, .stDownloadButton button:hover, .stLinkButton a:hover {border-color:#F59E0B; box-shadow:0 6px 18px rgba(217,119,6,.25);}
[data-testid="stExpander"] details {background:#FFF; border:1px solid #E2E8F0; border-radius:12px;}
.opt-alert {background:#FFFBEB; border:1px solid #FDE68A; border-radius:12px; padding:14px 18px; color:#78350F; margin:12px 0;}
a:focus-visible, button:focus-visible {outline:3px solid #F59E0B; outline-offset:2px;}
@media (max-width:768px) {
 .block-container, [data-testid="stMainBlockContainer"] {padding:.8rem .9rem 2rem;}
 .grid, .foot {grid-template-columns:1fr;}
 .stats {grid-template-columns:repeat(2,1fr);}
 .tableau th, .tableau td {padding:10px 8px; font-size:.78rem;}
 .stTabs [role="tab"] {flex-basis:45%;}
 .stTabs [role="tab"] p {font-size:.8rem; white-space:normal; text-align:center;}
 .acts .btn {width:100%;}
}
/* Prestige : Obsidienne, Ivoire et Or brossé */
.stApp {background:#FAF9F6;}
.block-container, [data-testid="stMainBlockContainer"] {padding-top:76px !important;}
.top {position:fixed; inset:0 0 auto 0; z-index:999; height:64px; display:flex; align-items:center; justify-content:space-between; padding:0 max(16px, calc(50vw - 566px)); background:rgba(250,249,246,.78); backdrop-filter:blur(16px); -webkit-backdrop-filter:blur(16px); border-bottom:1px solid rgba(15,23,42,.08);}
.top .brand {display:flex; align-items:center; gap:10px; font-size:1.08rem;}
.status {font-size:.74rem; font-weight:700; color:#92400E; border:1px solid rgba(217,119,6,.35); background:#FFF7E6; border-radius:99px; padding:6px 12px;}
.stTabs [role="tablist"] {position:sticky; top:68px; z-index:90; border-radius:99px; background:rgba(255,255,255,.82); backdrop-filter:blur(16px);}
.stTabs [role="tab"] {border-radius:99px; transition:all .3s cubic-bezier(.16,1,.3,1);}
.stTabs [role="tab"]:hover {background:#FFF7E6;}
.stTabs [role="tab"][aria-selected="true"] {background:#070D1F; box-shadow:inset 0 -2px 0 #F59E0B, 0 6px 22px rgba(245,158,11,.35);}
.card, [data-testid="stMetric"] {border:1px solid rgba(15,23,42,.08); box-shadow:0 1px 2px rgba(11,19,43,.04), 0 20px 40px -15px rgba(11,19,43,.08);}
.card {border-radius:20px; transition:transform .3s cubic-bezier(.16,1,.3,1), box-shadow .3s ease;}
.card:hover {transform:translateY(-6px); box-shadow:0 30px 55px -18px rgba(11,19,43,.18);}
.ic {width:46px; height:46px; padding:11px; border-radius:13px; background:#FFF7E6; color:#B45309;}
.hero, .founder, .foot {background:radial-gradient(600px 400px at 85% 10%, rgba(245,158,11,.2), transparent 70%), #070D1F;}
.hero {padding-top:clamp(40px,6vw,80px);}
.cols {display:grid; grid-template-columns:3fr 2fr; gap:48px; align-items:center;}
.hero h1 {font-size:clamp(2rem,4.2vw,3.3rem);}
.hero h1 em {color:#F59E0B;}
.hero .badge i {display:inline-block; width:7px; height:7px; border-radius:50%; background:#F59E0B; margin-right:8px; animation:pulse 2.4s infinite;}
@keyframes pulse {50% {opacity:.3; box-shadow:0 0 12px 3px #F59E0B;}}
.btn {position:relative; overflow:hidden; transition:transform .3s, box-shadow .3s;}
.btn:hover {transform:translateY(-2px);}
.btn.or {background:linear-gradient(135deg,#FBBF24,#D97706); box-shadow:0 8px 28px rgba(245,158,11,.35);}
.btn.or::after {content:""; position:absolute; top:0; left:-70%; width:40%; height:100%; transform:skewX(-20deg); background:rgba(255,255,255,.55); transition:left .6s;}
.btn.or:hover::after {left:130%;}
.btn.ghost {background:rgba(255,255,255,.06); border-color:rgba(255,255,255,.25); backdrop-filter:blur(8px);}
.stage {perspective:1200px; position:relative;}
.stage::before {content:""; position:absolute; inset:18px -10px -14px 22px; border-radius:18px; background:rgba(255,255,255,.08); transform:rotate(4deg);}
.doc {position:relative; background:#FFF; border-radius:18px; padding:20px; transform:rotateY(-9deg) rotateX(4deg); box-shadow:0 40px 70px -20px rgba(0,0,0,.6); transition:transform .5s cubic-bezier(.16,1,.3,1);}
.doc:hover {transform:none;}
.doc small {display:block; color:#64748B; font-size:.7rem;}
.doc b {color:#0B132B;}
.doc svg {width:100%; height:auto; display:block;}
.duo {display:grid; grid-template-columns:1fr 1fr; gap:10px; align-items:center; text-align:center;}
.mc {background:#ECFDF5; color:#047857; border-radius:10px; padding:12px 8px; font-weight:700; font-size:.82rem;}
.line3 {display:grid; grid-template-columns:repeat(3,1fr); gap:18px; position:relative; margin-bottom:28px;}
.line3::before {content:""; position:absolute; top:23px; left:16%; right:16%; height:2px; background:linear-gradient(90deg,#D97706,#F59E0B,#D97706);}
.line3 div {text-align:center; position:relative;}
.line3 b {display:inline-flex; width:48px; height:48px; border-radius:50%; align-items:center; justify-content:center; background:#070D1F; color:#F59E0B; box-shadow:0 0 0 6px #FAF9F6;}
.line3 h3 {font-size:1.02rem; margin:12px 0 4px; padding:0;}
.line3 p {color:#64748B; font-size:.9rem;}
.checks li {display:flex; gap:9px;}
.checks li::before, .best .checks li::before {content:""; flex:0 0 16px; height:16px; margin:2px 0 0; background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23059669' stroke-width='3'%3E%3Cpath d='M20 6 9 17l-5-5'/%3E%3C/svg%3E") center/contain no-repeat;}
.card.best {border:2px solid transparent; background:linear-gradient(#FFF,#FFF) padding-box, linear-gradient(135deg,#FBBF24,#D97706,#92400E) border-box; transform:translateY(-12px);}
.card.best:hover {transform:translateY(-18px);}
.best .tag {align-self:stretch; text-align:center; text-transform:uppercase; letter-spacing:.06em; background:#D97706; color:#FFF;}
.founder {display:grid; grid-template-columns:auto 1fr; gap:36px; align-items:start;}
.mono {width:150px; height:180px; display:flex; align-items:center; justify-content:center; border:1px solid #D97706; border-radius:80px 80px 14px 14px; color:#F59E0B; font:600 2.5rem 'Playfair Display',serif;}
.founder blockquote {margin:18px 0 0; padding:6px 0 6px 20px; border-left:2px solid #D97706; color:#FFF; font:600 1.2rem/1.6 'Playfair Display',serif;}
.sec, .sec[id] {scroll-margin-top:140px;}
@media (max-width:768px) {
 .status {display:none;}
 .stTabs [role="tablist"] {position:static; border-radius:18px;}
 .cols, .founder, .line3 {grid-template-columns:1fr;}
 .line3::before {display:none;}
 .doc {transform:none;}
 .card.best, .card.best:hover {transform:none;}
}
@media (prefers-reduced-motion:reduce) {* {animation:none !important; transition:none !important;}}
.st-key-exemple_hero button, .st-key-exemple_livrables button {background:linear-gradient(135deg,#FFF7E6,#FDE9B8); border:1px solid #D97706;}
.st-key-exemple_hero button p, .st-key-exemple_livrables button p {color:#070D1F;}
</style>
""", unsafe_allow_html=True)

def bloc(code_html):
    """Affiche du HTML sans que Markdown prenne l'indentation pour du code."""
    st.markdown(" ".join(l.strip() for l in code_html.splitlines()), unsafe_allow_html=True)

def bouton_exemple(cle):
    if os.path.exists("exemple_dossier_matrixplan.pdf"):
        with open("exemple_dossier_matrixplan.pdf", "rb") as f:
            st.download_button("Télécharger un Exemple Réel de Dossier Bancaire (PDF)", f.read(), "Exemple_Dossier_Bancaire_MatrixPlan_Express.pdf", "application/pdf", key=cle, use_container_width=True)

def afficher_tarifs(avec_boutons=True):
    packs = [
        ("Pack Essentiel", "ESS", "15 000 F CFA", False, ["Synthèse et diagnostic financier téléchargeable", "Indicateurs VAN et DSCR", "Probabilité de survie (Monte Carlo)"]),
        ("Pack Financement", "FIN", "35 000 F CFA", True, ["Synthèse et diagnostic financier", "Dossier Bancaire PDF 25 rubriques", "Pitch Deck 10 slides", "Modèle Excel dynamique"]),
        ("Pack Premium", "PRE", "75 000 F CFA", False, ["Tout le Pack Financement", "Coach IA Comité de Crédit", "Adaptation DER/FONGIP sur demande"]),
    ]
    liens = {"ESS": LIEN_PAY_ESS, "FIN": LIEN_PAY_FIN, "PRE": LIEN_PAY_PRE}
    cartes = ""
    for nom, code, prix, phare, atouts in packs:
        tag = '<span class="tag">Choix des entrepreneurs</span>' if phare else ""
        liste = "".join(f"<li>{x}</li>" for x in atouts)
        classe_btn = "btn or" if phare else "btn line"
        bouton = f'<a class="{classe_btn}" href="{html.escape(liens[code])}" target="_blank">Payer par Wave / Orange Money / Carte</a>' if avec_boutons else ""
        cartes += f'<div class="card {"best" if phare else ""}">{tag}<h3>{nom}</h3><div class="price">{prix}</div><p>Code d\'accès {code}-</p><ul class="checks">{liste}</ul>{bouton}</div>'
    bloc(f'<div class="grid">{cartes}</div>')
    bloc('<p class="note">Un souci de paiement ou de code ? <a href="https://wa.me/221784633593" target="_blank">Assistance WhatsApp : +221 78 463 35 93</a></p>')

# --- IDENTITÉ OFFICIELLE GOOGLE & DONNÉES STRUCTURÉES (SCHEMA.ORG) ---
st.markdown("""
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Person",
      "@id": "https://matrixplan-express.com",
      "name": "Mami Awa Diop",
      "jobTitle": "Chercheuse en Physique & Fondatrice de MatrixPlan Express",
      "description": "Mami Awa Diop est chercheuse en physique et fondatrice de MatrixPlan Express, plateforme FinTech RaaS d'ingénierie financière quantitative basée à Dakar, Sénégal.",
      "nationality": "Sénégalaise",
      "address": {
        "@type": "PostalAddress",
        "addressLocality": "Dakar",
        "addressCountry": "SN"
      },
      "knowsAbout": ["Physique", "Modélisation stochastique", "Ingénierie financière", "SYSCOHADA", "IFRS", "US GAAP"]
    },
    {
      "@type": "SoftwareApplication",
      "name": "MatrixPlan Express",
      "url": "https://matrixplan-express.com",
      "applicationCategory": "FinanceApplication",
      "operatingSystem": "Web",
      "creator": {
        "@id": "https://matrixplan-express.com"
      },
      "founder": {
        "@id": "https://matrixplan-express.com"
      },
      "description": "MatrixPlan Express est une plateforme FinTech RaaS d'ingénierie financière quantitative créée par Mami Awa Diop (chercheuse en physique à Dakar, Sénégal), générant des dossiers bancaires SYSCOHADA/IFRS/US GAAP, pitch decks et modèles Excel."
    }
  ]
}
</script>
""", unsafe_allow_html=True)


def protect_img(img, p):
    w, h = img.size
    wm = img.resize((int(w*0.22), int(h*0.22))).resize((w, h)).filter(ImageFilter.GaussianBlur(radius=9 if p==0 else 15)).convert("RGBA")
    lyr = Image.new("RGBA", wm.size, (255,255,255,0))
    d = ImageDraw.Draw(lyr)
    for y in range(100, h, 280):
        for x in range(40, w, 380):
            d.text((x, y), "APERCU PROTEGE - VERROUILLE", fill=(220,38,38,200))
    d.rectangle([w*0.12, h*0.43, w*0.88, h*0.57], fill=(15,23,42,240), outline=(59,130,246,255), width=4)
    d.text((w*0.18, h*0.48), f"PAGE {p+1} VERROUILLEE - PACK FINANCEMENT 35 000 F CFA POUR DEBLOQUER", fill=(255,255,255,255))
    return Image.alpha_composite(wm, lyr).convert("RGB")

# --- CODES D'ACCÈS SIGNÉS ET FICHIERS ISOLÉS PAR SESSION ---
PACKS = {"ESS": "Pack Essentiel", "FIN": "Pack Financement", "PRE": "Pack Premium"}
SORTIES = ("document.pdf", "pitch_deck.pdf", "modele_financier.xlsx")

def lire_secret(nom):
    """Lit une variable d'environnement, sinon st.secrets."""
    if os.environ.get(nom):
        return os.environ[nom]
    try:
        return str(st.secrets.get(nom, ""))
    except Exception:
        return ""

def signer(base):
    return hmac.new(lire_secret("CODE_SECRET").encode(), base.encode(), hashlib.sha256).hexdigest()[:10].upper()

def creer_code(pack):
    base = f"{pack}-{secrets.token_hex(3).upper()}"
    return f"{base}-{signer(base)}"

def verifier_code(code):
    """Retourne ESS, FIN ou PRE si le code est authentique, sinon None."""
    morceaux = code.strip().upper().split("-")
    if not lire_secret("CODE_SECRET") or len(morceaux) != 3 or morceaux[0] not in PACKS:
        return None
    attendu = signer(f"{morceaux[0]}-{morceaux[1]}")
    return morceaux[0] if hmac.compare_digest(attendu.encode(), morceaux[2].encode()) else None

@st.cache_resource
def verrou_generation():
    # Un seul verrou pour tous les clients : moteur écrit toujours les mêmes noms de fichiers.
    return threading.Lock()

def dossier_session():
    dossier = st.session_state.get("dossier_tmp")
    if not dossier or not os.path.isdir(dossier):
        dossier = st.session_state["dossier_tmp"] = tempfile.mkdtemp(prefix="mpx_")
    os.utime(dossier)
    return dossier

def chemin(nom):
    return os.path.join(dossier_session(), nom)

def vider_sorties():
    for nom in SORTIES:
        if os.path.exists(nom):
            os.remove(nom)

def ranger_sorties():
    for nom in SORTIES:
        if os.path.exists(chemin(nom)):
            os.remove(chemin(nom))
        if os.path.exists(nom):
            shutil.move(nom, chemin(nom))
    return os.path.exists(chemin("document.pdf"))

def purger_anciens_dossiers(heures=12):
    for dossier in glob.glob(os.path.join(tempfile.gettempdir(), "mpx_*")):
        try:
            if time.time() - os.path.getmtime(dossier) > heures * 3600:
                shutil.rmtree(dossier, ignore_errors=True)
        except OSError:
            pass

def chiffres_cles():
    etat = st.session_state
    f = compute_model(etat["inv"], etat["prof"], etat.get("choc_ca", 0.0), etat.get("choc_cout", 0.0))
    return f, [("Chiffre d'affaires An 1", fmt(f["ca"][0])), ("Résultat net An 1", fmt(f["rn"][0])),
               ("VAN (10 %)", fmt(f["van"])), ("DSCR", f"{f['dscr']:.2f}x"),
               ("Survie stochastique", f"{f['proba']:.1f} %")]

def synthese_projet():
    etat = st.session_state
    f, chiffres = chiffres_cles()
    infos = [("Entreprise", etat["nom"]), ("Implantation", etat["lieu"]), ("Secteur", etat["sec"]),
             ("Financement sollicité", f"{etat['inv']} {etat['dev']}"), ("Référentiel", etat["norme"]),
             ("Atouts", etat["desc"])]
    lignes = "".join(f"<tr><th align='left'>{html.escape(str(k))}</th><td>{html.escape(str(v))}</td></tr>" for k, v in infos + chiffres)
    return (f"<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'><title>Synthèse</title></head>"
            f"<body style='font-family:sans-serif;max-width:720px;margin:40px auto;color:#0B132B'>"
            f"<h1>{html.escape(etat['titre'])}</h1><h2>Synthèse et diagnostic financier</h2>"
            f"<table cellpadding='8'>{lignes}</table><p>{f['opt_msg']}</p></body></html>")

bloc("""
<div class="top"><div class="brand"><svg width="38" height="38" viewBox="0 0 40 40" fill="none" aria-label="MP">
<path d="M20 1 37 10.5v19L20 39 3 29.5v-19Z" fill="#070D1F" stroke="#D97706" stroke-width="1.5"/>
<path d="M9 27V14l5 7 5-7v13M23 27V14h4.5a4 4 0 0 1 0 8H23" stroke="#F59E0B" stroke-width="2" stroke-linejoin="round"/></svg>MatrixPlan Express</div>
<div class="status">SYSCOHADA • IFRS • UEMOA</div></div>
""")

if "nom" not in st.session_state:
    st.session_state.update({"nom": "Groupe Atlantique Invest", "lieu": "Dakar, Sénégal", "titre": "Unité Industrielle & Logistique Intégrée", "sec": "Agro-industrie, Tech, Commerce, Transport, BTP", "desc": "Équipements modernes et contrats B2B sécurisés.", "inv": 15000000, "prof": "Réaliste", "lang": "Français", "dev": "F CFA (XOF - UEMOA)", "norme": "SYSCOHADA Révisé", "style": "2. Executive Moderne (Bandeau Latéral & Cartes)", "hex1": "#1D4ED8", "hex2": "#0F172A"})

tab_home, tab_param, tab_simu, tab_dossier = st.tabs(["Accueil & Présentation", "1. Paramètres du Projet", "2. Simulateur & Risques", "3. Dossier Bancaire & Coach IA"])

with tab_home:
    # 1. Hero
    bloc("""
    <div class="hero"><div class="cols"><div>
    <span class="badge"><i></i>Studio d'Ingénierie Financière • SYSCOHADA & IFRS</span>
    <h1>Votre projet mérite un dossier à la hauteur de <em>votre ambition.</em></h1>
    <p>Chiffrez votre activité, éprouvez-la face aux imprévus et présentez-vous devant votre banquier avec des documents structurés et des réponses préparées.</p>
    <div class="acts"><a class="btn or" href="#simuler" target="_self">Tester mon investissement</a><a class="btn ghost" href="#tarifs" target="_self">Voir les tarifs</a></div></div>
    <div class="stage"><div class="doc">
    <small>MatrixPlan Express • Exemple illustratif</small><b>Dossier Bancaire : trésorerie prévisionnelle</b>
    <svg viewBox="0 0 300 110"><path d="M0 30H300M0 60H300M0 90H300" stroke="#E2E8F0"/>
    <path d="M4 96C40 90 60 98 92 78S150 70 180 52 245 42 296 10V110H4Z" fill="#FEF3C7"/>
    <path d="M4 96C40 90 60 98 92 78S150 70 180 52 245 42 296 10" fill="none" stroke="#D97706" stroke-width="3"/><circle cx="296" cy="10" r="4" fill="#070D1F"/></svg>
    <div class="duo"><div><svg viewBox="0 0 120 70"><path d="M10 62a50 50 0 0 1 100 0" fill="none" stroke="#E2E8F0" stroke-width="10"/>
    <path d="M10 62a50 50 0 0 1 91-29" fill="none" stroke="#059669" stroke-width="10"/>
    <text x="60" y="60" text-anchor="middle" font-size="18" font-weight="700" fill="#0B132B">2.51x</text></svg><small>DSCR</small></div>
    <div class="mc">Validé Monte Carlo<br>96.4%</div></div>
    </div></div></div>
    <div class="stats"><div><b>25</b>Rubriques bancaires</div><div><b>3 normes</b>SYSCOHADA, IFRS, US GAAP</div><div><b>1 000</b>Scénarios Monte Carlo</div><div><b>Coach IA</b>Comité de crédit (Premium)</div></div></div>
    """)

    bouton_exemple("exemple_hero")

    # 2. Institutions cibles
    bloc("""
    <div class="sec"><h2>Pensé pour vos interlocuteurs financiers</h2><p>Un même socle chiffré pour préparer vos demandes de financement.</p></div>
    <div class="badges"><span>Banques commerciales UEMOA</span><span>SFD et microfinances</span><span>DER/FJ</span><span>FONGIP</span><span>ADEPME</span><span>Investisseurs privés</span></div>
    <p class="note">MatrixPlan Express n'est ni partenaire ni agréé par ces organismes. Vérifiez auprès de chacun la liste des pièces exigées.</p>
    """)

    # 3. Comparatif
    lignes = "".join(f"<tr><th>{c}</th><td>{x}</td><td>{y}</td></tr>" for c, x, y in [
        ("Délai", "Environ 3 semaines", "Environ 60 secondes après saisie"),
        ("Coût", "Environ 300 000 F CFA", "15 000 à 75 000 F CFA"),
        ("Maîtrise des chiffres", "Un PDF reçu, à déchiffrer seul", "Simulateur, et Coach IA en Premium"),
        ("Rigueur quantitative", "Variable selon le prestataire", "VAN, DSCR, Monte Carlo et sensibilité"),
    ])
    bloc(f'<div class="sec"><h2>Avant, après</h2><p>Ce qui change par rapport à un cabinet classique.</p></div><div class="tableau"><table><thead><tr><th>Critère</th><th>Cabinet classique</th><th>MatrixPlan Express</th></tr></thead><tbody>{lignes}</tbody></table></div><p class="note">Ordres de grandeur indicatifs : les délais et honoraires varient selon les cabinets et les projets.</p>')

    # 4. Livrables, simulateur et 25 rubriques
    bloc("""
    <div class="sec" id="simuler"><h2>Vos trois livrables</h2><p>Voyez ce que vous obtenez, puis testez un montant d'investissement.</p></div>
    <div class="grid">
    <div class="card"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h6"/></svg><h3>Dossier Bancaire PDF</h3><p>25 rubriques, de la synthèse exécutive à la conclusion pour le comité de crédit.</p></div>
    <div class="card"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h20M4 3v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V3M8 21l4-5 4 5M9 11V9M12 11V7M15 11v-3"/></svg><h3>Pitch Deck 10 slides</h3><p>Problème, solution, marché TAM/SAM/SOM et feuille de route pour vos investisseurs.</p></div>
    <div class="card"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 9v12M15 9v12"/></svg><h3>Modèle Excel dynamique</h3><p>Tableaux financiers sur 3 ans avec formules automatiques pour les analystes.</p></div>
    </div>
    """)
    bouton_exemple("exemple_livrables")
    st.markdown("### Aperçu Instantané : Simulez votre Projet en 1 Clic")
    demo_inv = st.slider("Montant de l'investissement envisagé :", min_value=2000000, max_value=250000000, value=25000000, step=1000000, format="%d")
    demo_fin = compute_model(demo_inv, "Réaliste")
    ca_d, _, _ = demo_fin["ca"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Chiffre d'Affaires An 1", fmt(ca_d))
    k2.metric("VAN Actualisée (10%)", fmt(demo_fin["van"]))
    k3.metric("Couverture Dette (DSCR)", f"{demo_fin['dscr']:.2f}x")
    k4.metric("Survie Stochastique", f"{demo_fin['proba']:.1f} %")

    rubriques = {
        "Stratégie & Marché": ["Page de garde et promoteur", "Synthèse exécutive et thèse d'investissement", "Indicateurs clés du projet", "Étude de marché et positionnement", "Analyse PESTEL", "Matrice SWOT", "Offre et valeur ajoutée", "Politique tarifaire et marges"],
        "Opérations & Cadre OHADA": ["Distribution et canaux B2B/B2C", "Calendrier de déploiement T1 à T4", "Cadre légal et réglementaire", "Référentiel comptable", "Plan de financement initial", "Besoin en fonds de roulement", "Apport propre et concours bancaire", "Signature de la direction et date"],
        "Ingénierie Financière & Comité de Crédit": ["Compte de résultat sur 3 ans", "Marge brute et EBE", "Capacité d'autofinancement", "Amortissement de l'emprunt", "Trésorerie mensuelle cumulée", "Simulation Monte Carlo", "Analyse de sensibilité (tornade)", "Point mort", "Risques et conclusion pour le comité"],
    }
    icones = ['<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>', '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v18M5 7h14M5 7l-3 7a3 3 0 0 0 6 0zM19 7l-3 7a3 3 0 0 0 6 0zM7 21h10"/></svg>', '<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18M7 15l4-5 3 3 5-7"/></svg>']
    colonnes = "".join(f'<div class="card">{ico}<h3>{t}</h3><ul class="checks">' + "".join(f"<li>{x}</li>" for x in l) + "</ul></div>" for ico, (t, l) in zip(icones, rubriques.items()))
    bloc(f'<div class="sec"><h2>Les 25 rubriques couvertes</h2></div><div class="grid">{colonnes}</div>')

    # 5. Coach IA
    questions = "".join(f'<div class="card"><h3>{t}</h3><p>{d}</p></div>' for t, d in [
        ("« Combien devez-vous vendre pour ne pas perdre d'argent ? »", "Apprenez à traduire votre point mort en unités à partir de vos prix et de vos coûts."),
        ("« Qui finance le décalage entre vos achats et vos encaissements ? »", "Préparez votre BFR selon les délais de paiement de vos clients et fournisseurs locaux."),
        ("« Pouvez-vous rembourser si les ventes baissent, et avec quelles garanties ? »", "Expliquez votre DSCR et les sûretés que vous pouvez proposer."),
    ])
    bloc(f'<div class="sec"><h2>Le Coach IA Comité de Crédit</h2><p>Entraînez-vous aux questions difficiles avant le rendez-vous. Inclus dans le Pack Premium, il reçoit les informations de votre projet et vos indicateurs calculés ; précisez-lui vos prix, coûts unitaires et délais pour aller plus loin.</p></div><div class="grid">{questions}</div>')

    # 6. Méthode et tarifs
    bloc("""
    <div class="sec"><h2>Comment ça marche en 3 étapes</h2></div>
    <div class="line3">
    <div><b>1</b><h3>Paramétrage en 60 s</h3><p>Entreprise, secteur, financement, devise et référentiel.</p></div>
    <div><b>2</b><h3>Calcul stochastique et LaTeX</h3><p>Testez les risques, puis générez votre dossier et son aperçu protégé.</p></div>
    <div><b>3</b><h3>Soutenance avec le Coach IA</h3><p>Réglez en ligne par Wave, Orange Money ou carte : votre code ESS-, FIN- ou PRE- est envoyé automatiquement par e-mail. Saisissez-le à l'onglet 3, puis entraînez-vous (Pack Premium).</p></div>
    </div>
    <div class="sec" id="tarifs"><h2>Tarifs transparents</h2><p>Choisissez selon ce que vous devez présenter.</p></div>
    """)
    afficher_tarifs()

    # 7. Fondatrice et méthodologie
    bloc("""
    <div class="sec"><h2>La rigueur scientifique derrière les chiffres</h2></div>
    <div class="founder"><div class="mono">MAD</div><div><h3>Mami Awa Diop</h3><div class="role">Fondatrice • Chercheuse en Physique & Ingénierie Quantitative, Dakar</div>
    <p>MatrixPlan Express applique à votre projet une démarche issue des sciences quantitatives : poser des hypothèses, les soumettre à des variations et mesurer la dispersion des résultats.</p>
    <p>VAN, DSCR, simulation Monte Carlo et analyse de sensibilité éclairent la décision. Ce sont des projections fondées sur des hypothèses, et non des garanties.</p>
    <blockquote>« Un chiffre seul rassure à tort. Un projet convainc quand il montre comment il se comporte lorsque les hypothèses bougent. »</blockquote></div></div>
    """)

    # 8. FAQ et pied de page
    bloc('<div class="sec"><h2>Questions fréquentes</h2></div>')
    for question, reponse in [
        ("Puis-je voir mon dossier avant de payer ?", "Oui. Après la génération, un aperçu protégé du dossier s'affiche à l'onglet 3."),
        ("Comment régler et recevoir mon code ?", "Cliquez sur le bouton de paiement de votre pack et réglez par Wave, Orange Money ou carte. Votre code ESS-, FIN- ou PRE- vous est envoyé automatiquement par e-mail et reste accessible dans votre espace client Chariow. En cas de besoin, l'assistance WhatsApp est au +221 78 463 35 93."),
        ("Quels référentiels comptables sont proposés ?", "SYSCOHADA Révisé, IFRS International et US GAAP."),
        ("Le dossier garantit-il l'obtention du crédit ?", "Non. Il vous aide à présenter et à défendre votre projet ; la décision appartient au financeur."),
        ("Que se passe-t-il si je recharge la page ?", "La saisie de la session est perdue. Ressaisissez votre projet et relancez la génération avant d'entrer votre code."),
        ("Mes informations restent-elles confidentielles ?", "Vos fichiers sont créés dans un dossier temporaire propre à votre session. Avec le Coach IA, les informations du projet et vos questions sont transmises au service Gemini de Google."),
    ]:
        with st.expander(question):
            st.write(reponse)
    bloc("""
    <div class="foot">
    <div><b>MatrixPlan Express</b>Studio d'ingénierie financière<br>Dakar, Sénégal</div>
    <div><b>Contact</b><a href="https://wa.me/221784633593" target="_blank">WhatsApp : +221 78 463 35 93</a><br>matrixplan-express.com</div>
    <div><b>Confidentialité</b>Fichiers temporaires par session, nettoyés périodiquement. Les paiements sont traités par Chariow ; les codes créés à la main sont consignés par l'administration. Le Coach IA utilise Google Gemini.</div>
    </div>
    """)

with tab_param:
    st.subheader("⚙️ Configuration & Charte Graphique ")
    col1, col2 = st.columns(2)
    with col1:
        st.selectbox("Style Éditorial du Rapport", ("1. Banque d'Affaires Classique (Goldman / Lazard)", "2. Executive Moderne (Bandeau Latéral & Cartes)", "3. Cabinet d'Audit Stratégique (Big Four)", "4. Tech & Venture Capital (Pitch Investor)"), key="style")
        ca, cb = st.columns(2)
        ca.color_picker("Couleur Principale", key="hex1")
        cb.color_picker("Couleur Secondaire", key="hex2")
        l1, l2 = st.columns(2)
        l1.selectbox("Langue", ("Français", "English", "Español", "Português", "Deutsch", "Italiano", "Nederlands"), key="lang")
        l2.selectbox("Devise", ("F CFA (XOF - UEMOA)", "F CFA (XAF - CEMAC)", "EUR (€)", "USD ($)", "CAD ($)", "GBP (£)", "MAD (DH)"), key="dev")
        st.selectbox("Référentiel Comptable", ("SYSCOHADA Révisé", "IFRS International", "US GAAP"), key="norme")
    with col2:
        st.text_input("Nom de votre Entreprise", key="nom")
        st.text_input("Ville & Pays", key="lieu")
        st.text_input("Intitulé du Projet", key="titre")
        st.text_input("Secteur d'Activité", key="sec")
        st.text_area("Atouts & Proposition de Valeur", height=80, key="desc")
        st.number_input("Financement Sollicité", min_value=100000, step=500000, key="inv")
        st.selectbox("Scénario", ("Réaliste", "Prudent", "Ambitieux"), key="prof")

with tab_simu:
    st.subheader("📈 Simulateur Interactif & Courbes Dynamiques en Temps Réel")
    s1, s2, s3 = st.columns(3)
    choc_ca = s1.slider("Choc Chiffre d'Affaires (%)", -30, 30, 0, 5)
    choc_cout = s2.slider("Variation Coûts Directs (%)", -20, 30, 0, 5)
    taux_emp = s3.slider("Taux Bancaire (%)", 4.0, 16.0, 9.0, 0.5) / 100.0
    st.session_state["choc_ca"], st.session_state["choc_cout"] = choc_ca, choc_cout

    fin = compute_model(st.session_state["inv"], st.session_state["prof"], choc_ca, choc_cout, taux_emp)
    rn1, _, _ = fin["rn"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Résultat Net An 1", fmt(rn1))
    m2.metric("VAN (10%)", fmt(fin["van"]))
    m3.metric("Survie Stochastique", f"{fin['proba']:.1f} %")
    m4.metric("Ratio DSCR", f"{fin['dscr']:.2f}x")
    st.html(f'<div class="opt-alert"><b>🧠 Verdict du Solveur Quantitatif :</b> {fin["opt_msg"]}</div>')

    g1, g2 = st.columns(2)
    with g1:
        mois = ['Jan','Fév','Mar','Avr','Mai','Juin','Juil','Aoû','Sep','Oct','Nov','Déc']
        fig_tr = go.Figure(go.Scatter(x=mois, y=fin["treso"], mode='lines+markers', fill='tozeroy', line=dict(color='#D97706', width=3)))
        fig_tr.update_layout(title="Trésorerie Cumulée (12 Mois — Live)", template="plotly_white", height=340)
        st.plotly_chart(fig_tr, use_container_width=True)
    with g2:
        fig_mc = go.Figure(go.Histogram(x=fin["sim"], nbinsx=28, marker_color='#0B132B'))
        fig_mc.add_vline(x=0, line_dash="dash", line_color="red")
        fig_mc.update_layout(title="Distribution Stochastique (1 000 Scénarios — Live)", template="plotly_white", height=340)
        st.plotly_chart(fig_mc, use_container_width=True)

with tab_dossier:
    st.subheader("🚀 Génération & Téléchargement du Pack Complet ")
    if st.button("✨ GÉNÉRER MON PACK COMPLET (DOSSIER + PITCH DECK 10 SLIDES + EXCEL)", use_container_width=True):
        with st.spinner("Compilation LaTeX haute définition et génération du Pitch Deck & Excel..."):
            st.session_state["ok"] = False
            purger_anciens_dossiers()
            with verrou_generation():
                vider_sorties()
                try:
                    if build_all(st.session_state["lang"], st.session_state["titre"], st.session_state["nom"], st.session_state["lieu"], st.session_state["sec"], st.session_state["norme"], st.session_state["desc"], st.session_state["inv"], st.session_state["dev"], st.session_state["prof"], st.session_state["hex1"], st.session_state["hex2"], st.session_state["style"], st.session_state.get("choc_ca", 0.0), st.session_state.get("choc_cout", 0.0)):
                        st.session_state["ok"] = ranger_sorties()
                finally:
                    vider_sorties()
            if st.session_state["ok"]:
                imgs = convert_from_path(chemin("document.pdf"))
                st.success(f"✅ Dossier généré ({len(imgs)} pages). Voici l'aperçu protégé.")
                for i, im in enumerate(imgs):
                    st.image(protect_img(im, i), use_container_width=True)
            else:
                st.error("❌ Erreur lors de la génération.")

    if st.session_state.get("ok"):
        with st.expander("💳 Choisissez votre Pack & Obtenez votre Code Unique en 1 minute", expanded=True):
            st.markdown("""
            **Étape 1 :** payez en ligne le pack choisi par Wave, Orange Money ou carte (le paiement s'ouvre dans un nouvel onglet).

            **Étape 2 :** recevez automatiquement par e-mail votre code `ESS-`, `FIN-` ou `PRE-`.

            **Étape 3 :** revenez sur cette page et saisissez-le ci-dessous. Si la page a été rechargée, relancez d'abord la génération.
            """)
            afficher_tarifs()

        code = st.text_input("Entrez votre Code Unique :", type="password")
        pack = verifier_code(code)
        if pack and not os.path.exists(chemin("document.pdf")):
            st.warning("Vos fichiers ont expiré. Relancez la génération.")
        elif pack:
            st.success(f"Accès activé : {PACKS[pack]}")
            base_nom = st.session_state["nom"].replace(" ", "_")
            st.download_button("🧭 Synthèse et diagnostic financier (HTML)", synthese_projet(), f"Synthese_{base_nom}.html", "text/html")
            if pack in ("FIN", "PRE"):
                b1, b2, b3 = st.columns(3)
                fichiers = [
                    (b1, "document.pdf", "📄 1. Dossier Bancaire (PDF)", f"BP_{base_nom}.pdf", "application/pdf"),
                    (b2, "pitch_deck.pdf", "📽️ 2. Pitch Deck 10 Slides (PDF)", f"PitchDeck_{base_nom}.pdf", "application/pdf"),
                    (b3, "modele_financier.xlsx", "📊 3. Modèle Excel (.xlsx)", f"Modele_{base_nom}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
                ]
                for colonne, source, libelle, nom_final, mime in fichiers:
                    if os.path.exists(chemin(source)):
                        with open(chemin(source), "rb") as f:
                            colonne.download_button(libelle, f.read(), nom_final, mime)
            else:
                st.info("Le Dossier Bancaire, le Pitch Deck et le modèle Excel sont inclus dès le Pack Financement.")
            if pack == "PRE":
                st.link_button("🤝 Demander mon adaptation DER/FONGIP sur WhatsApp", "https://wa.me/221784633593", use_container_width=True)
                st.markdown("---")
                st.subheader("🎓 Coach IA — Préparation Comité de Crédit & Banquier")
                st.info("Posez vos questions pour maîtriser vos chiffres (VAN, TRI, DSCR, seuil de rentabilité) et vous entraîner aux questions difficiles du banquier.")

                c_q1, c_q2, c_q3 = st.columns(3)
                q_rapide = None
                if c_q1.button("💡 Expliquer mes chiffres", use_container_width=True):
                    q_rapide = "Explique-moi simplement les chiffres clés de mon projet (VAN, TRI, DSCR, point mort) comme si je devais les présenter à mon banquier en 2 minutes."
                if c_q2.button("🏦 Questions du banquier", use_container_width=True):
                    q_rapide = "Quelles sont les 5 questions pièges qu'un comité de crédit au Sénégal / UEMOA va me poser sur ce projet, et comment y répondre avec assurance ?"
                if c_q3.button("⚠️ Points faibles à corriger", use_container_width=True):
                    q_rapide = "Analyse les risques de ce projet (BFR, trésorerie, saisonnalité, garantie) et dis-moi comment rassurer le banquier."

                if "coach_messages" not in st.session_state:
                    st.session_state["coach_messages"] = []

                fil = st.container()
                for msg in st.session_state["coach_messages"]:
                    with fil.chat_message(msg["role"]):
                        st.markdown(msg["content"])

                question_user = st.chat_input("Posez une question à votre Coach Financier IA sur votre projet...")
                prompt_actif = q_rapide or question_user

                if prompt_actif:
                    st.session_state["coach_messages"].append({"role": "user", "content": prompt_actif})
                    with fil.chat_message("user"):
                        st.markdown(prompt_actif)

                    with fil.chat_message("assistant"):
                        with st.spinner("Analyse de votre dossier par le Coach Financier IA..."):
                            try:
                                from google import genai
                                client_ia = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
                                chiffres = "; ".join(f"{n} : {v}" for n, v in chiffres_cles()[1])
                                contexte_projet = (
                                    f"Tu es un expert senior en financement de PME et comités de crédit en Afrique francophone (zone SYSCOHADA / UEMOA). "
                                    f"Aide le porteur du projet '{st.session_state.get('titre', 'Projet')}' (Entreprise : {st.session_state.get('nom', 'Entreprise')}, "
                                    f"Secteur : {st.session_state.get('sec', '')}, Financement sollicité : {st.session_state.get('inv', '')} {st.session_state.get('dev', '')}, "
                                    f"Atouts : {st.session_state.get('desc', '')}) à comprendre ses chiffres et convaincre son banquier. "
                                    f"Chiffres calculés : {chiffres}. N'invente aucun chiffre absent de cette liste. "
                                    f"Réponds de façon claire, concrète, bienveillante et chiffrée.\n\nQuestion du porteur : {prompt_actif}"
                                )
                                rep = client_ia.models.generate_content(
                                    model="gemini-3.5-flash-lite",

                                    contents=contexte_projet
                                )
                                reponse_texte = rep.text
                            except Exception as err_ia:
                                reponse_texte = f"Le Coach IA est temporairement indisponible ({err_ia})."
                            st.markdown(reponse_texte)
                            st.session_state["coach_messages"].append({"role": "assistant", "content": reponse_texte})
            else:
                st.info("Le Coach IA Comité de Crédit est réservé au Pack Premium.")
        elif code and not lire_secret("CODE_SECRET"):
            st.error("La validation des codes est momentanément indisponible. Contactez-nous sur WhatsApp.")
        elif code:
            st.warning("⚠️ Code invalide.")

st.divider()
with st.expander("Espace administration"):
    mdp_admin = lire_secret("ADMIN_PASSWORD")
    if not mdp_admin or not lire_secret("CODE_SECRET"):
        st.caption("Administration inactive : configurez ADMIN_PASSWORD et CODE_SECRET sur le serveur.")
    elif secrets.compare_digest(st.text_input("Mot de passe Administrateur :", type="password").encode(), mdp_admin.encode()):
        st.success("✅ Espace Administration Déverrouillé")
        pack_admin = st.selectbox("Pack payé", list(PACKS), format_func=lambda c: f"{PACKS[c]} ({c}-)")
        cli = st.text_input("Nom du client payé :", "Client")
        if st.button("🎟️ Créer un Code Unique"):
            nc = creer_code(pack_admin)
            with open("clients_payes.csv", "a", newline="") as f:
                csv.writer(f).writerow([cli, nc, PACKS[pack_admin]])
            st.code(nc)

        st.markdown("**Lot de codes à importer dans Chariow (pack sélectionné ci-dessus)**")
        quantite = st.number_input("Nombre de codes", min_value=1, max_value=500, value=100)
        if st.button("Préparer le lot CSV"):
            lot = "".join(creer_code(pack_admin) + "\n" for _ in range(int(quantite)))
            st.session_state["lot_codes"] = (pack_admin, "license_key\n" + lot)
        if "lot_codes" in st.session_state:
            pack_lot, contenu = st.session_state["lot_codes"]
            st.download_button(f"Télécharger le lot {pack_lot} (CSV)", contenu, f"codes_{pack_lot}.csv", "text/csv")

st.caption("© 2026 **MatrixPlan Express** — Plateforme FinTech RaaS d'Ingénierie Financière créée et éditée par **Mami Awa DIOP** (Financial Advisory, Dakar, Sénégal). Tous droits réservés.")
