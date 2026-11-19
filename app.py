from lang_pack import CODES_AUTO
import streamlit as st, random, csv, os
from pdf2image import convert_from_path
from PIL import Image, ImageDraw, ImageFilter
from moteur import compute_model, build_all, fmt

st.set_page_config(page_title="MatrixPlan Express | Studio Quantitatif FinTech", page_icon="🏛️", layout="wide")

st.html("""<style>
#MainMenu, footer, header {visibility: hidden;}
.stApp {background: radial-gradient(circle at top right, #161B26 0%, #090A0F 65%); color: #F3F4F6; font-family: 'Inter', sans-serif;}
.hero-nav {display:flex; justify-content:space-between; align-items:center; padding:14px 24px; background:rgba(255,255,255,0.03); border:1px solid rgba(212,175,55,0.25); border-radius:14px; margin-bottom:22px;}
.hero-card {background:linear-gradient(135deg, rgba(26,82,118,0.22), rgba(18,22,26,0.95)); border:1px solid rgba(212,175,55,0.35); border-radius:18px; padding:28px; margin-bottom:24px;}
.badge-gold {background:rgba(212,175,55,0.15); color:#F4D03F; border:1px solid #D4AF37; padding:4px 12px; border-radius:20px; font-size:12px; font-weight:700;}
.glass-box {background:rgba(18,22,26,0.85); border:1px solid rgba(255,255,255,0.08); border-radius:16px; padding:22px; margin-bottom:16px;}
.opt-banner {background:rgba(46,125,50,0.16); border-left:4px solid #2ECC71; padding:14px 18px; border-radius:8px; margin:12px 0; color:#E8F8F5;}
.payment-box {border:2px solid #D4AF37; padding:22px; border-radius:14px; background:linear-gradient(145deg, #12161A, #1B212C); margin-top:16px;}
h1, h2, h3 {color:#F4D03F !important;}
div[data-testid="stMetricValue"] {color:#F4D03F !important; font-size:1.55rem !important;}
div.stButton>button:first-child {background:linear-gradient(90deg, #D4AF37, #F4D03F) !important; color:#090A0F !important; font-weight:800 !important; border:none !important; border-radius:10px !important; padding:0.65rem 1.2rem !important;}
</style>""")

def protect_img(img, p):
    w, h = img.size
    wm = img.resize((int(w*0.22), int(h*0.22))).resize((w, h)).filter(ImageFilter.GaussianBlur(radius=9 if p==0 else 15)).convert("RGBA")
    lyr = Image.new("RGBA", wm.size, (255,255,255,0))
    d = ImageDraw.Draw(lyr)
    for y in range(100, h, 280):
        for x in range(40, w, 380):
            d.text((x, y), "MATRIXPLAN EXPRESS - APERCU PROTEGE", fill=(220,38,38,200))
    d.rectangle([w*0.12, h*0.43, w*0.88, h*0.57], fill=(9,10,15,238), outline=(212,175,55,255), width=4)
    d.text((w*0.18, h*0.48), f"PAGE {p+1} VERROUILLEE - REGLEZ 15 000 F CFA POUR DEBLOQUER LE PACK COMPLET", fill=(244,208,63,255))
    return Image.alpha_composite(wm, lyr).convert("RGB")

if "codes" not in st.session_state:
    st.session_state["codes"] = {c: "Auto" for c in CODES_AUTO}

st.html("""<div class="hero-nav"><div><span style="font-size:20px;font-weight:800;color:#F4D03F;">🏛️ MATRIXPLAN EXPRESS</span> <span class="badge-gold">QUANTITATIVE FINTECH RaaS</span></div><div style="font-size:13px;color:#9CA3AF;">SYSCOHADA Révisé · IFRS · US GAAP · Merton Jump-Diffusion</div></div>
<div class="hero-card"><h1 style="margin:0 0 10px 0;font-size:28px;">Studio d'Ingénierie Financière & Modélisation Stochastique</h1><p style="margin:0;color:#D1D5DB;font-size:15px;">Générez en 30 secondes votre <b>Dossier Bancaire LaTeX</b>, votre <b>Pitch Deck Investisseur</b>, votre <b>Modèle Excel dynamique (.xlsx)</b> et votre <b>Certificat QR Code</b> calibrés aux normes bancaires internationales.</p></div>""")
tab1, tab2, tab3 = st.tabs(["⚙️ 1. Architecture & Paramètres", "🎛️ 2. Simulateur Temps Réel & Livrables", "🔐 3. Administration"])

