from lang_pack import CODES_AUTO
import streamlit as st, random, csv, os
import plotly.graph_objects as go
from pdf2image import convert_from_path
from PIL import Image, ImageDraw, ImageFilter
from moteur import compute_model, build_all, fmt

st.set_page_config(page_title="MatrixPlan Express — Ingénierie Financière & Business Plan SYSCOHADA | Mami Awa Diop", page_icon="🏛️", layout="wide")
# --- OPTIMISATION MOBILE & CONTRASTE INSTITUTIONNEL ---
st.markdown("""
<style>
    @import url('https://googleapis.com');
    html, body, [class*="css"], .stApp {
        font-family: 'Inter', sans-serif !important;
        background-color: #F8FAFC !important;
        color: #0F172A !important;
    }
    p, span, label, div {
        color: #0F172A !important;
    }
    /* Cartes métriques modernes */
    [data-testid="stMetric"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 12px !important;
        padding: 14px 16px !important;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04) !important;
    }
    [data-testid="stMetricLabel"] p, [data-testid="stWidgetLabel"] p {
        color: #475569 !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
    }
    [data-testid="stMetricValue"] div {
        color: #0369A1 !important;
        font-weight: 800 !important;
    }
    /* Boutons institutionnels modernes */
    .stButton > button, .stDownloadButton > button {
        width: 100% !important;
        min-height: 48px !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
        background: linear-gradient(135deg, #0F172A 0%, #0369A1 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        box-shadow: 0 4px 10px rgba(3, 105, 161, 0.2) !important;
        transition: all 0.2s ease !important;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 14px rgba(3, 105, 161, 0.3) !important;
    }
    .stButton > button p, .stDownloadButton > button p {
        color: #FFFFFF !important;
    }
    /* Bouton menu mobile */
    [data-testid="collapsedControl"] {
        background-color: #0F172A !important;
        color: #FFFFFF !important;
        border-radius: 0 10px 10px 0 !important;
        padding: 8px 14px !important;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.25) !important;
        top: 12px !important;
    }
    [data-testid="collapsedControl"] svg {
        fill: #FFFFFF !important;
        color: #FFFFFF !important;
        width: 22px !important;
        height: 22px !important;
    }
    /* Grille tarifaire 3 niveaux */
    .pack-card {
        background: #FFFFFF;
        border: 1.5px solid #CBD5E1;
        border-radius: 14px;
        padding: 18px;
        text-align: center;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05);
        height: 100%;
    }
    .pack-featured {
        border: 2.5px solid #0369A1;
        background: linear-gradient(180deg, #F0F9FF 0%, #FFFFFF 100%);
    }
    @media (max-width: 768px) {
        .block-container {
            padding-top: 3.2rem !important;
            padding-left: 0.9rem !important;
            padding-right: 0.9rem !important;
        }
        h1 { font-size: 1.55rem !important; line-height: 1.25 !important; }
        h2 { font-size: 1.25rem !important; }
    }
</style>
""", unsafe_allow_html=True)

st.info("📱 **Sur mobile ?** Appuyez sur le bouton noir **« > »** tout en haut à gauche de votre écran pour ouvrir le menu et générer votre **Dossier Bancaire PDF**, votre **Pitch Deck** et votre **Modèle Excel**.")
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


st.html("""<style>
#MainMenu, footer, {visibility: hidden;}
.stApp {background-color: #F8FAFC; color: #0F172A; font-family: 'Inter', sans-serif;}
section[data-testid="stSidebar"] {background-color: #FFFFFF; border-right: 1px solid #E2E8F0;}
.top-bar {display:flex; justify-content:space-between; align-items:center; padding:16px 26px; background:#FFFFFF; border:1px solid #E2E8F0; border-radius:16px; box-shadow:0 4px 12px rgba(15,23,42,0.04); margin-bottom:20px;}
.hero-light {background:linear-gradient(135deg, #EFF6FF 0%, #FFFFFF 60%, #F0FDF4 100%); border:1px solid #DBEAFE; border-radius:20px; padding:32px; margin-bottom:24px; box-shadow:0 10px 25px rgba(37,99,235,0.06);}
.pill-blue {background:#DBEAFE; color:#1D4ED8; padding:5px 14px; border-radius:20px; font-size:12px; font-weight:700;}
.card-white {background:#FFFFFF; border:1px solid #E2E8F0; border-radius:16px; padding:22px; box-shadow:0 4px 10px rgba(15,23,42,0.03); margin-bottom:16px;}
.opt-alert {background:#ECFDF5; border-left:4px solid #10B981; padding:14px 18px; border-radius:10px; color:#065F46; margin:12px 0;}
.pay-card {background:linear-gradient(135deg, #0F172A, #1E3A8A); color:#FFFFFF; padding:26px; border-radius:18px; margin-top:18px;}
h1, h2, h3 {color:#0F172A !important; font-weight:800 !important;}
div[data-testid="stMetricValue"] {color:#1D4ED8 !important; font-weight:800 !important; font-size:1.32rem !important;}
div.stButton>button:first-child {background:linear-gradient(90deg, #1D4ED8, #2563EB) !important; color:#FFFFFF !important; font-weight:700 !important; border:none !important; border-radius:10px !important; padding:0.7rem 1.4rem !important; box-shadow:0 4px 12px rgba(37,99,235,0.25) !important;}
</style>""")

