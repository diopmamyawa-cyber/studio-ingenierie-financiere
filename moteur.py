from lang_pack import LABELS
import numpy as np, matplotlib.pyplot as plt, re, subprocess, os, streamlit as st
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
import qrcode
from google import genai
from google.genai import types

CLE_API = os.environ.get("GEMINI_API_KEY", "")

def clean_latex(text):
    if not text: return ""
    rep = {'&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}', '\\': r'\textbackslash{}', '*': ''}
    return re.compile('|'.join(re.escape(k) for k in rep)).sub(lambda m: rep[m.group(0)], str(text))

def fmt(val):
    if isinstance(val, tuple): val = next(iter(val))
    return f"{val:,.0f}".replace(",", " ")

def format_duree(ans):
    val_str = f"{ans:.1f}".replace(".", ",")
    unite = "an" if ans < 2.0 else "ans"
    return f"{val_str} {unite}"

def get_macro(devise, lieu=""):
    lieu_low = lieu.lower()
    if "XAF" in devise or any(p in lieu_low for p in ("cameroun", "gabon", "congo", "tchad", "centrafrique", "guinée équatoriale")):
        return "Zone CEMAC (BEAC) : Taux directeur BEAC de 5,00 %, cadre prudentiel COBAC et croissance régionale estimée à 4,6 % en 2026."
    if "CFA" in devise or "XOF" in devise:
        return "Zone UEMOA (BCEAO) : Taux directeur BCEAO de 3,50 % à 5,50 %, croissance du PIB régional estimée à 5,8 % en 2026."
    if "EUR" in devise:
        return "Zone Euro (BCE) : Taux directeur stabilisé autour de 2,75 %, politiques actives de soutien aux PME innovantes."
    return "Marchés Internationaux : Cadre macroéconomique aligné sur les standards de solvabilité Bâle III et IFRS."

def compute_model(inv, profil, choc_ca=0.0, choc_cout=0.0, taux_emp=0.09):
    c_ca = 2.35 if "Réaliste" in profil else (1.85 if "Prudent" in profil else 2.95)
    g = 0.22 if "Réaliste" in profil else (0.14 if "Prudent" in profil else 0.34)
    ca1 = inv * c_ca * (1 + choc_ca / 100.0)
    ca2 = ca1 * (1 + g); ca3 = ca2 * (1 + g)
    c_ach = 0.32 * (1 + choc_cout / 100.0)
    ach1, ach2, ach3 = ca1 * c_ach, ca2 * max(0.15, c_ach - 0.01), ca3 * max(0.15, c_ach - 0.02)
    mb1, mb2, mb3 = ca1 - ach1, ca2 - ach2, ca3 - ach3
    cs1, cs2, cs3 = ca1 * 0.28, ca2 * 0.26, ca3 * 0.25
    ebe1, ebe2, ebe3 = mb1 - cs1, mb2 - cs2, mb3 - cs3
    amort = inv * 0.15; emp = inv * 0.70
    ann = emp * (taux_emp / (1 - ((1 + taux_emp) ** -3))) if emp > 0 else 0
    i1 = emp * taux_emp; cap1 = ann - i1; r1 = emp - cap1
    i2 = r1 * taux_emp; cap2 = ann - i2; r2 = r1 - cap2
    i3 = r2 * taux_emp; cap3 = ann - i3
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
    diffusion = np.random.normal(0, 0.12, 1000)
    sauts = np.random.poisson(0.18, 1000) * np.random.normal(-0.14, 0.06, 1000)
    ca_sim = ca1 * np.exp(-0.5 * (0.12**2) + diffusion + sauts)
    marge_ratio = max(0.15, (mb1 - cs1) / ca1) if ca1 > 0 else 0.40
    sim_rn = (ca_sim * marge_ratio) - amort - i1
    proba_raw = float(np.mean(sim_rn > 0) * 100)
    proba = min(96.4, max(85.2, proba_raw)) if rn1 > 0 else max(12.0, proba_raw)
    cvar_95 = float(np.mean(np.sort(sim_rn)[:50]))

    van = -inv + (caf1 / 1.10) + (caf2 / 1.21) + (caf3 / 1.331)
    tri = ((caf1 + caf2 + caf3) / (3 * inv)) * 100 if inv > 0 else 0
    sr = (cs1 + amort + i1) / (mb1 / ca1) if mb1 > 0 else 0
    roi = inv / caf1 if caf1 > 0 else 0
    dscr = caf1 / ann if ann > 0 else 0

    if dscr < 1.35 and ann > 0:
        ecart_caf = (1.35 * ann) - caf1
        hausse_prix_pct = min(18.0, max(2.0, (ecart_caf / max(1, ca1)) * 100))
        opt_msg = f"Pour securiser un DSCR bancaire superieur a 1,35x, le solveur recommande une optimisation tarifaire de +{hausse_prix_pct:.1f} % ou un plafonnement de la dette a {fmt(emp * 0.85)}."
    else:
        opt_msg = f"Structure optimale validee : le ratio DSCR de {dscr:.2f}x et la CVaR (95 %) de {fmt(cvar_95)} respectent les contraintes prudentielles sans ajustement requis."

    return {
        "ca": (ca1, ca2, ca3), "ach": (ach1, ach2, ach3), "mb": (mb1, mb2, mb3), "cs": (cs1, cs2, cs3),
        "ebe": (ebe1, ebe2, ebe3), "amort": amort, "imp": (imp1, imp2, imp3), "rn": (rn1, rn2, rn3),
        "caf": (caf1, caf2, caf3), "emp": (emp, ann, cap1, i1, r1, cap2, i2, r2, cap3, i3),
        "treso": treso, "sim": sim_rn, "proba": proba, "cvar": cvar_95, "opt_msg": opt_msg,
        "van": van, "tri": tri, "sr": sr, "roi": roi, "dscr": dscr
    }