with tab1:
    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader("🎨 Identité Visuelle & Style Éditorial")
        style = st.selectbox("Architecture de Mise en Page (4 Designs Uniques)", (
            "1. Banque d'Affaires Classique (Goldman / Lazard)",
            "2. Executive Moderne (Bandeau Latéral & Cartes)",
            "3. Cabinet d'Audit Stratégique (Big Four)",
            "4. Tech & Venture Capital (Pitch Investor)"
        ))
        col_a, col_b = st.columns(2)
        hex1 = col_a.color_picker("Couleur Principale", "#1A5276")
        hex2 = col_b.color_picker("Couleur Secondaire", "#1C2833")
        l1, l2 = st.columns(2)
        lang = l1.selectbox("Langue du Dossier", ("Français", "English", "Español", "Português", "Deutsch", "Italiano", "Nederlands", "العربية (Arabe)"))
        dev = l2.selectbox("Devise", ("F CFA (XOF - UEMOA)", "F CFA (XAF - CEMAC)", "EUR (€)", "USD ($)", "CAD ($)", "GBP (£)", "MAD (DH)"))
        norme = st.selectbox("Référentiel Comptable", ("SYSCOHADA Révisé", "IFRS International", "US GAAP"))
    with c_right:
        st.subheader("📋 Données Structurelles du Projet")
        nom = st.text_input("Entreprise / Promoteur", "Groupe Atlantique Invest")
        lieu = st.text_input("Ville & Pays", "Dakar, Sénégal")
        titre = st.text_input("Intitulé du Projet", "Unité Industrielle & Logistique Intégrée")
        sec = st.text_input("Secteur d'Activité", "Agro-industrie, Tech, Commerce, Transport, BTP...")
        desc = st.text_area("Atouts & Spécificités", "Équipements modernes et contrats B2B sécurisés.", height=85)
        inv = st.number_input(f"Financement Sollicité ({dev})", min_value=100000, value=15000000, step=500000)
        prof = st.selectbox("Profil de Croissance", ("Réaliste", "Prudent", "Ambitieux"))

with tab2:
    st.subheader("🎛️ Stress-Testing Stochastique en Temps Réel (Sliders)")
    s1, s2, s3 = st.columns(3)
    choc_ca = s1.slider("Variation Chiffre d'Affaires (%)", -30, 30, 0, 5)
    choc_cout = s2.slider("Variation Coûts Directs (%)", -20, 30, 0, 5)
    taux_emp = s3.slider("Taux Bancaire Annuel (%)", 4.0, 16.0, 9.0, 0.5) / 100.0

    fin = compute_model(inv, prof, choc_ca, choc_cout, taux_emp)
    rn1, _, _ = fin["rn"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Résultat Net An 1", f"{fmt(rn1)} {dev}")
    m2.metric("VAN (10%)", f"{fmt(fin['van'])} {dev}")
    m3.metric("Survie Merton (1000 runs)", f"{fin['proba']:.1f} %")
    m4.metric("DSCR / CVaR (95%)", f"{fin['dscr']:.2f}x | {fmt(fin['cvar'])}")
    st.html(f'<div class="opt-banner"><b>🧠 Solveur d\'Optimisation Quantitatif :</b> {fin["opt_msg"]}</div>')

    if st.button("🚀 GÉNÉRER LE PACK COMPLET (DOSSIER + PITCH DECK + EXCEL + CERTIFICAT QR)", use_container_width=True):
        with st.spinner("Exécution du modèle stochastique à sauts et compilation LaTeX multi-livrables..."):
            if build_all(lang, titre, nom, lieu, sec, norme, desc, inv, dev, prof, hex1, hex2, style, choc_ca, choc_cout):
                st.session_state["ok"] = True
                imgs = convert_from_path("document.pdf")
                st.success(f"✅ Pack généré avec succès ({len(imgs)} pages denses + Pitch Deck + Excel + Certificat QR) !")
                for i, im in enumerate(imgs):
                    st.image(protect_img(im, i), use_container_width=True)
            else:
                st.error("❌ Erreur lors de la compilation.")

    if st.session_state.get("ok"):
        st.html('<div class="payment-box"><h3>🔓 Débloquer les 4 Livrables Officiels (Sans Filigrane)</h3><p>Payez en ligne (<b>Wave, Orange Money, Free Money ou Visa/Mastercard</b>) pour recevoir votre <b>Code Unique 24h/24</b>, ou réglez <b>15 000 F CFA</b> au <b>78 463 35 93</b>.</p><a href="https://mychariow.co" target="_blank" style="display:inline-block;background:#D4AF37;color:#090A0F;padding:12px 24px;border-radius:8px;font-weight:800;text-decoration:none;margin-top:8px;">💳 ACHETER MON CODE D\'ACCÈS (15 000 F CFA / ~24 €)</a></div>')
        code = st.text_input("Entrez votre Code Unique :", type="password")
        if code in st.session_state["codes"]:
            d1, d2, d3, d4 = st.columns(4)
            with open("document.pdf", "rb") as f:
                d1.download_button("📄 1. Dossier Bancaire (PDF)", f.read(), f"BP_{nom.replace(' ','_')}.pdf", "application/pdf")
            if os.path.exists("pitch_deck.pdf"):
                with open("pitch_deck.pdf", "rb") as f:
                    d2.download_button("📽️ 2. Pitch Deck (PDF)", f.read(), f"PitchDeck_{nom.replace(' ','_')}.pdf", "application/pdf")
            if os.path.exists("modele_financier.xlsx"):
                with open("modele_financier.xlsx", "rb") as f:
                    d3.download_button("📊 3. Modèle Excel (.xlsx)", f.read(), f"Modele_{nom.replace(' ','_')}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            if os.path.exists("certificat.pdf"):
                with open("certificat.pdf", "rb") as f:
                    d4.download_button("🏅 4. Certificat QR (PDF)", f.read(), f"Certificat_{nom.replace(' ','_')}.pdf", "application/pdf")
        elif code:
            st.warning("⚠️ Code invalide.")

with tab3:
    if st.text_input("Mot de passe Administrateur :", type="password") == "ADMIN7846":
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

st.markdown("---")
st.caption("© 2026 **MatrixPlan Express** — Plateforme FinTech RaaS d'Ingénierie Financière créée et éditée par **Mami Awa DIOP** (Financial Advisory, Dakar, Sénégal). Tous droits réservés.")