def protect_img(img, p):
    w, h = img.size
    wm = img.resize((int(w*0.22), int(h*0.22))).resize((w, h)).filter(ImageFilter.GaussianBlur(radius=9 if p==0 else 15)).convert("RGBA")
    lyr = Image.new("RGBA", wm.size, (255,255,255,0))
    d = ImageDraw.Draw(lyr)
    for y in range(100, h, 280):
        for x in range(40, w, 380):
            d.text((x, y), "APERCU PROTEGE - VERROUILLE", fill=(220,38,38,200))
    d.rectangle([w*0.12, h*0.43, w*0.88, h*0.57], fill=(15,23,42,240), outline=(59,130,246,255), width=4)
    d.text((w*0.18, h*0.48), f"PAGE {p+1} VERROUILLEE - REGLEZ 15 000 F CFA POUR DEBLOQUER LE PACK", fill=(255,255,255,255))
    return Image.alpha_composite(wm, lyr).convert("RGB")

if "codes" not in st.session_state:
    st.session_state["codes"] = {c: "Auto" for c in CODES_AUTO}

with st.sidebar:
    st.markdown("## 🏛️ MatrixPlan Express")
    st.caption("Studio Quantitatif & Levée de Fonds")
    menu = st.radio("Navigation", [
        "🏠 1. Vitrine & Services",
        "⚙️ 2. Paramètres du Projet",
        "📈 3. Simulateur & Courbes Live",
        "🚀 4. Générer & Télécharger",
        "🔐 5. Administration"
    ])
st.html("""<div class="top-bar"><div><span style="font-size:20px;font-weight:800;color:#0F172A;">🏛️ MATRIXPLAN EXPRESS</span> &nbsp; <span class="pill-blue">FINTECH QUANTITATIVE STUDIO</span></div><div style="font-size:13px;color:#64748B;">SYSCOHADA · IFRS · US GAAP · Simulation Stochastique</div></div>""")

if "nom" not in st.session_state:
    st.session_state.update({"nom": "Groupe Atlantique Invest", "lieu": "Dakar, Sénégal", "titre": "Unité Industrielle & Logistique Intégrée", "sec": "Agro-industrie, Tech, Commerce, Transport, BTP", "desc": "Équipements modernes et contrats B2B sécurisés.", "inv": 15000000, "prof": "Réaliste", "lang": "Français", "dev": "F CFA (XOF - UEMOA)", "norme": "SYSCOHADA Révisé", "style": "2. Executive Moderne (Bandeau Latéral & Cartes)", "hex1": "#1D4ED8", "hex2": "#0F172A"})