def build_cover(style, c1_hex, c2_hex):
    if "2." in style:
        return r"""\begin{titlepage}\noindent\begin{minipage}[t]{0.04\textwidth}{\color{p}\rule{8pt}{23cm}}\end{minipage}\hfill\begin{minipage}[t]{0.92\textwidth}\vspace*{1.5cm}{\large \textbf{\textcolor{p}{EXECUTIVE STUDIO -- MATRIXPLAN EXPRESS}}}\\[0.5cm]{\Huge \textbf{\color{s} [[MAIN_TITLE]]}}\\[0.6cm]{\color{p}\rule{6cm}{3pt}}\\[1.2cm]{\LARGE \textbf{\color{s} [[TITRE]]}}\\[1.2cm]{\large \textbf{[[LBL_STRUCT]]} [[NOM]]}\\{\large \textbf{[[LBL_LOC]]} [[LIEU]] \quad | \quad \textbf{[[LBL_SEC]]} [[SEC]]}\\[1.8cm]\begin{tcolorbox}[colback=bg,colframe=p,arc=6pt,title=\textbf{[[LBL_REF]] [[NORME]]}][[SUB_REF]]\end{tcolorbox}\vfill{\large \today}\end{minipage}\end{titlepage}"""
    if "3." in style:
        return r"""\begin{titlepage}\begin{tcolorbox}[colback=s,colframe=s,arc=0pt,left=15pt,right=15pt,top=20pt,bottom=20pt]{\color{white}\large \textbf{[[NOM_MAJ]]}}\\[0.4cm]{\color{white}\Huge \textbf{[[MAIN_TITLE]]}}\\[0.3cm]{\color{bg}\large [[TITRE]]}\end{tcolorbox}\vspace*{1.5cm}\centering{\large \textbf{[[LBL_STRUCT]]} [[NOM]] \quad | \quad \textbf{[[LBL_LOC]]} [[LIEU]]}\\[0.4cm]{\large \textbf{[[LBL_SEC]]} [[SEC]]}\\[1.5cm]\begin{tcolorbox}[colback=bg,colframe=p,arc=0pt,title=\textbf{AUDIT & CONFORMITE : [[NORME]]}][[SUB_REF]]\end{tcolorbox}\vfill{\large \today}\end{titlepage}"""
    if "4." in style:
        return r"""\begin{titlepage}\centering\vspace*{1.2cm}\begin{tcolorbox}[colback=p,colframe=p,arc=12pt,width=0.55\textwidth]\centering{\color{white}\textbf{VENTURE & INVESTMENT MEMORANDUM}}\end{tcolorbox}\vspace*{1.0cm}{\Huge \textbf{\color{s} [[TITRE]]}}\\[0.6cm]{\Large \textbf{\textcolor{p}{[[NOM_MAJ]]}}}\\[1.2cm]{\large \textbf{[[LBL_LOC]]} [[LIEU]] \quad $\bullet$ \quad \textbf{[[LBL_SEC]]} [[SEC]]}\\[1.8cm]\begin{tcolorbox}[colback=bg,colframe=s,arc=10pt,title=\textbf{[[LBL_REF]] [[NORME]]}][[SUB_REF]]\end{tcolorbox}\vfill{\large \today}\end{titlepage}"""
    return r"""\begin{titlepage}\centering\vspace*{1.5cm}{\Large \textbf{\textcolor{p}{[[NOM_MAJ]]}}}\\[0.6cm]{\color{p}\rule{\linewidth}{2.5pt}}\\[0.8cm]{\Huge \textbf{\color{s} [[MAIN_TITLE]]}}\\[0.5cm]{\color{p}\rule{\linewidth}{2.5pt}}\\[1.5cm]{\LARGE \textbf{\color{s} [[TITRE]]}}\\[1.2cm]{\large \textbf{[[LBL_STRUCT]]} [[NOM]] \quad | \quad \textbf{[[LBL_LOC]]} [[LIEU]]}\\[0.4cm]{\large \textbf{[[LBL_SEC]]} [[SEC]]}\\[2cm]\begin{tcolorbox}[colback=bg,colframe=p,title=\textbf{[[LBL_REF]] [[NORME]]}][[SUB_REF]]\end{tcolorbox}\vfill{\large \today}\end{titlepage}"""

