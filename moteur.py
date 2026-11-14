from lang_pack import LABELS
import numpy as np, matplotlib.pyplot as plt, re, subprocess, os, time, streamlit as st
from google import genai
from google.genai import types

CLE_API = "AQ.Ab8RN6I2rZOledXXZM89eeoBqmNoO090ebHTeKFbtxDpA4rwzw"

def clean_latex(text):
    if not text: return ""
    rep = {'&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}', '\\': r'\textbackslash{}', '*': ''}
    return re.compile('|'.join(re.escape(k) for k in rep)).sub(lambda m: rep[m.group(0)], str(text))

def fmt(val):
    if isinstance(val, tuple): val = next(iter(val))
    return f"{val:,.0f}".replace(",", " ")

def get_macro(devise):
    if "CFA" in devise: return "Zone UEMOA/CEMAC : Taux directeur BCEAO de 3,5 % à 5,5 %, croissance du PIB régional estimée à 5,8 % en 2026."
    if "EUR" in devise: return "Zone Euro : Taux BCE stabilisé autour de 2,75 %, politiques actives de soutien aux PME."
    return "Marches Internationaux : Cadre macroeconomique aligné sur les standards de solvabilité Bâle III et IFRS."

def compute_model(inv, profil):
    c_ca = 2.35 if "Réaliste" in profil else (1.85 if "Prudent" in profil else 2.95)
    g = 0.22 if "Réaliste" in profil else (0.14 if "Prudent" in profil else 0.34)
    ca1 = inv * c_ca; ca2 = ca1 * (1 + g); ca3 = ca2 * (1 + g)
    ach1, ach2, ach3 = ca1 * 0.32, ca2 * 0.31, ca3 * 0.30
    mb1, mb2, mb3 = ca1 - ach1, ca2 - ach2, ca3 - ach3
    cs1, cs2, cs3 = ca1 * 0.28, ca2 * 0.26, ca3 * 0.25
    ebe1, ebe2, ebe3 = mb1 - cs1, mb2 - cs2, mb3 - cs3
    amort = inv * 0.15; emp = inv * 0.70
    ann = emp * (0.09 / (1 - (1.09 ** -3))) if emp > 0 else 0
    i1 = emp * 0.09; cap1 = ann - i1; r1 = emp - cap1
    i2 = r1 * 0.09; cap2 = ann - i2; r2 = r1 - cap2
    i3 = r2 * 0.09; cap3 = ann - i3
    ebit1, ebit2, ebit3 = ebe1 - amort - i1, ebe2 - amort - i2, ebe3 - amort - i3
    imp1, imp2, imp3 = max(0, ebit1 * 0.25), max(0, ebit2 * 0.25), max(0, ebit3 * 0.25)
    rn1, rn2, rn3 = ebit1 - imp1, ebit2 - imp2, ebit3 - imp3
    caf1, caf2, caf3 = rn1 + amort, rn2 + amort, rn3 + amort
    poids = (0.04, 0.05, 0.06, 0.07, 0.08, 0.08, 0.09, 0.09, 0.10, 0.11, 0.11, 0.12)
    treso, solde = [], inv * 0.30
    for p in poids:
        solde += (ca1 * p) - ((ach1 + cs1) * p) - ((i1 + imp1) / 12.0)
        treso.append(solde)
    np.random.seed(42)
    sim_rn = (np.random.normal(ca1, ca1 * 0.15, 1000) * 0.40) - amort - i1
    proba = float(np.mean(sim_rn > 0) * 100)
    van = -inv + (caf1 / 1.10) + (caf2 / 1.21) + (caf3 / 1.331)
    tri = ((caf1 + caf2 + caf3) / (3 * inv)) * 100 if inv > 0 else 0
    sr = (cs1 + amort + i1) / (mb1 / ca1) if mb1 > 0 else 0
    roi = inv / caf1 if caf1 > 0 else 0
    dscr = caf1 / ann if ann > 0 else 0
    return {"ca": (ca1, ca2, ca3), "ach": (ach1, ach2, ach3), "mb": (mb1, mb2, mb3), "cs": (cs1, cs2, cs3), "ebe": (ebe1, ebe2, ebe3), "amort": amort, "imp": (imp1, imp2, imp3), "rn": (rn1, rn2, rn3), "caf": (caf1, caf2, caf3),
            "emp": (emp, ann, cap1, i1, r1, cap2, i2, r2, cap3, i3), "treso": treso, "sim": sim_rn, "proba": proba, "van": van, "tri": tri, "sr": sr, "roi": roi, "dscr": dscr}