if "1." in menu:
    st.html("""<div class="hero-light"><span class="pill-blue">FINTECH QUANTITATIVE STUDIO</span><h1 style="margin:14px 0 10px 0;font-size:32px;">Transformez votre projet en un dossier bancaire & investisseur de niveau institutionnel.</h1><p style="color:#475569;font-size:16px;max-width:820px;">Testez instantanément la rentabilité de votre projet ci-dessous, puis téléchargez en 30 secondes votre <b>Dossier Bancaire LaTeX</b>, votre <b>Pitch Deck 10 Slides</b> et votre <b>Classeur Excel (.xlsx)</b>.</p></div>""")
    st.markdown("### ⚡ Aperçu Instantané : Simulez votre Projet en 1 Clic")
    demo_inv = st.slider("Montant de l'investissement envisagé :", min_value=2000000, max_value=250000000, value=25000000, step=1000000, format="%d")
    demo_fin = compute_model(demo_inv, "Réaliste")
    ca_d, _, _ = demo_fin["ca"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Chiffre d'Affaires An 1", fmt(ca_d))
    k2.metric("VAN Actualisée (10%)", fmt(demo_fin["van"]))
    k3.metric("Couverture Dette (DSCR)", f"{demo_fin['dscr']:.2f}x")
    k4.metric("Survie Stochastique", f"{demo_fin['proba']:.1f} %")
    st.divider()
    c1, c2, c3 = st.columns(3)
    c1.html('<div class="card-white"><h3>📄 Dossier Bancaire PDF</h3><p style="color:#475569;">7 à 11 pages structurées aux normes SYSCOHADA, IFRS ou US GAAP avec 4 cartes KPI et 6 graphiques d\'audit.</p></div>')
    c2.html('<div class="card-white"><h3>📽️ Pitch Deck 10 Slides</h3><p style="color:#475569;">Présentation investisseur complète : Problème, Friction, Solution, Marché TAM/SAM/SOM et Roadmap.</p></div>')
    c3.html('<div class="card-white"><h3>📊 Modèle Excel (.xlsx)</h3><p style="color:#475569;">Tableaux financiers dynamiques sur 3 ans avec formules automatiques prêtes pour les analystes.</p></div>')
    st.info("👈 Passez maintenant à l'étape **⚙️ 2. Paramètres du Projet** dans le menu à gauche pour personnaliser le nom de votre société, vos couleurs et générer vos 3 livrables !")

elif "2." in menu:
    st.subheader("⚙️ Configuration & Charte Graphique ")
    col1, col2 = st.columns(2)
    with col1:
        st.session_state["style"] = st.selectbox("Style Éditorial du Rapport", ("1. Banque d'Affaires Classique (Goldman / Lazard)", "2. Executive Moderne (Bandeau Latéral & Cartes)", "3. Cabinet d'Audit Stratégique (Big Four)", "4. Tech & Venture Capital (Pitch Investor)"), index=1)
        ca, cb = st.columns(2)
        st.session_state["hex1"] = ca.color_picker("Couleur Principale", st.session_state["hex1"])
        st.session_state["hex2"] = cb.color_picker("Couleur Secondaire", st.session_state["hex2"])
        l1, l2 = st.columns(2)
        st.session_state["lang"] = l1.selectbox("Langue", ("Français", "English", "Español", "Português", "Deutsch", "Italiano", "Nederlands"))
        st.session_state["dev"] = l2.selectbox("Devise", ("F CFA (XOF - UEMOA)", "F CFA (XAF - CEMAC)", "EUR (€)", "USD ($)", "CAD ($)", "GBP (£)", "MAD (DH)"))
        st.session_state["norme"] = st.selectbox("Référentiel Comptable", ("SYSCOHADA Révisé", "IFRS International", "US GAAP"))
    with col2:
        st.session_state["nom"] = st.text_input("Nom de votre Entreprise", st.session_state["nom"])
        st.session_state["lieu"] = st.text_input("Ville & Pays", st.session_state["lieu"])
        st.session_state["titre"] = st.text_input("Intitulé du Projet", st.session_state["titre"])
        st.session_state["sec"] = st.text_input("Secteur d'Activité", st.session_state["sec"])
        st.session_state["desc"] = st.text_area("Atouts & Proposition de Valeur", st.session_state["desc"], height=80)
        st.session_state["inv"] = st.number_input("Financement Sollicité", min_value=100000, value=st.session_state["inv"], step=500000)
        st.session_state["prof"] = st.selectbox("Scénario", ("Réaliste", "Prudent", "Ambitieux"))

elif "3." in menu:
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
        fig_tr = go.Figure(go.Scatter(x=mois, y=fin["treso"], mode='lines+markers', fill='tozeroy', line=dict(color='#1D4ED8', width=3)))
        fig_tr.update_layout(title="Trésorerie Cumulée (12 Mois — Live)", template="plotly_white", height=340)
        st.plotly_chart(fig_tr, use_container_width=True)
    with g2:
        fig_mc = go.Figure(go.Histogram(x=fin["sim"], nbinsx=28, marker_color='#2563EB'))
        fig_mc.add_vline(x=0, line_dash="dash", line_color="red")
        fig_mc.update_layout(title="Distribution Stochastique (1 000 Scénarios — Live)", template="plotly_white", height=340)
        st.plotly_chart(fig_mc, use_container_width=True)

elif "4." in menu:
    st.subheader("🚀 Génération & Téléchargement du Pack Complet ")
    if st.button("✨ GÉNÉRER MON PACK COMPLET (DOSSIER + PITCH DECK 10 SLIDES + EXCEL)", use_container_width=True):
        with st.spinner("Compilation LaTeX haute définition et génération du Pitch Deck & Excel..."):
            if build_all(st.session_state["lang"], st.session_state["titre"], st.session_state["nom"], st.session_state["lieu"], st.session_state["sec"], st.session_state["norme"], st.session_state["desc"], st.session_state["inv"], st.session_state["dev"], st.session_state["prof"], st.session_state["hex1"], st.session_state["hex2"], st.session_state["style"], st.session_state.get("choc_ca", 0.0), st.session_state.get("choc_cout", 0.0)):
                st.session_state["ok"] = True
                imgs = convert_from_path("document.pdf")
                st.success(f"✅ Pack généré avec succès ({len(imgs)} pages + Pitch Deck 10 slides + Excel) !")
                for i, im in enumerate(imgs):
                    st.image(protect_img(im, i), use_container_width=True)
            else:
                st.error("❌ Erreur lors de la génération.")

    if st.session_state.get("ok"):
            with st.expander("💳 Choisissez votre Pack & Obtenez votre Code Unique en 1 minute", expanded=True):
                p1, p2, p3 = st.columns(3)
                with p1:
                    st.markdown("""<div class="pack-card"><h4>🌱 Pack Essentiel</h4><h3 style="color:#0369A1 !important;">15 000 F CFA</h3><p style="font-size:0.88rem;">Diagnostic financier + Simulateur VAN/TRI/DSCR + Synthèse projet</p></div>""", unsafe_allow_html=True)
                with p2:
                    st.markdown("""<div class="pack-card pack-featured"><span style="background:#0369A1;color:#FFF !important;padding:2px 10px;border-radius:20px;font-size:0.75rem;font-weight:700;">⭐ RECOMMANDÉ BANQUE</span><h4>🏦 Pack Financement</h4><h3 style="color:#0369A1 !important;">35 000 F CFA</h3><p style="font-size:0.88rem;">Dossier Bancaire PDF 25 rubriques + Excel SYSCOHADA/IFRS + Pitch Deck 10 slides</p></div>""", unsafe_allow_html=True)
                with p3:
                    st.markdown("""<div class="pack-card"><h4>👑 Pack Premium</h4><h3 style="color:#0369A1 !important;">75 000 F CFA</h3><p style="font-size:0.88rem;">Pack Financement complet + Coach IA Comité de Crédit + Adaptation DER/FONGIP</p></div>""", unsafe_allow_html=True)
    
                st.markdown("""
                **Étape 1 — Réglez le montant de votre pack par Wave ou Orange Money :** `+221 78 463 35 93` *(Mami Awa Diop)*  
                **Étape 2 — Cliquez sur le bouton ci-dessous pour envoyer votre confirmation sur WhatsApp et recevoir votre Code Unique :**
                """)
                st.link_button(
                    "📲 RECEVOIR MON CODE SUR WHATSAPP (+221 78 463 35 93)",
                    "https://wa.me/221784633593",
                    use_container_width=True
                )



             code = st.text_input("Entrez votre Code Unique :", type="password")
        if code in st.session_state["codes"]:
            b1, b2, b3 = st.columns(3)
            with open("document.pdf", "rb") as f:
                b1.download_button("📄 1. Dossier Bancaire (PDF)", f.read(), f"BP_{st.session_state['nom'].replace(' ','_')}.pdf", "application/pdf")
            if os.path.exists("pitch_deck.pdf"):
                with open("pitch_deck.pdf", "rb") as f:
                    b2.download_button("📽️ 2. Pitch Deck 10 Slides (PDF)", f.read(), f"PitchDeck_{st.session_state['nom'].replace(' ','_')}.pdf", "application/pdf")
            if os.path.exists("modele_financier.xlsx"):
                with open("modele_financier.xlsx", "rb") as f:
                    b3.download_button("📊 3. Modèle Excel (.xlsx)", f.read(), f"Modele_{st.session_state['nom'].replace(' ','_')}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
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

            for msg in st.session_state["coach_messages"]:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            question_user = st.chat_input("Posez une question à votre Coach Financier IA sur votre projet...")
            prompt_actif = q_rapide or question_user

            if prompt_actif:
                st.session_state["coach_messages"].append({"role": "user", "content": prompt_actif})
                with st.chat_message("user"):
                    st.markdown(prompt_actif)

                with st.chat_message("assistant"):
                    with st.spinner("Analyse de votre dossier par le Coach Financier IA..."):
                        try:
                            from google import genai
                            client_ia = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
                            contexte_projet = (
                                f"Tu es un expert senior en financement de PME et comités de crédit en Afrique francophone (zone SYSCOHADA / UEMOA). "
                                f"Aide le porteur du projet '{st.session_state.get('titre', 'Projet')}' (Entreprise : {st.session_state.get('nom', 'Entreprise')}, "
                                f"Secteur : {st.session_state.get('secteur', '')}, Financement sollicité : {st.session_state.get('financement', '')}, "
                                f"Atouts : {st.session_state.get('atouts', '')}) à comprendre ses chiffres et convaincre son banquier. "
                                f"Réponds de façon claire, concrète, bienveillante et chiffrée.\n\nQuestion du porteur : {prompt_actif}"
                            )
                            rep = client_ia.models.generate_content(
                                model="gemini-2.5-flash",
                                contents=contexte_projet
                            )
                            reponse_texte = rep.text
                        except Exception as err_ia:
                            reponse_texte = f"Le Coach IA est temporairement indisponible ({err_ia})."
                        st.markdown(reponse_texte)
                        st.session_state["coach_messages"].append({"role": "assistant", "content": reponse_texte})

        elif code:
            st.warning("⚠️ Code invalide.")

elif "5." in menu:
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