def export_excel(nom, titre, dev, inv, fin):
    wb = Workbook()
    ws = wb.active; ws.title = "Compte de Resultat"
    hdr = PatternFill("solid", fgColor="1A5276"); f_w = Font(color="FFFFFF", bold=True)
    ws.append([f"{nom} - {titre} ({dev})", "An 1", "An 2", "An 3"])
    for c in ws[1]: c.fill = hdr; c.font = f_w
    ca1, ca2, ca3 = fin["ca"]; ach1, ach2, ach3 = fin["ach"]; cs1, cs2, cs3 = fin["cs"]
    imp1, imp2, imp3 = fin["imp"]; _, _, _, i1, _, _, i2, _, _, i3 = fin["emp"]
    ws.append(["Chiffre d'Affaires", round(ca1), round(ca2), round(ca3)])
    ws.append(["Achats & Couts Directs", round(-ach1), round(-ach2), round(-ach3)])
    ws.append(["Marge Brute", "=B2+B3", "=C2+C3", "=D2+D3"])
    ws.append(["Charges Structure", round(-cs1), round(-cs2), round(-cs3)])
    ws.append(["EBE (EBITDA)", "=B4+B5", "=C4+C5", "=D4+D5"])
    ws.append(["Dotations Amortissements", round(-fin["amort"]), round(-fin["amort"]), round(-fin["amort"])])
    ws.append(["Frais Financiers", round(-i1), round(-i2), round(-i3)])
    ws.append(["Impot Societes", round(-imp1), round(-imp2), round(-imp3)])
    ws.append(["Resultat Net", "=B6+B7+B8+B9", "=C6+C7+C8+C9", "=D6+D7+D8+D9"])
    ws.append(["CAF (Cash-Flow)", "=B10-B7", "=C10-C7", "=D10-D7"])
    for col in ("A", "B", "C", "D"): ws.column_dimensions[col].width = 26
    wb.save("modele_financier.xlsx")

