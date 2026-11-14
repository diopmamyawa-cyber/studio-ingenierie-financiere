from lang_pack import CODES_AUTO
import streamlit as st, random, csv
from pdf2image import convert_from_path
from PIL import Image, ImageDraw, ImageFilter
from moteur import compute_model, build_all

st.set_page_config(page_title="Studio d'Ingénierie Financière", page_icon="🏛️", layout="wide")
st.html("""<style>.stApp{background-color:#0B0C10;color:#F5F5F5;}label,.stMarkdown p{color:#F5F5F5!important;}div[data-testid='stAlert'] p{color:#0B0C10!important;font-weight:bold!important;}h1,h2,h3{color:#D4AF37!important;}div[data-testid="stMetricValue"]{color:#D4AF37!important;}div.stButton>button:first-child{background-color:#D4AF37!important;color:#0B0C10!important;font-weight:bold!important;}.payment-box{border:2px solid #D4AF37;padding:20px;border-radius:10px;background-color:#12161A;margin-top:15px;}</style>""")

def protect_img(img, p):
    w, h = img.size
    wm = img.resize((int(w*0.22), int(h*0.22))).resize((w, h)).filter(ImageFilter.GaussianBlur(radius=10 if p==0 else 16)).convert("RGBA")
    lyr = Image.new("RGBA", wm.size, (255,255,255,0))
    d = ImageDraw.Draw(lyr)
    for y in range(100, h, 280):
        for x in range(40, w, 380):
            d.text((x, y), "DOCUMENT PROTEGE - APERCU VERROUILLE", fill=(220,38,38,210))
    d.rectangle([w*0.12, h*0.43, w*0.88, h*0.57], fill=(11,12,16,235), outline=(212,175,55,255), width=4)
    msg = f"PAGE {p+1} VERROUILLEE - REGLEZ 15 000 F CFA (78 463 35 93) POUR DEBLOQUER"
    d.text((w*0.20, h*0.48), msg, fill=(212,175,55,255))
    return Image.alpha_composite(wm, lyr).convert("RGB")

if "codes" not in st.session_state:
    st.session_state["codes"] = {c: "Auto" for c in CODES_AUTO}

st.title("🏛️ STUDIO D'INGÉNIERIE FINANCIÈRE & STRATÉGIE")
col1, col2 = st.columns(2)
with col1:
    st.header("🎨 1. Charte Graphique Libre")
    c1, c2 = st.columns(2)
    hex1 = c1.color_picker("Couleur Principale", "#1A5276")
    hex2 = c2.color_picker("Couleur Secondaire", "#1C2833")
    st.header("📋 2. Paramètres du Projet")
    l1, l2 = st.columns(2)
    lang = l1.selectbox("Langue", ("Français", "English", "Español", "Português", "Deutsch", "Italiano", "Nederlands", "العربية (Arabe)"))
    dev = l2.selectbox("Devise", ("F CFA (XOF/XAF)", "EUR (€)", "USD ($)", "CAD ($)", "GBP (£)", "MAD (DH)"))
    norme = st.selectbox("Référentiel", ("SYSCOHADA Révisé", "IFRS International", "US GAAP"))
    nom = st.text_input("Entreprise / Promoteur", "Groupe Atlantique Invest")
    lieu = st.text_input("Ville & Pays", "Dakar, Sénégal")
    titre = st.text_input("Intitulé du Projet", "Unité Industrielle & Logistique Intégrée")
    sec = st.text_input("Secteur d'Activité", "Agro-industrie, Tech, Commerce, Transport, BTP...")
    desc = st.text_area("Atouts & Spécificités", "Équipements modernes et contrats B2B sécurisés.", height=80)
    inv = st.number_input(f"Financement Sollicité ({dev})", min_value=100000, value=15000000, step=500000)
    prof = st.selectbox("Scénario", ("Réaliste", "Prudent", "Ambitieux"))
    fin = compute_model(inv, prof)

with col2:
    st.header("📈 3. Indicateurs Actuariels")
    rn1, _, _ = fin["rn"]
    m1, m2, m3 = st.columns(3)
    m1.metric("Résultat Net An 1", f"{rn1:,.0f} {dev}".replace(",", " "))
    m2.metric("VAN (10%)", f"{fin['van']:,.0f} {dev}".replace(",", " "))
    m3.metric("TRI / Monte Carlo", f"{fin['tri']:.1f}% / {fin['proba']:.0f}%")
    if st.button("👁️ Générer le Dossier Complet (Aperçu Verrouillé)"):
        with st.spinner("Rédaction approfondie et modélisation actuarielle en cours..."):
            if build_all(lang, titre, nom, lieu, sec, norme, desc, inv, dev, prof, hex1, hex2):
                st.session_state["ok"] = True
                imgs = convert_from_path("document.pdf")
                st.success(f"✅ Dossier généré ({len(imgs)} pages denses verrouillées) !")
                for i, im in enumerate(imgs):
                    st.image(protect_img(im, i), use_container_width=True)
            else:
                st.error("❌ Erreur lors de la génération.")
    if st.session_state.get("ok"):
        st.html('<div class="payment-box"><h3>🔓 Débloquer le PDF Officiel</h3><p>Payez en ligne (<b>Wave, Orange Money, Free Money ou Carte Visa/Mastercard</b>) pour recevoir votre <b>Code Unique automatiquement 24h/24</b>, ou réglez <b>15 000 F CFA</b> au <b>78 463 35 93</b>.</p><a href="https://crkokfnl.mychariow.co/prd_bzd47bo6" target="_blank" style="display:inline-block;background:#D4AF37;color:#0B0C10;padding:12px 22px;border-radius:6px;font-weight:bold;text-decoration:none;margin-top:8px;">💳 ACHETER MON CODE D\'ACCÈS (15 000 F CFA / ~24 €)</a></div>')
        code = st.text_input("Code Unique :", type="password")
        if code in st.session_state["codes"]:
            with open("document.pdf", "rb") as f:
                st.download_button("📥 TÉLÉCHARGER LE PDF OFFICIEL", f.read(), f"BP_{nom.replace(' ','_')}.pdf", "application/pdf")
        elif code:
            st.warning("⚠️ Code invalide.")

st.write("---")
if st.checkbox("🔐 Administration"):
    if st.text_input("Mot de passe :", type="password") == "ADMIN7846":
        st.success("✅ Espace Administration Déverrouillé")
        codes_txt = "\n".join(sorted(CODES_AUTO))
        st.download_button("📥 Télécharger mes 50 Codes Automatiques (.txt)", codes_txt, "50_codes_automatiques.txt", "text/plain")
        cli = st.text_input("Nom du client payé :", "Client")
        if st.button("🎟️ Créer un Code Unique"):
            nc = f"BP-{random.randint(1000,9999)}"
            st.session_state["codes"][nc] = cli
            with open("clients_payes.csv", "a", newline="") as f:
                csv.writer(f).writerow([cli, nc])
            st.code(nc)
        st.write("---")
        codes_txt = "\n".join(sorted(CODES_AUTO))
        st.download_button("📥 Télécharger les 50 Codes Automatiques (.txt)", codes_txt, "50_codes_automatiques.txt", "text/plain")
st.markdown("---")
st.caption("© 2026 **MatrixPlan Express** — Plateforme FinTech RaaS d'Ingénierie Financière créée et éditée par **Mami Awa DIOP** (Financial Advisory, Dakar, Sénégal). Tous droits réservés.")