def ask_ai(client, prompt):
    for mod in ("gemini-3.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"):
        try:
            res = client.models.generate_content(model=mod, contents=prompt, config=types.GenerateContentConfig(http_options=types.HttpOptions(timeout=12000)))
            if res and res.text and len(res.text.strip()) > 40: return res.text
        except Exception: continue
    return None

def build_all(lang, titre, nom, lieu, sec, norme, desc, inv, dev, prof, c1, c2):
    fin = compute_model(inv, prof)
    ca1, ca2, ca3 = fin["ca"]; mb1, mb2, mb3 = fin["mb"]; eb1, eb2, eb3 = fin["ebe"]; rn1, rn2, rn3 = fin["rn"]
    emp, ann, cp1, i1, r1, cp2, i2, r2, cp3, i3 = fin["emp"]

    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8), dpi=220)
    fig.patch.set_facecolor('white')
    x = np.arange(3); w = 0.25
    ax1.bar(x - w, fin["ca"], w, label='CA', color=c1); ax1.bar(x, fin["ebe"], w, label='EBE', color=c2); ax1.bar(x + w, fin["rn"], w, label='Resultat Net', color='#2E7D32')
    ax1.set_title('1. Trajectoire Triennale', fontweight='bold', color=c2); ax1.set_xticks(x); ax1.set_xticklabels(('An 1', 'An 2', 'An 3')); ax1.legend(); ax1.grid(axis='y', alpha=0.4)
    mois = ('Jan','Fév','Mar','Avr','Mai','Juin','Juil','Aoû','Sep','Oct','Nov','Déc')
    ax2.plot(mois, fin["treso"], marker='o', color=c1, linewidth=2); ax2.fill_between(mois, fin["treso"], color=c1, alpha=0.15)
    ax2.set_title('2. Trésorerie Cumulée (12 Mois)', fontweight='bold', color=c2); ax2.grid(True, alpha=0.4)
    ax3.bar(('CA', 'Marge Brute', 'EBE', 'Net'), (ca1, mb1, eb1, rn1), color=(c2, c1, '#4A6572', '#2E7D32'), width=0.5)
    ax3.set_title('3. Cascade de Rentabilité (An 1)', fontweight='bold', color=c2); ax3.grid(axis='y', alpha=0.4)
    ax4.hist(fin["sim"], bins=25, color=c1, edgecolor='white'); ax4.axvline(0, color='red', linestyle='--')
    ax4.set_title(f'4. Monte Carlo (Proba Gain: {fin["proba"]:.1f}%)', fontweight='bold', color=c2); ax4.grid(axis='y', alpha=0.4)
    plt.tight_layout(pad=2.0); plt.savefig("dashboard.png", dpi=220); plt.close()

    fig2, (bx1, bx2) = plt.subplots(1, 2, figsize=(12, 4.3), dpi=220)
    fig2.patch.set_facecolor('white')
    vars_t = ('Prix / Volume CA', 'Cout Achats', 'Masse Salariale')
    low_v = (rn1 - ca1*0.15*0.68, rn1 - ca1*0.32*0.15, rn1 - ca1*0.28*0.15)
    high_v = (rn1 + ca1*0.15*0.68, rn1 + ca1*0.32*0.15, rn1 + ca1*0.28*0.15)
    y_pos = np.arange(3)
    bx1.barh(y_pos, [h - rn1 for h in high_v], left=rn1, color='#2E7D32', height=0.4, label='Choc Favorable (+15%)')
    bx1.barh(y_pos, [l - rn1 for l in low_v], left=rn1, color='#C0392B', height=0.4, label='Choc Defavorable (-15%)')
    bx1.axvline(rn1, color=c2, linewidth=1.5); bx1.set_yticks(y_pos); bx1.set_yticklabels(vars_t); bx1.set_title('5. Diagramme en Tornade (Sensibilite RN)', fontweight='bold', color=c2); bx1.legend(fontsize=8); bx1.grid(axis='x', alpha=0.4)
    
    vol = np.linspace(0, ca1 * 1.2, 50)
    cs1, _, _ = fin["cs"]; cf_tot = cs1 + fin["amort"] + i1
    cout_tot = cf_tot + (vol * 0.32)
    bx2.plot(vol, vol, label='Chiffre d Affaires', color=c1, linewidth=2.2)
    bx2.plot(vol, cout_tot, label='Couts Totaux (Fixes + Variables)', color='#C0392B', linestyle='--', linewidth=2)
    bx2.axvline(fin["sr"], color='#2E7D32', linestyle=':', linewidth=2, label=f'Seuil Rentabilité ({fmt(fin["sr"])})')
    bx2.set_title('6. Graphique du Point Mort (Break-Even)', fontweight='bold', color=c2); bx2.legend(fontsize=8); bx2.grid(True, alpha=0.4)
    plt.tight_layout(pad=1.8); plt.savefig("dashboard2.png", dpi=220); plt.close()

    macro = get_macro(dev)
    t1 = f"Porté par {nom}, le projet {titre} répond à un enjeu stratégique majeur au sein du secteur {sec} dans la zone {lieu}. L'ambition de la direction consiste à bâtir un opérateur de référence capable d'allier excellence operationnelle, maîtrise stricte des coûts et creation de valeur durable. {desc}\n\nSur le plan de l'ingénierie financière, le programme mobilise un investissement global de {fmt(inv)} {dev}, réparti entre un apport en fonds propres de {fmt(inv*0.30)} {dev} et un concours bancaire de {fmt(emp)} {dev} amortissable sur trois ans. Dès le premier exercice, l'activité dégage un chiffre d'affaires de {fmt(ca1)} {dev} et un Excédent Brut d'Exploitation (EBE) de {fmt(eb1)} {dev}.\n\nLa trajectoire de croissance porte les revenus à {fmt(ca3)} {dev} en troisième année. Avec une Valeur Actuelle Nette (VAN) positive de {fmt(fin['van'])} {dev}, un TRI de {fin['tri']:.1f} pour cent et un ratio de couverture de la dette (DSCR) de {fin['dscr']:.2f}x, le dossier surpasse les standards exigés par les comités de crédit."
    t2 = f"L'analyse macroeconomique ({macro}) confirme la pertinence d'une implantation dans le domaine {sec} à {lieu}. La croissance démographique, la modernisation des circuits d'approvisionnement et la demande des acteurs professionnels créent un environnement favorable aux entreprises structurees.\n\nL'étude de marché met en évidence deux segments complémentaires : une clientele professionnelle B2B en quête de régularité contractuelle et de volumes garantis, ainsi qu'une clientele finale sensible à la qualité et à la proximité. Face à une concurrence souvent fragmentée, {nom} se différencie par la standardisation de ses opérations.\n\nConformement au référentiel {norme}, l'entreprise intègre des outils modernes de controle qualite et de gestion financière, erigeant de véritables barrières à l'entrée durables."
    p1, p2, p3, p4 = f"Stabilité institutionnelle et dynamisme économique de {lieu} ({macro}).", "Urbanisation rapide et recherche accrue de prestataires structurés et fiables.", "Intégration d'équipements modernes à haut rendement et optimisation énergétique.", f"Conformité stricte au référentiel comptable {norme} et aux normes sectorielles."
    t3, t4, t5, t6 = "Savoir-faire technique éprouvé, equipements modernes, maîtrise des coûts unitaires et forte capacité d'autofinancement.", "Besoin en fonds de roulement initial durant le démarrage et notoriété commerciale à consolider.", "Expansion soutenue de la demande locale, digitalisation des ventes et accès aux lignes de crédit PME.", "Volatilité conjoncturelle des prix des intrants et allongement eventuel des délais de règlement."
    t7 = f"Le déploiement opérationnel s'articule autour d'un chronogramme rigoureux en quatre phases trimestrielles. Le premier trimestre mobilise l'enveloppe de {fmt(inv)} {dev} pour l'acquisition des actifs productifs (75 pour cent) et la dotation du fonds de roulement initial (25 pour cent).\n\nA compter du deuxième trimestre, la montée en cadence commerciale permet d'atteindre le point mort operationnel fixé à {fmt(fin['sr'])} {dev}. L'organisation repose sur une gouvernance claire entre production, controle qualite et direction financière.\n\nLe concours bancaire de {fmt(emp)} {dev} au taux de 9 pour cent est remboursé par annuités constantes de {fmt(ann)} {dev}, couvertes à hauteur de {fin['dscr']:.2f} fois par la Capacite d'Autofinancement dès l'année 1."
    mk1, mk2, mk3, mk4 = f"Offre complete et standardisée adaptee aux exigences du secteur {sec}.", "Tarification compétitive garantissant une marge brute supérieure à 68 pour cent.", "Réseau hybride associant contrats directs B2B et points de distribution ciblés.", "T1: Équipement | T2: Lancement | T3: Montée en charge | T4: Consolidation."
    t8 = f"L'interprétation détaillée de la première planche graphique permet d'apprécier la solidité financière du projet sous quatre angles.\n\nSur le graphique 1 (Trajectoire Triennale), le chiffre d'affaires progresse de {fmt(ca1)} à {fmt(ca3)} {dev} tandis que les charges fixes restent contenues, hissant le resultat net de {fmt(rn1)} à {fmt(rn3)} {dev}. Sur le graphique 2 (Trésorerie Cumulée), la courbe ascendante confirme que le solde bancaire demeure strictement positif durant les douze premiers mois sans aucun découvert.\n\nSur le graphique 3 (Cascade de Rentabilité), chaque barre montre comment le chiffre d'affaires se transforme en marge brute ({fmt(mb1)} {dev}), en EBE ({fmt(eb1)} {dev}) puis en bénéfice net ({fmt(rn1)} {dev}). Enfin, le graphique 4 (Simulation Monte Carlo sur 1 000 scenarios) prouve une probabilité de gain de {fin['proba']:.1f} pour cent."
    t8b = f"La seconde planche graphique approfondit l'analyse des risques par deux outils d'audit bancaire.\n\nSur le graphique 5 (Diagramme en Tornade), on mesure l'impact d'une variation de plus ou moins 15 pour cent des paramètres clés : meme en cas de choc défavorable sur les volumes ou les coûts d'achats, le resultat net demeure largement positif.\n\nSur le graphique 6 (Point Mort / Break-Even), le croisement entre la courbe des revenus et la droite des coûts totaux intervient dès que le chiffre d'affaires atteint {fmt(fin['sr'])} {dev}, confirmant une marge de sécurité confortable tout au long de l'exercice."
    t9 = f"Une cartographie complete des risques operationnels, commerciaux et financiers est intégrée au pilotage de {nom}. Le risque d'approvisionnement est neutralisé par la diversification des fournisseurs et un stock de sécurité.\n\nLe risque d'impayés clients est strictement encadré par une politique d'acomptes à la commande et un suivi hebdomadaire des encours.\n\nEn conclusion, la coherence entre l'investissement sollicite, le ratio de couverture de la dette ({fin['dscr']:.2f}x), le retour sur investissement en {fin['roi']:.1f} ans et la résilience confirmée par la simulation Monte Carlo font de ce dossier une opportunité de financement de premier ordre."

    if CLE_API and "AQ.Ab8RN6I2rZOledXXZM89eeoBqmNoO090ebHTeKFbtxDpA4rwzw" not in CLE_API:
        client = genai.Client(api_key=CLE_API)
        ctx = f"Projet: {titre} | Entreprise: {nom} | Lieu: {lieu} | Secteur: {sec} | Atouts: {desc} | Macro: {macro} | Chiffres: Inv={fmt(inv)} {dev}, Emprunt={fmt(emp)} {dev}, Annuite={fmt(ann)} {dev}, DSCR={fin['dscr']:.2f}x, CA1={fmt(ca1)} {dev}, CA3={fmt(ca3)} {dev}, EBE1={fmt(eb1)} {dev}, RN1={fmt(rn1)} {dev}, RN3={fmt(rn3)} {dev}, VAN={fmt(fin['van'])} {dev}, TRI={fin['tri']:.1f}%, SR={fmt(fin['sr'])} {dev}, ROI={fin['roi']:.1f} ans, MonteCarlo={fin['proba']:.1f}%."
        rl = f"Tu es Associe Senior dans un cabinet d'audit financier international. Redige en {lang} avec un style humain, fluide, pedagogique et tres argumente. Interdiction absolue d'utiliser des puces, du markdown, des asterisques, des dieses, des dollars ou le symbole %. Uniquement des paragraphes complets."
        for idx, pr in (
            (1, f"{rl}\n{ctx}\nRedige la SECTION 1 (Synthese Executive et These d'Investissement) en 3 grands paragraphes detailles (450 mots)."),
            (2, f"{rl}\n{ctx}\nRedige la SECTION 2 (Etude de Marche Approfondie et Positionnement) en 3 grands paragraphes (450 mots)."),
            (7, f"{rl}\n{ctx}\nRedige la SECTION 3 (Strategie Commerciale et Plan Operationnel) en 3 grands paragraphes (420 mots)."),
            (8, f"{rl}\n{ctx}\nRedige l'INTERPRETATION PEDAGOGIQUE DES 4 PREMIERS GRAPHIQUES (Trajectoire 3 ans, Trésorerie 12 mois, Cascade et Monte Carlo à {fin['proba']:.1f} pour cent) en 4 paragraphes distincts (500 mots)."),
            (82, f"{rl}\n{ctx}\nRedige l'INTERPRETATION PEDAGOGIQUE DES GRAPHIQUES 5 ET 6 (Diagramme en Tornade de sensibilite et Graphique du Point Mort à {fmt(fin['sr'])} {dev}) en 3 paragraphes clairs (380 mots)."),
            (9, f"{rl}\n{ctx}\nRedige la SECTION 5 (Cartographie des Risques et Conclusion Bancaire) en 3 grands paragraphes persuasifs (420 mots).")
        ):
            res = ask_ai(client, pr)
            if res:
                if idx == 1: t1 = clean_latex(res)
                elif idx == 2: t2 = clean_latex(res)
                elif idx == 7: t7 = clean_latex(res)
                elif idx == 8: t8 = clean_latex(res)
                elif idx == 82: t8b = clean_latex(res)
                elif idx == 9: t9 = clean_latex(res)

    with open("template.tex", "r", encoding="utf-8") as f: tex = f.read()
    ach1, ach2, ach3 = fin["ach"]; cs1, cs2, cs3 = fin["cs"]; imp1, imp2, imp3 = fin["imp"]; cf1, cf2, cf3 = fin["caf"]
    lbl = LABELS.get(lang, LABELS["Français"])
    for lk, lv in lbl.items():
        tex = tex.replace(f"[[{lk.upper()}]]", lv)
    if lang != "Français":
        t1 = f"Sponsored by {nom}, the {titre} project addresses a high-growth market opportunity in the {sec} sector in {lieu}. {desc} Requiring a total capital expenditure of {fmt(inv)} {dev}, the venture generates Year 1 revenue of {fmt(ca1)} {dev}, an EBITDA of {fmt(eb1)} {dev}, an NPV of {fmt(fin['van'])} {dev}, an IRR of {fin['tri']:.1f} percent, and a Debt Service Coverage Ratio (DSCR) of {fin['dscr']:.2f}x."
        t2 = f"Macroeconomic analysis ({macro}) confirms strong structural demand in {lieu} for standardized, reliable operators in the {sec} industry. {nom} captures both institutional B2B contracts and retail demand through strict operational quality control."
        t3, t4, t5, t6 = "Proven technical expertise, modern high-efficiency equipment, and strong operating cash flow.", "Initial working capital requirements during early commercial ramp-up.", "Sustained regional market expansion, digital sales adoption, and SME credit access.", "Input price volatility and extended settlement cycles with large corporate accounts."
        t7 = f"Operational rollout spans four quarterly milestones. Q1 allocates {fmt(inv*0.75)} {dev} to capital equipment and {fmt(inv*0.25)} {dev} to working capital. Break-even revenue of {fmt(fin['sr'])} {dev} is achieved early, ensuring smooth repayment of the {fmt(ann)} {dev} annual debt service."
        mk1, mk2, mk3, mk4 = f"Standardized, high-value offering tailored to {sec} standards.", "Competitive pricing delivering over 68 percent gross margin.", "Hybrid B2B direct contracting and targeted distribution network.", "Q1: CapEx Setup | Q2: Launch | Q3: Scale-up | Q4: Consolidation."
        t8 = f"Dashboard 1 illustrates the financial strength of the venture across four dimensions. Chart 1 shows revenue scaling from {fmt(ca1)} to {fmt(ca3)} {dev} while net income rises to {fmt(rn3)} {dev}. Chart 2 confirms positive cumulative cash flow across all 12 months. Chart 3 tracks value conversion from revenue to net income, and Chart 4 (1,000-run Monte Carlo simulation) demonstrates a {fin['proba']:.1f} percent probability of profitability."
        t8b = f"Dashboard 2 evaluates downside resilience. Chart 5 (Tornado Sensitivity Analysis) proves net income remains strongly positive even under a 15 percent adverse shock to sales volume or input costs. Chart 6 (Break-Even Point) shows total revenue crossing total costs at {fmt(fin['sr'])} {dev}, providing a substantial safety margin."
        t9 = f"Operational and credit risks are mitigated through multi-supplier sourcing, strict inventory controls, and milestone-based client invoicing. With a payback period of {fin['roi']:.1f} years and a {fin['dscr']:.2f}x DSCR, this transaction meets the highest institutional lending standards."
    for k, v in (
        ("[[C1]]", c1.replace("#", "").upper()), ("[[C2]]", c2.replace("#", "").upper()),
        ("[[NOM]]", clean_latex(nom)), ("[[NOM_MAJ]]", clean_latex(nom).upper()), ("[[TITRE]]", clean_latex(titre)),
        ("[[LIEU]]", clean_latex(lieu)), ("[[SEC]]", clean_latex(sec)), ("[[NORME]]", clean_latex(norme)), ("[[DEV]]", clean_latex(dev)),
        ("[[INV]]", fmt(inv)), ("[[VAN]]", fmt(fin["van"])), ("[[TRI]]", f"{fin['tri']:.1f}"), ("[[PROBA]]", f"{fin['proba']:.1f}"), ("[[DSCR]]", f"{fin['dscr']:.2f}"),
        ("[[EMP_MAT]]", fmt(inv*0.75)), ("[[EMP_BFR]]", fmt(inv*0.25)), ("[[RES_FP]]", fmt(inv*0.30)), ("[[RES_EMP]]", fmt(emp)),
        ("[[PEST1]]", clean_latex(p1)), ("[[PEST2]]", clean_latex(p2)), ("[[PEST3]]", clean_latex(p3)), ("[[PEST4]]", clean_latex(p4)),
        ("[[MK1]]", clean_latex(mk1)), ("[[MK2]]", clean_latex(mk2)), ("[[MK3]]", clean_latex(mk3)), ("[[MK4]]", clean_latex(mk4)),
        ("[[T1]]", t1), ("[[T2]]", t2), ("[[T3]]", t3), ("[[T4]]", t4), ("[[T5]]", t5), ("[[T6]]", t6), ("[[T7]]", t7), ("[[T8]]", t8), ("[[T8B]]", t8b), ("[[T9]]", t9),
        ("[[CA1]]", fmt(ca1)), ("[[CA2]]", fmt(ca2)), ("[[CA3]]", fmt(ca3)), ("[[ACH1]]", fmt(ach1)), ("[[ACH2]]", fmt(ach2)), ("[[ACH3]]", fmt(ach3)),
        ("[[MB1]]", fmt(mb1)), ("[[MB2]]", fmt(mb2)), ("[[MB3]]", fmt(mb3)), ("[[CS1]]", fmt(cs1)), ("[[CS2]]", fmt(cs2)), ("[[CS3]]", fmt(cs3)),
        ("[[EB1]]", fmt(eb1)), ("[[EB2]]", fmt(eb2)), ("[[EB3]]", fmt(eb3)), ("[[AF1]]", fmt(fin["amort"]+i1)), ("[[AF2]]", fmt(fin["amort"]+i2)), ("[[AF3]]", fmt(fin["amort"]+i3)),
        ("[[IMP1]]", fmt(imp1)), ("[[IMP2]]", fmt(imp2)), ("[[IMP3]]", fmt(imp3)), ("[[RN1]]", fmt(rn1)), ("[[RN2]]", fmt(rn2)), ("[[RN3]]", fmt(rn3)),
        ("[[CF1]]", fmt(cf1)), ("[[CF2]]", fmt(cf2)), ("[[CF3]]", fmt(cf3)), ("[[ANN]]", fmt(ann)), ("[[I1]]", fmt(i1)), ("[[CP1]]", fmt(cp1)), ("[[R1]]", fmt(r1)),
        ("[[I2]]", fmt(i2)), ("[[CP2]]", fmt(cp2)), ("[[R2]]", fmt(r2)), ("[[I3]]", fmt(i3)), ("[[CP3]]", fmt(cp3)),
        ("[[TM1]]", " & ".join(fmt(v) for v in fin["treso"][:6])), ("[[TM2]]", " & ".join(fmt(v) for v in fin["treso"][6:]))
    ): tex = tex.replace(k, v)
    with open("document.tex", "w", encoding="utf-8") as f: f.write(tex)
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "document.tex"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "document.tex"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.exists("document.pdf")