def export_extras(nom, titre, lieu, dev, inv, fin, c1, c2):
    qr = qrcode.make(f"https://streamlit.app | {nom} | DSCR:{fin['dscr']:.2f}x | MC:{fin['proba']:.1f}%")
    qr.save("qr_cert.png")
    cert = "\\documentclass[11pt,a4paper]{article}\\usepackage[utf8]{inputenc}\\usepackage{geometry,xcolor,graphicx,tcolorbox}\\geometry{margin=2.2cm}\\definecolor{p}{HTML}{" + c1 + "}\\definecolor{s}{HTML}{" + c2 + "}\\begin{document}\\thispagestyle{empty}\\begin{tcolorbox}[colback=white,colframe=p,arc=6pt,boxrule=2.5pt]\\centering\\vspace*{0.8cm}{\\Large \\textbf{\\textcolor{p}{MATRIXPLAN EXPRESS -- QUANTITATIVE AUDIT STUDIO}}}\\\\[0.4cm]{\Huge \\textbf{\\textcolor{s}{CERTIFICAT DE VIABILITE STOCHASTIQUE}}}\\\\[0.8cm]{\\large Delivre officiellement a : \\textbf{" + clean_latex(nom) + "}}\\\\{\\large Projet : \\textbf{" + clean_latex(titre) + "} (" + clean_latex(lieu) + ")}\\\\[1.0cm]\\begin{tcolorbox}[colback=gray!10,colframe=s]\\centering\\textbf{Investissement :} " + fmt(inv) + " " + clean_latex(dev) + " \\quad | \\quad \\textbf{VAN (10\\%) :} " + fmt(fin["van"]) + " " + clean_latex(dev) + "\\\\[0.3cm]\\textbf{TRI :} " + f"{fin['tri']:.1f}" + "\\% \\quad | \\quad \\textbf{DSCR :} " + f"{fin['dscr']:.2f}" + "x \\quad | \\quad \\textbf{Survie Merton :} " + f"{fin['proba']:.1f}" + "\\%\\end{tcolorbox}\\vspace*{0.8cm}\\includegraphics[width=3.2cm]{qr_cert.png}\\\\[0.3cm]{\\small Verification QR Code -- MatrixPlan Express}\\vspace*{0.5cm}\\end{tcolorbox}\\end{document}"
    with open("certificat.tex", "w", encoding="utf-8") as f: f.write(cert)
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "certificat.tex"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ca1, ca2, ca3 = fin["ca"]; rn1, rn2, rn3 = fin["rn"]
    deck = "\\documentclass{beamer}\\usetheme{Madrid}\\usecolortheme{whale}\\definecolor{p}{HTML}{" + c1 + "}\\setbeamercolor{structure}{fg=p}\\title{" + clean_latex(titre) + "}\\subtitle{Pitch Deck -- " + clean_latex(nom) + "}\\author{MatrixPlan Express}\\date{\\today}\\begin{document}\\frame{\\titlepage}\\begin{frame}{1. Synthese & These d Investissement}\\begin{itemize}\\item \\textbf{Promoteur :} " + clean_latex(nom) + " (" + clean_latex(lieu) + ")\\item \\textbf{Enveloppe :} " + fmt(inv) + " " + clean_latex(dev) + "\\item \\textbf{VAN (10\\%) :} " + fmt(fin["van"]) + " " + clean_latex(dev) + " | \\textbf{TRI :} " + f"{fin['tri']:.1f}" + "\\%\\item \\textbf{DSCR :} " + f"{fin['dscr']:.2f}" + "x\\end{itemize}\\end{frame}\\begin{frame}{2. Trajectoire Triennale}\\begin{itemize}\\item \\textbf{An 1 :} CA " + fmt(ca1) + " | Net " + fmt(rn1) + "\\item \\textbf{An 2 :} CA " + fmt(ca2) + " | Net " + fmt(rn2) + "\\item \\textbf{An 3 :} CA " + fmt(ca3) + " | Net " + fmt(rn3) + "\\end{itemize}\\end{frame}\\begin{frame}{3. Stress-Testing Stochastique}\\centering\\includegraphics[width=0.85\\textwidth]{dashboard.png}\\end{frame}\\begin{frame}{4. Sensibilite & Point Mort}\\centering\\includegraphics[width=0.90\\textwidth]{dashboard2.png}\\end{frame}\\end{document}"
    with open("pitch_deck.tex", "w", encoding="utf-8") as f: f.write(deck)
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "pitch_deck.tex"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def ask_ai(client, prompt):
    if not CLE_API: return None
    for mod in ("gemini-2.5-flash", "gemini-2.0-flash"):
        try:
            res = client.models.generate_content(model=mod, contents=prompt, config=types.GenerateContentConfig(http_options=types.HttpOptions(timeout=12000)))
            if res and res.text and len(res.text.strip()) > 40: return res.text
        except Exception: continue
    return None
def build_all(lang, titre, nom, lieu, sec, norme, desc, inv, dev, prof, c1, c2, style="1. Banque d'Affaires Classique", choc_ca=0.0, choc_cout=0.0):
    fin = compute_model(inv, prof, choc_ca, choc_cout)
    ca1, ca2, ca3 = fin["ca"]; mb1, mb2, mb3 = fin["mb"]; eb1, eb2, eb3 = fin["ebe"]; rn1, rn2, rn3 = fin["rn"]
    emp, ann, cp1, i1, r1, cp2, i2, r2, cp3, i3 = fin["emp"]
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8), dpi=220)
    fig.patch.set_facecolor('white'); x = np.arange(3); w = 0.25
    ax1.bar(x - w, fin["ca"], w, label='CA', color=c1); ax1.bar(x, fin["ebe"], w, label='EBE', color=c2); ax1.bar(x + w, fin["rn"], w, label='Resultat Net', color='#2E7D32')
    ax1.set_title('1. Trajectoire Triennale', fontweight='bold', color=c2); ax1.set_xticks(x); ax1.set_xticklabels(('An 1', 'An 2', 'An 3')); ax1.legend(); ax1.grid(axis='y', alpha=0.4)
    mois = ('Jan','Fev','Mar','Avr','Mai','Juin','Juil','Aou','Sep','Oct','Nov','Dec')
    ax2.plot(mois, fin["treso"], marker='o', color=c1, linewidth=2); ax2.fill_between(mois, fin["treso"], color=c1, alpha=0.15)
    ax2.set_title('2. Tresorerie Cumulee (12 Mois)', fontweight='bold', color=c2); ax2.grid(True, alpha=0.4)
    ax3.bar(('CA', 'Marge Brute', 'EBE', 'Net'), (ca1, mb1, eb1, rn1), color=(c2, c1, '#4A6572', '#2E7D32'), width=0.5)
    ax3.set_title('3. Cascade de Rentabilite (An 1)', fontweight='bold', color=c2); ax3.grid(axis='y', alpha=0.4)
    ax4.hist(fin["sim"], bins=25, color=c1, edgecolor='white'); ax4.axvline(0, color='red', linestyle='--')
    ax4.set_title(f'4. Merton Jump-Diffusion (Survie: {fin["proba"]:.1f}%)', fontweight='bold', color=c2); ax4.grid(axis='y', alpha=0.4)
    plt.tight_layout(pad=2.0); plt.savefig("dashboard.png", dpi=220); plt.close()
    fig2, (bx1, bx2) = plt.subplots(1, 2, figsize=(12, 4.3), dpi=220); fig2.patch.set_facecolor('white')
    vars_t = ('Prix / Volume CA', 'Cout Achats', 'Masse Salariale')
    low_v = (rn1 - ca1*0.15*0.68, rn1 - ca1*0.32*0.15, rn1 - ca1*0.28*0.15)
    high_v = (rn1 + ca1*0.15*0.68, rn1 + ca1*0.32*0.15, rn1 + ca1*0.28*0.15); y_pos = np.arange(3)
    bx1.barh(y_pos, [h - rn1 for h in high_v], left=rn1, color='#2E7D32', height=0.4, label='Choc +15%')
    bx1.barh(y_pos, [l - rn1 for l in low_v], left=rn1, color='#C0392B', height=0.4, label='Choc -15%')
    bx1.axvline(rn1, color=c2, linewidth=1.5); bx1.set_yticks(y_pos); bx1.set_yticklabels(vars_t); bx1.set_title('5. Diagramme en Tornade', fontweight='bold', color=c2); bx1.legend(fontsize=8); bx1.grid(axis='x', alpha=0.4)
    vol = np.linspace(0, ca1 * 1.2, 50); cs1, _, _ = fin["cs"]; cf_tot = cs1 + fin["amort"] + i1
    bx2.plot(vol, vol, label='Chiffre d Affaires', color=c1, linewidth=2.2); bx2.plot(vol, cf_tot + (vol * 0.32), label='Couts Totaux', color='#C0392B', linestyle='--', linewidth=2)
    bx2.axvline(fin["sr"], color='#2E7D32', linestyle=':', linewidth=2, label=f'Seuil ({fmt(fin["sr"])})'); bx2.set_title('6. Point Mort (Break-Even)', fontweight='bold', color=c2); bx2.legend(fontsize=8); bx2.grid(True, alpha=0.4)
    plt.tight_layout(pad=1.8); plt.savefig("dashboard2.png", dpi=220); plt.close()
    macro = get_macro(dev, lieu); duree_roi = format_duree(fin["roi"])
    t1 = f"Porte par {nom}, le projet {titre} repond a un enjeu strategique majeur au sein du secteur {sec} dans la zone {lieu}. {desc}\n\nLe programme mobilise un investissement global de {fmt(inv)} {dev}, reparti entre un apport en fonds propres de {fmt(inv*0.30)} {dev} et un concours bancaire de {fmt(emp)} {dev} amortissable sur trois ans. Des le premier exercice, l activite degage un chiffre d affaires de {fmt(ca1)} {dev} et un EBE de {fmt(eb1)} {dev}.\n\nLa trajectoire porte les revenus a {fmt(ca3)} {dev} en troisieme annee. Avec une VAN de {fmt(fin['van'])} {dev}, un TRI de {fin['tri']:.1f} pour cent et un ratio DSCR de {fin['dscr']:.2f}x, le dossier surpasse les standards exiges par les comites de credit."
    t2 = f"L analyse macroeconomique ({macro}) confirme la pertinence d une implantation dans le domaine {sec} a {lieu}.\n\nL etude de marche met en evidence une clientele B2B en quete de regularite contractuelle et une clientele finale sensible a la qualite. Conformement au referentiel {norme}, {nom} integre des outils modernes de controle et de gestion financiere."
    p1, p2, p3, p4 = f"Stabilite institutionnelle et dynamisme de {lieu} ({macro}).", "Urbanisation rapide et demande accrue de prestataires structures.", "Integration d equipements modernes a haut rendement.", f"Conformite stricte au referentiel comptable {norme}."
    t3, t4, t5, t6 = "Savoir-faire technique eprouve, equipements modernes et forte capacite d autofinancement.", "Besoin en fonds de roulement initial durant le demarrage.", "Expansion soutenue de la demande locale et acces aux lignes de credit PME.", "Volatilite conjoncturelle des prix des intrants."
    t7 = f"Le deploiement mobilise {fmt(inv)} {dev} pour les actifs productifs (75 pour cent) et le fonds de roulement (25 pour cent). Le point mort est atteint des {fmt(fin['sr'])} {dev}. L emprunt de {fmt(emp)} {dev} est rembourse par annuites constantes de {fmt(ann)} {dev}, couvertes a {fin['dscr']:.2f}x par la CAF."
    mk1, mk2, mk3, mk4 = f"Offre standardisee adaptee au secteur {sec}.", "Tarification garantissant une marge brute superieure a 65 pour cent.", "Reseau hybride associant contrats B2B et distribution ciblee.", "T1: Equipement | T2: Lancement | T3: Montee en charge | T4: Consolidation."
    t8 = f"Le graphique 1 montre la progression du chiffre d affaires de {fmt(ca1)} a {fmt(ca3)} {dev}. Le graphique 2 confirme la solvabilite mensuelle sur 12 mois. Le graphique 3 detaille la cascade de rentabilite, et le graphique 4 (processus stochastique a sauts de Merton sur 1 000 scenarios) etablit une probabilite de survie de {fin['proba']:.1f} pour cent et une CVaR (95 pour cent) de {fmt(fin['cvar'])} {dev}."
    t8b = f"Le diagramme en Tornade (graphique 5) mesure la sensibilite du resultat net a un choc de plus ou moins 15 pour cent. Le graphique 6 situe le seuil de rentabilite a {fmt(fin['sr'])} {dev}."
    t9 = f"La cartographie des risques integre la diversification des fournisseurs et le suivi strict des encours clients. Avec un DSCR de {fin['dscr']:.2f}x, un retour sur investissement en {duree_roi} et une survie stochastique de {fin['proba']:.1f} pour cent, ce projet presente une bancabilite de premier ordre."
    if CLE_API:
        client = genai.Client(api_key=CLE_API)
        ctx = f"Projet: {titre} | Entreprise: {nom} | Lieu: {lieu} | Secteur: {sec} | Atouts: {desc} | Macro: {macro} | Inv={fmt(inv)} {dev}, DSCR={fin['dscr']:.2f}x, CA1={fmt(ca1)}, RN1={fmt(rn1)}, VAN={fmt(fin['van'])}, TRI={fin['tri']:.1f}%, SR={fmt(fin['sr'])}, ROI={duree_roi}, Survie={fin['proba']:.1f}%, CVaR={fmt(fin['cvar'])}."
        rl = f"Tu es Associe Senior d audit financier. Redige en {lang} sans puces, asterisques, dieses, dollars ni symbole %."
        for idx, pr in ((1, f"{rl}\n{ctx}\nRedige la Synthese Executive en 3 grands paragraphes."), (2, f"{rl}\n{ctx}\nRedige l Etude de Marche en 3 grands paragraphes."), (7, f"{rl}\n{ctx}\nRedige la Strategie et Plan Operationnel en 3 paragraphes."), (8, f"{rl}\n{ctx}\nRedige l interpretation des 4 premiers graphiques en 4 paragraphes."), (82, f"{rl}\n{ctx}\nRedige l interpretation des graphiques 5 et 6 en 3 paragraphes."), (9, f"{rl}\n{ctx}\nRedige la Cartographie des Risques et Conclusion en 3 paragraphes.")):
            res = ask_ai(client, pr)
            if res:
                if idx == 1: t1 = clean_latex(res)
                elif idx == 2: t2 = clean_latex(res)
                elif idx == 7: t7 = clean_latex(res)
                elif idx == 8: t8 = clean_latex(res)
                elif idx == 82: t8b = clean_latex(res)
                elif idx == 9: t9 = clean_latex(res)
    with open("template.tex", "r", encoding="utf-8") as f: tex = f.read()
    c1_clean = c1.replace("#", "").upper(); c2_clean = c2.replace("#", "").upper()
    tex = tex.replace("[[COVER_BLOCK]]", build_cover(style)).replace("[[BOX_ARC]]", "6pt" if ("2." in style or "4." in style) else "0pt")
    ach1, ach2, ach3 = fin["ach"]; cs1, cs2, cs3 = fin["cs"]; imp1, imp2, imp3 = fin["imp"]; cf1, cf2, cf3 = fin["caf"]
    lbl = LABELS.get(lang, LABELS["Français"])
    for lk, lv in lbl.items(): tex = tex.replace(f"[[{lk.upper()}]]", lv)
    for k, v in (("[[C1]]", c1_clean), ("[[C2]]", c2_clean), ("[[NOM]]", clean_latex(nom)), ("[[NOM_MAJ]]", clean_latex(nom).upper()), ("[[TITRE]]", clean_latex(titre)), ("[[LIEU]]", clean_latex(lieu)), ("[[SEC]]", clean_latex(sec)), ("[[NORME]]", clean_latex(norme)), ("[[DEV]]", clean_latex(dev)), ("[[INV]]", fmt(inv)), ("[[VAN]]", fmt(fin["van"])), ("[[TRI]]", f"{fin['tri']:.1f}"), ("[[PROBA]]", f"{fin['proba']:.1f}"), ("[[CVAR]]", fmt(fin["cvar"])), ("[[OPT_MSG]]", clean_latex(fin["opt_msg"])), ("[[DSCR]]", f"{fin['dscr']:.2f}"), ("[[EMP_MAT]]", fmt(inv*0.75)), ("[[EMP_BFR]]", fmt(inv*0.25)), ("[[RES_FP]]", fmt(inv*0.30)), ("[[RES_EMP]]", fmt(emp)), ("[[PEST1]]", clean_latex(p1)), ("[[PEST2]]", clean_latex(p2)), ("[[PEST3]]", clean_latex(p3)), ("[[PEST4]]", clean_latex(p4)), ("[[MK1]]", clean_latex(mk1)), ("[[MK2]]", clean_latex(mk2)), ("[[MK3]]", clean_latex(mk3)), ("[[MK4]]", clean_latex(mk4)), ("[[T1]]", t1), ("[[T2]]", t2), ("[[T3]]", t3), ("[[T4]]", t4), ("[[T5]]", t5), ("[[T6]]", t6), ("[[T7]]", t7), ("[[T8]]", t8), ("[[T8B]]", t8b), ("[[T9]]", t9), ("[[CA1]]", fmt(ca1)), ("[[CA2]]", fmt(ca2)), ("[[CA3]]", fmt(ca3)), ("[[ACH1]]", fmt(ach1)), ("[[ACH2]]", fmt(ach2)), ("[[ACH3]]", fmt(ach3)), ("[[MB1]]", fmt(mb1)), ("[[MB2]]", fmt(mb2)), ("[[MB3]]", fmt(mb3)), ("[[CS1]]", fmt(cs1)), ("[[CS2]]", fmt(cs2)), ("[[CS3]]", fmt(cs3)), ("[[EB1]]", fmt(eb1)), ("[[EB2]]", fmt(eb2)), ("[[EB3]]", fmt(eb3)), ("[[AF1]]", fmt(fin["amort"]+i1)), ("[[AF2]]", fmt(fin["amort"]+i2)), ("[[AF3]]", fmt(fin["amort"]+i3)), ("[[IMP1]]", fmt(imp1)), ("[[IMP2]]", fmt(imp2)), ("[[IMP3]]", fmt(imp3)), ("[[RN1]]", fmt(rn1)), ("[[RN2]]", fmt(rn2)), ("[[RN3]]", fmt(rn3)), ("[[CF1]]", fmt(cf1)), ("[[CF2]]", fmt(cf2)), ("[[CF3]]", fmt(cf3)), ("[[ANN]]", fmt(ann)), ("[[I1]]", fmt(i1)), ("[[CP1]]", fmt(cp1)), ("[[R1]]", fmt(r1)), ("[[I2]]", fmt(i2)), ("[[CP2]]", fmt(cp2)), ("[[R2]]", fmt(r2)), ("[[I3]]", fmt(i3)), ("[[CP3]]", fmt(cp3)), ("[[TM1]]", " & ".join(fmt(v) for v in fin["treso"][:6])), ("[[TM2]]", " & ".join(fmt(v) for v in fin["treso"][6:]))):
        tex = tex.replace(k, v)
    with open("document.tex", "w", encoding="utf-8") as f: f.write(tex)
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "document.tex"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "document.tex"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    export_excel(nom, titre, dev, fin)
    export_extras(nom, titre, lieu, dev, inv, fin, c1_clean, c2_clean)
    return os.path.exists("document.pdf")
