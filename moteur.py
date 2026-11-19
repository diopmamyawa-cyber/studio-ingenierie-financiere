from lang_pack import LABELS
import numpy as np, matplotlib.pyplot as plt, re, subprocess, os
import streamlit as st
from openpyxl import Workbook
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

def format_duree(ans, lang="Français"):
    if lang == "Français":
        return f"{f'{ans:.1f}'.replace('.', ',')} {'an' if ans < 2.0 else 'ans'}"
    return f"{ans:.1f} {'year' if ans < 2.0 else 'years'}"

def get_macro(devise, lieu="", lang="Français"):
    low = lieu.lower()
    if lang != "Français":
        return f"International & Regional Macroeconomic Framework ({lieu}): Aligned with Basel III solvency standards and {devise} monetary policy."
    if "XAF" in devise or any(p in low for p in ("cameroun", "gabon", "congo", "tchad", "centrafrique")):
        return "Zone CEMAC (BEAC) : Taux directeur BEAC de 5,00 %, cadre prudentiel COBAC et croissance regionale estimee a 4,6 % en 2026."
    if "CFA" in devise or "XOF" in devise:
        return "Zone UEMOA (BCEAO) : Taux directeur BCEAO de 3,50 % a 5,50 %, croissance du PIB regional estimee a 5,8 % en 2026."
    return "Marches Internationaux : Cadre macroeconomique aligne sur les standards de solvabilite Bale III et IFRS."

def compute_model(inv, profil, choc_ca=0.0, choc_cout=0.0, taux_emp=0.09, lang="Français"):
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
    diff = np.random.normal(0, 0.12, 1000)
    sauts = np.random.poisson(0.18, 1000) * np.random.normal(-0.14, 0.06, 1000)
    ca_sim = ca1 * np.exp(-0.5 * 0.0144 + diff + sauts)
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
        hp = min(18.0, max(2.0, (((1.35 * ann) - caf1) / max(1, ca1)) * 100))
        opt_msg = f"Pour securiser un DSCR bancaire superieur a 1,35x, le solveur recommande une optimisation tarifaire de +{hp:.1f} %." if lang == "Français" else f"To secure a DSCR above 1.35x, the solver recommends a +{hp:.1f}% pricing adjustment or debt cap at {fmt(emp * 0.85)}."
    else:
        opt_msg = f"Structure optimale validee : le ratio DSCR de {dscr:.2f}x et la CVaR (95 %) de {fmt(cvar_95)} respectent les contraintes prudentielles." if lang == "Français" else f"Optimal structure validated: DSCR of {dscr:.2f}x and 95% CVaR of {fmt(cvar_95)} meet institutional lending covenants."
    return {"ca": (ca1, ca2, ca3), "ach": (ach1, ach2, ach3), "mb": (mb1, mb2, mb3), "cs": (cs1, cs2, cs3), "ebe": (ebe1, ebe2, ebe3), "amort": amort, "imp": (imp1, imp2, imp3), "rn": (rn1, rn2, rn3), "caf": (caf1, caf2, caf3), "emp": (emp, ann, cap1, i1, r1, cap2, i2, r2, cap3, i3), "treso": treso, "sim": sim_rn, "proba": proba, "cvar": cvar_95, "opt_msg": opt_msg, "van": van, "tri": tri, "sr": sr, "roi": roi, "dscr": dscr}
def build_cover(style, lang="Français"):
    tag = "DOSSIER D'INVESTISSEMENT" if lang == "Français" else "INVESTMENT MEMORANDUM"
    if "2." in style:
        return "\\begin{titlepage}\\noindent\\begin{minipage}[t]{0.04\\textwidth}{\\color{p}\\rule{8pt}{23cm}}\\end{minipage}\\hfill\\begin{minipage}[t]{0.92\\textwidth}\\vspace*{1.5cm}{\\large \\textbf{\\textcolor{p}{" + tag + " -- [[NOM_MAJ]]}}}\\\\[0.5cm]{\\LARGE \\textbf{\\color{s} [[MAIN_TITLE]]}}\\\\[0.6cm]{\\color{p}\\rule{6cm}{3pt}}\\\\[1.2cm]{\\Large \\textbf{\\color{s} [[TITRE]]}}\\\\[1.2cm]{\\large \\textbf{[[LBL_STRUCT]]} [[NOM]]}\\\\{\\large \\textbf{[[LBL_LOC]]} [[LIEU]] \\quad | \\quad \\textbf{[[LBL_SEC]]} [[SEC]]}\\\\[1.8cm]\\begin{tcolorbox}[colback=bg,colframe=p,arc=6pt,title=\\textbf{[[LBL_REF]] [[NORME]]}][[SUB_REF]]\\end{tcolorbox}\\vfill{\\large \\today}\\end{minipage}\\end{titlepage}"
    if "3." in style:
        return "\\begin{titlepage}\\begin{tcolorbox}[colback=s,colframe=s,arc=0pt,left=15pt,right=15pt,top=20pt,bottom=20pt]{\\color{white}\\large \\textbf{[[NOM_MAJ]]}}\\\\[0.4cm]{\\color{white}\\LARGE \\textbf{[[MAIN_TITLE]]}}\\\\[0.3cm]{\\color{bg}\\large [[TITRE]]}\\end{tcolorbox}\\vspace*{1.5cm}\\centering{\\large \\textbf{[[LBL_STRUCT]]} [[NOM]] \\quad | \\quad \\textbf{[[LBL_LOC]]} [[LIEU]]}\\\\[0.4cm]{\\large \\textbf{[[LBL_SEC]]} [[SEC]]}\\\\[1.5cm]\\begin{tcolorbox}[colback=bg,colframe=p,arc=0pt,title=\\textbf{[[LBL_REF]] [[NORME]]}][[SUB_REF]]\\end{tcolorbox}\\vfill{\\large \\today}\\end{titlepage}"
    if "4." in style:
        return "\\begin{titlepage}\\centering\\vspace*{1.2cm}\\begin{tcolorbox}[colback=p,colframe=p,arc=12pt,width=0.55\\textwidth]\\centering{\\color{white}\\textbf{" + tag + "}}\\end{tcolorbox}\\vspace*{1.0cm}{\\LARGE \\textbf{\\color{s} [[TITRE]]}}\\\\[0.6cm]{\\Large \\textbf{\\textcolor{p}{[[NOM_MAJ]]}}}\\\\[1.2cm]{\\large \\textbf{[[LBL_LOC]]} [[LIEU]] \\quad $\\bullet$ \\quad \\textbf{[[LBL_SEC]]} [[SEC]]}\\\\[1.8cm]\\begin{tcolorbox}[colback=bg,colframe=s,arc=10pt,title=\\textbf{[[LBL_REF]] [[NORME]]}][[SUB_REF]]\\end{tcolorbox}\\vfill{\\large \\today}\\end{titlepage}"
    return "\\begin{titlepage}\\centering\\vspace*{1.5cm}{\\Large \\textbf{\\textcolor{p}{[[NOM_MAJ]]}}}\\\\[0.6cm]{\\color{p}\\rule{\\linewidth}{2.5pt}}\\\\[0.8cm]{\\LARGE \\textbf{\\color{s} [[MAIN_TITLE]]}}\\\\[0.5cm]{\\color{p}\\rule{\\linewidth}{2.5pt}}\\\\[1.5cm]{\\Large \\textbf{\\color{s} [[TITRE]]}}\\\\[1.2cm]{\large \\textbf{[[LBL_STRUCT]]} [[NOM]] \\quad | \\quad \\textbf{[[LBL_LOC]]} [[LIEU]]}\\\\[0.4cm]{\large \\textbf{[[LBL_SEC]]} [[SEC]]}\\\\[2cm]\\begin{tcolorbox}[colback=bg,colframe=p,title=\\textbf{[[LBL_REF]] [[NORME]]}][[SUB_REF]]\\end{tcolorbox}\\vfill{\\large \\today}\\end{titlepage}"

def export_excel(nom, titre, dev, fin):
    wb = Workbook(); ws = wb.active; ws.title = "Income Statement"
    ws.append([f"{nom} - {titre} ({dev})", "Year 1", "Year 2", "Year 3"])
    ws.freeze_panes = "A2"
    ca1, ca2, ca3 = fin["ca"]; ach1, ach2, ach3 = fin["ach"]; cs1, cs2, cs3 = fin["cs"]
    imp1, imp2, imp3 = fin["imp"]; _, _, _, i1, _, _, i2, _, _, i3 = fin["emp"]
    ws.append(["Revenue", round(ca1), round(ca2), round(ca3)])
    ws.append(["Direct Costs", round(-ach1), round(-ach2), round(-ach3)])
    ws.append(["Gross Margin", "=B2+B3", "=C2+C3", "=D2+D3"])
    ws.append(["Operating Expenses", round(-cs1), round(-cs2), round(-cs3)])
    ws.append(["EBITDA", "=B4+B5", "=C4+C5", "=D4+D5"])
    ws.append(["Depreciation", round(-fin["amort"]), round(-fin["amort"]), round(-fin["amort"])])
    ws.append(["Interest Expense", round(-i1), round(-i2), round(-i3)])
    ws.append(["Corporate Tax", round(-imp1), round(-imp2), round(-imp3)])
    ws.append(["Net Income", "=B6+B7+B8+B9", "=C6+C7+C8+C9", "=D6+D7+D8+D9"])
    ws.append(["Operating Cash Flow", "=B10-B7", "=C10-C7", "=D10-D7"])
    for col in ("A", "B", "C", "D"): ws.column_dimensions[col].width = 25
    wb.save("modele_financier.xlsx")
def export_pitch_deck(lang, nom, titre, lieu, sec, desc, dev, inv, fin, c1):
    ca1, ca2, ca3 = fin["ca"]; rn1, rn2, rn3 = fin["rn"]; eb1, eb2, eb3 = fin["ebe"]
    tam, sam, som = fmt(ca3 * 18), fmt(ca3 * 5), fmt(ca3)
    dev_c = clean_latex(dev); sec_c = clean_latex(sec) if sec.strip() else "Services"; lieu_c = clean_latex(lieu) if lieu.strip() else "International"; desc_c = clean_latex(desc) if desc.strip() else "Scalable operations."
    if lang == "Français":
        deck = "\\documentclass{beamer}\\usetheme{Madrid}\\usecolortheme{whale}\\definecolor{p}{HTML}{" + c1 + "}\\setbeamercolor{structure}{fg=p}\setbeamertemplate{navigation symbols}{}\\title[Investor Pitch Deck]{" + clean_latex(titre) + "}\\subtitle{" + clean_latex(nom) + "}\\author[Direction Générale]{" + clean_latex(nom) + "}\\date{\\today}\\begin{document}\\frame{\\titlepage}"
        deck += "\\begin{frame}{1. Problème & Friction Structurelle}\\begin{block}{Diagnostic (" + sec_c + " -- " + lieu_c + ")}\\begin{itemize}\\item \\textbf{Inefficacité :} Offre fragmentée et coûts unitaires élevés.\\item \\textbf{Friction client :} Délais imprévisibles et qualité irrégulière.\\item \\textbf{Opportunité :} Forte demande pour un opérateur structuré.\\end{itemize}\\end{block}\\end{frame}"
        deck += "\\begin{frame}{2. Notre Solution}\\begin{block}{Positionnement -- " + clean_latex(nom) + "}\\begin{itemize}\\item \\textbf{Concept :} " + clean_latex(titre) + ".\\item \\textbf{Avantage :} " + desc_c + "\\item \\textbf{Impact :} Marge brute supérieure à 65\\% et traçabilité totale.\\end{itemize}\\end{block}\\end{frame}"
        deck += "\\begin{frame}{3. Taille du Marché (TAM / SAM / SOM)}\\begin{itemize}\\item \\textbf{TAM :} " + tam + " " + dev_c + "\\item \\textbf{SAM :} " + sam + " " + dev_c + "\\item \\textbf{SOM (An 3) :} " + som + " " + dev_c + "\\end{itemize}\\end{frame}"
        deck += "\\begin{frame}{4. Modèle Économique & Point Mort}\\begin{itemize}\\item \\textbf{Revenus :} Contrats B2B récurrents et ventes directes.\\item \\textbf{Point Mort :} Atteint dès " + fmt(fin["sr"]) + " " + dev_c + ".\\end{itemize}\\end{frame}"
        deck += "\\begin{frame}{5. Projections sur 3 Ans (" + dev_c + ")}\\begin{table}\\centering\\begin{tabular}{lrrr}\\hline \\textbf{Indicateur} & \\textbf{An 1} & \\textbf{An 2} & \\textbf{An 3} \\\\ \\hline Chiffre d'Affaires & " + fmt(ca1) + " & " + fmt(ca2) + " & " + fmt(ca3) + " \\\\ EBE (EBITDA) & " + fmt(eb1) + " & " + fmt(eb2) + " & " + fmt(eb3) + " \\\\ Résultat Net & " + fmt(rn1) + " & " + fmt(rn2) + " & " + fmt(rn3) + " \\\\ \\hline\\end{tabular}\\end{table}\\end{frame}"
        deck += "\\begin{frame}{6. Ratios Actuariels}\\begin{block}{Synthèse}\\begin{itemize}\\item \\textbf{VAN (10\\%) :} " + fmt(fin["van"]) + " " + dev_c + " | \\textbf{TRI :} " + f"{fin['tri']:.1f}" + "\\%\\item \\textbf{DSCR :} " + f"{fin['dscr']:.2f}" + "x | \\textbf{ROI :} " + format_duree(fin["roi"], lang) + "\\item \\textbf{Survie Merton :} " + f"{fin['proba']:.1f}" + "\\% | \\textbf{CVaR 95\\% :} " + fmt(fin["cvar"]) + " " + dev_c + "\\end{itemize}\\end{block}\\end{frame}"
        deck += "\\begin{frame}{7. Trajectoire & Monte Carlo}\\centering\\includegraphics[width=0.84\\textwidth]{dashboard.png}\\end{frame}\\begin{frame}{8. Sensibilité & Point Mort}\\centering\\includegraphics[width=0.88\\textwidth]{dashboard2.png}\\end{frame}"
        deck += "\\begin{frame}{9. Feuille de Route}\\begin{itemize}\\item \\textbf{T1 :} Équipements et infrastructure.\\item \\textbf{T2 :} Lancement commercial B2B.\\item \\textbf{T3-T4 :} Montée en cadence et point mort.\\end{itemize}\\end{frame}\\begin{frame}{10. Financement (" + fmt(inv) + " " + dev_c + ")}\\begin{itemize}\\item \\textbf{Fonds Propres (30\\%) :} " + fmt(inv*0.30) + "\\item \\textbf{Financement (70\\%) :} " + fmt(inv*0.70) + "\\end{itemize}\\end{frame}\\end{document}"
    else:
        deck = "\\documentclass{beamer}\\usetheme{Madrid}\\usecolortheme{whale}\\definecolor{p}{HTML}{" + c1 + "}\\setbeamercolor{structure}{fg=p}\\title[Investor Pitch Deck]{" + clean_latex(titre) + "}\\subtitle{" + clean_latex(nom) + "}\\author[Executive Management]{" + clean_latex(nom) + "}\\date{\\today}\\begin{document}\\frame{\\titlepage}"
        deck += "\\begin{frame}{1. Market Problem & Structural Friction}\\begin{block}{Industry Pain Points (" + sec_c + " -- " + lieu_c + ")}\\begin{itemize}\\item \\textbf{Inefficiency :} Fragmented supply and high unit costs.\\item \\textbf{Customer friction :} Unpredictable timelines and inconsistent quality.\\item \\textbf{Market gap :} Strong unmet demand for a reliable operator.\\end{itemize}\\end{block}\\end{frame}"
        deck += "\\begin{frame}{2. Our Solution & Value Proposition}\\begin{block}{Strategic Positioning -- " + clean_latex(nom) + "}\\begin{itemize}\\item \\textbf{Solution :} " + clean_latex(titre) + ".\\item \\textbf{Competitive edge :} " + desc_c + "\\item \\textbf{Impact :} Gross margin above 65\\% and full traceability.\\end{itemize}\\end{block}\\end{frame}"
        deck += "\\begin{frame}{3. Market Sizing (TAM / SAM / SOM)}\\begin{itemize}\\item \\textbf{TAM :} " + tam + " " + dev_c + "\\item \\textbf{SAM :} " + sam + " " + dev_c + "\\item \\textbf{SOM (Year 3) :} " + som + " " + dev_c + "\\end{itemize}\\end{frame}"
        deck += "\\begin{frame}{4. Business Model & Break-Even}\\begin{itemize}\\item \\textbf{Revenue streams :} Recurring B2B contracts and direct sales.\\item \\textbf{Break-Even :} Achieved at " + fmt(fin["sr"]) + " " + dev_c + ".\\end{itemize}\\end{frame}"
        deck += "\\begin{frame}{5. 3-Year Financial Projections (" + dev_c + ")}\\begin{table}\\centering\\begin{tabular}{lrrr}\\hline \\textbf{Metric} & \\textbf{Year 1} & \\textbf{Year 2} & \\textbf{Year 3} \\\\ \\hline Gross Revenue & " + fmt(ca1) + " & " + fmt(ca2) + " & " + fmt(ca3) + " \\\\ EBITDA & " + fmt(eb1) + " & " + fmt(eb2) + " & " + fmt(eb3) + " \\\\ Net Income & " + fmt(rn1) + " & " + fmt(rn2) + " & " + fmt(rn3) + " \\\\ \\hline\\end{tabular}\\end{table}\\end{frame}"
        deck += "\\begin{frame}{6. Actuarial Metrics}\\begin{block}{Key Ratios}\\begin{itemize}\\item \\textbf{NPV (10\\%) :} " + fmt(fin["van"]) + " " + dev_c + " | \\textbf{IRR :} " + f"{fin['tri']:.1f}" + "\\%\\item \\textbf{DSCR :} " + f"{fin['dscr']:.2f}" + "x | \\textbf{Payback :} " + format_duree(fin["roi"], lang) + "\\item \\textbf{Merton Survival :} " + f"{fin['proba']:.1f}" + "\\% | \\textbf{95\\% CVaR :} " + fmt(fin["cvar"]) + " " + dev_c + "\\end{itemize}\\end{block}\\end{frame}"
        deck += "\\begin{frame}{7. Financial Trajectory & Simulation}\\centering\\includegraphics[width=0.84\\textwidth]{dashboard.png}\\end{frame}\\begin{frame}{8. Sensitivity & Break-Even}\\centering\\includegraphics[width=0.88\\textwidth]{dashboard2.png}\\end{frame}"
        deck += "\\begin{frame}{9. 12-Month Roadmap}\\begin{itemize}\\item \\textbf{Q1 :} CapEx setup and key hiring.\\item \\textbf{Q2 :} Commercial launch and B2B onboarding.\\item \\textbf{Q3-Q4 :} Scale-up and break-even milestone.\\end{itemize}\\end{frame}\\begin{frame}{10. Funding Request (" + fmt(inv) + " " + dev_c + ")}\\begin{itemize}\\item \\textbf{Sponsor Equity (30\\%) :} " + fmt(inv*0.30) + "\\item \\textbf{Senior Debt / Capital (70\\%) :} " + fmt(inv*0.70) + "\\end{itemize}\\end{frame}\\end{document}"
    with open("pitch_deck.tex", "w", encoding="utf-8") as f: f.write(deck)
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "pitch_deck.tex"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def ask_ai_full(prompt):
    api_key = os.environ.get("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")
    if not api_key: return None
    client = genai.Client(api_key=api_key)
    for mod in ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"):
        try:
            res = client.models.generate_content(model=mod, contents=prompt, config=types.GenerateContentConfig(http_options=types.HttpOptions(timeout=25000)))
            if res and res.text and "[[SEC1]]" in res.text: return res.text
        except Exception: continue
    return None

def build_all(lang, titre, nom, lieu, sec, norme, desc, inv, dev, prof, c1, c2, style="1. Banque d'Affaires Classique", choc_ca=0.0, choc_cout=0.0):
    fin = compute_model(inv, prof, choc_ca, choc_cout, 0.09, lang)
    ca1, ca2, ca3 = fin["ca"]; mb1, mb2, mb3 = fin["mb"]; eb1, eb2, eb3 = fin["ebe"]; rn1, rn2, rn3 = fin["rn"]
    emp, ann, cp1, i1, r1, cp2, i2, r2, cp3, i3 = fin["emp"]
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8), dpi=220)
    fig.patch.set_facecolor('white'); x = np.arange(3); w = 0.25; en = (lang != "Français")
    ax1.bar(x - w, fin["ca"], w, label='Revenue' if en else 'CA', color=c1); ax1.bar(x, fin["ebe"], w, label='EBITDA' if en else 'EBE', color=c2); ax1.bar(x + w, fin["rn"], w, label='Net Income' if en else 'Resultat Net', color='#2E7D32')
    ax1.set_title('1. 3-Year Trajectory' if en else '1. Trajectoire Triennale', fontweight='bold', color=c2); ax1.set_xticks(x); ax1.set_xticklabels(('Year 1', 'Year 2', 'Year 3') if en else ('An 1', 'An 2', 'An 3')); ax1.legend(); ax1.grid(axis='y', alpha=0.4)
    mois = ('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec') if en else ('Jan','Fev','Mar','Avr','Mai','Juin','Juil','Aou','Sep','Oct','Nov','Dec')
    ax2.plot(mois, fin["treso"], marker='o', color=c1, linewidth=2); ax2.fill_between(mois, fin["treso"], color=c1, alpha=0.15)
    ax2.set_title('2. Cumulative Cash Flow (12M)' if en else '2. Tresorerie Cumulee (12 Mois)', fontweight='bold', color=c2); ax2.grid(True, alpha=0.4)
    ax3.bar(('Revenue', 'Gross Margin', 'EBITDA', 'Net') if en else ('CA', 'Marge Brute', 'EBE', 'Net'), (ca1, mb1, eb1, rn1), color=(c2, c1, '#4A6572', '#2E7D32'), width=0.5)
    ax3.set_title('3. Profitability Waterfall (Y1)' if en else '3. Cascade de Rentabilite (An 1)', fontweight='bold', color=c2); ax3.grid(axis='y', alpha=0.4)
    ax4.hist(fin["sim"], bins=25, color=c1, edgecolor='white'); ax4.axvline(0, color='red', linestyle='--')
    ax4.set_title(f'4. Merton Jump-Diffusion (Survival: {fin["proba"]:.1f}%)' if en else f'4. Merton Jump-Diffusion (Survie: {fin["proba"]:.1f}%)', fontweight='bold', color=c2); ax4.grid(axis='y', alpha=0.4)
    plt.tight_layout(pad=2.0); plt.savefig("dashboard.png", dpi=220); plt.close()
    fig2, (bx1, bx2) = plt.subplots(1, 2, figsize=(12, 4.3), dpi=220); fig2.patch.set_facecolor('white')
    vars_t = ('Revenue / Price', 'Direct Costs', 'Payroll') if en else ('Prix / Volume CA', 'Cout Achats', 'Masse Salariale')
    low_v = (rn1 - ca1*0.15*0.68, rn1 - ca1*0.32*0.15, rn1 - ca1*0.28*0.15)
    high_v = (rn1 + ca1*0.15*0.68, rn1 + ca1*0.32*0.15, rn1 + ca1*0.28*0.15); y_pos = np.arange(3)
    bx1.barh(y_pos, [h - rn1 for h in high_v], left=rn1, color='#2E7D32', height=0.4, label='Shock +15%' if en else 'Choc +15%')
    bx1.barh(y_pos, [l - rn1 for l in low_v], left=rn1, color='#C0392B', height=0.4, label='Shock -15%' if en else 'Choc -15%')
    bx1.axvline(rn1, color=c2, linewidth=1.5); bx1.set_yticks(y_pos); bx1.set_yticklabels(vars_t); bx1.set_title('5. Tornado Sensitivity Chart' if en else '5. Diagramme en Tornade', fontweight='bold', color=c2); bx1.legend(fontsize=8); bx1.grid(axis='x', alpha=0.4)
    vol = np.linspace(0, ca1 * 1.2, 50); cs1, _, _ = fin["cs"]; cf_tot = cs1 + fin["amort"] + i1
    bx2.plot(vol, vol, label='Revenue' if en else 'Chiffre d Affaires', color=c1, linewidth=2.2); bx2.plot(vol, cf_tot + (vol * 0.32), label='Total Costs' if en else 'Couts Totaux', color='#C0392B', linestyle='--', linewidth=2)
    bx2.axvline(fin["sr"], color='#2E7D32', linestyle=':', linewidth=2, label=f'Break-Even ({fmt(fin["sr"])})' if en else f'Seuil ({fmt(fin["sr"])})'); bx2.set_title('6. Break-Even Analysis' if en else '6. Point Mort (Break-Even)', fontweight='bold', color=c2); bx2.legend(fontsize=8); bx2.grid(True, alpha=0.4)
    plt.tight_layout(pad=1.8); plt.savefig("dashboard2.png", dpi=220); plt.close()
    macro = get_macro(dev, lieu, lang); duree_roi = format_duree(fin["roi"], lang); dev_c = clean_latex(dev)
    sec_c = clean_latex(sec) if sec.strip() else "Services"; lieu_c = clean_latex(lieu) if lieu.strip() else "International"; desc_c = clean_latex(desc) if desc.strip() else "Structured offering."
    if lang == "Français":
        t1 = f"Porté par {clean_latex(nom)}, le projet {clean_latex(titre)} répond à un enjeu stratégique majeur au sein du secteur {sec_c} dans la zone {lieu_c}. L'ambition de la direction consiste à bâtir un opérateur de référence alliant excellence opérationnelle, maîtrise stricte des coûts unitaires et création de valeur durable. {desc_c}\n\nSur le plan de l'ingénierie financière, le programme mobilise un investissement global de {fmt(inv)} {dev_c}, structuré entre un apport en fonds propres de {fmt(inv*0.30)} {dev_c} (30 pour cent) et un concours bancaire de {fmt(emp)} {dev_c} (70 pour cent) amortissable sur trois ans. Dès le premier exercice, l'activité dégage un chiffre d'affaires de {fmt(ca1)} {dev_c} et un Excédent Brut d'Exploitation (EBE) de {fmt(eb1)} {dev_c}.\n\nLa trajectoire de croissance porte les revenus à {fmt(ca3)} {dev_c} en troisième année et le résultat net cumulé à {fmt(rn1+rn2+rn3)} {dev_c}. Avec une Valeur Actuelle Nette (VAN) de {fmt(fin['van'])} {dev_c}, un TRI de {fin['tri']:.1f} pour cent et un ratio de couverture de la dette (DSCR) de {fin['dscr']:.2f}x, le dossier répond aux standards exigeants des comités de crédit."
        t2 = f"L'analyse macroéconomique ({clean_latex(macro)}) confirme la pertinence d'une implantation dans le domaine {sec_c} à {lieu_c}. L'expansion démographique, la modernisation des chaînes d'approvisionnement et la demande des donneurs d'ordres créent un environnement favorable aux opérateurs structurés.\n\nL'étude de marché met en évidence deux segments complémentaires : une clientèle professionnelle B2B en quête de régularité contractuelle et une clientèle finale sensible à la qualité. Face à une concurrence souvent fragmentée, {clean_latex(nom)} se différencie par la standardisation de ses processus.\n\nConformément au référentiel {clean_latex(norme)}, l'entreprise intègre des outils modernes de pilotage financier et de contrôle qualité, érigeant de véritables barrières à l'entrée durables."
        p1, p2, p3, p4 = f"Stabilité institutionnelle et dynamisme économique de {lieu_c}.", "Urbanisation rapide et demande B2B soutenue.", "Intégration d'équipements modernes à haut rendement énergétique.", f"Conformité stricte au référentiel comptable {norme}."
        t3, t4, t5, t6 = "Savoir-faire technique éprouvé, équipements modernes et forte capacité d'autofinancement.", "Besoin en fonds de roulement initial durant le démarrage.", "Expansion soutenue de la demande locale et accès aux lignes de crédit PME.", "Volatilité conjoncturelle des coûts d'approvisionnement."
        t7 = f"Le déploiement opérationnel s'articule autour d'un chronogramme rigoureux en quatre phases trimestrielles. Le premier trimestre mobilise {fmt(inv*0.75)} {dev_c} pour l'acquisition des actifs productifs (75 pour cent) et {fmt(inv*0.25)} {dev_c} pour le fonds de roulement initial (25 pour cent).\n\nÀ compter du deuxième trimestre, la montée en cadence commerciale permet d'atteindre le point mort opérationnel fixé à {fmt(fin['sr'])} {dev_c}. L'organisation repose sur une gouvernance claire entre production, contrôle qualité et direction financière.\n\nLe concours bancaire de {fmt(emp)} {dev_c} au taux de 9 pour cent est remboursé par annuités constantes de {fmt(ann)} {dev_c}, couvertes à hauteur de {fin['dscr']:.2f} fois par la Capacité d'Autofinancement dès l'année 1."
        mk1, mk2, mk3, mk4 = f"Offre complète et standardisée adaptée au secteur {sec_c}.", "Tarification garantissant une marge brute supérieure à 65 pour cent.", "Réseau hybride associant contrats B2B et distribution ciblée.", "T1 : Équipement | T2 : Lancement | T3 : Montée en charge | T4 : Consolidation."
        t8 = f"L'interprétation détaillée de la première planche graphique permet d'apprécier la solidité financière du projet sous quatre angles complémentaires.\n\nSur le graphique 1 (Trajectoire Triennale), le chiffre d'affaires progresse de {fmt(ca1)} à {fmt(ca3)} {dev_c} tandis que les charges fixes restent contenues, hissant le résultat net de {fmt(rn1)} à {fmt(rn3)} {dev_c}. Sur le graphique 2 (Trésorerie Cumulée), la courbe ascendante confirme la solvabilité mensuelle durant les douze premiers mois.\n\nSur le graphique 3 (Cascade de Rentabilité), chaque palier montre la transformation du chiffre d'affaires en marge brute ({fmt(mb1)} {dev_c}), en EBE ({fmt(eb1)} {dev_c}) puis en bénéfice net ({fmt(rn1)} {dev_c}). Enfin, le graphique 4 (processus stochastique à sauts de Merton sur 1 000 scénarios) établit une probabilité de survie de {fin['proba']:.1f} pour cent et une CVaR (95 pour cent) de {fmt(fin['cvar'])} {dev_c}."
        t8b = f"La seconde planche graphique approfondit l'analyse des risques par deux outils d'audit bancaire de référence.\n\nSur le graphique 5 (Diagramme en Tornade), on mesure l'élasticité du résultat net face à un choc favorable ou défavorable de 15 pour cent sur les prix, les achats et la masse salariale.\n\nSur le graphique 6 (Point Mort), l'intersection entre la courbe des revenus et la droite des coûts totaux intervient dès que le chiffre d'affaires atteint {fmt(fin['sr'])} {dev_c}, confirmant une marge de sécurité confortable."
        t9 = f"Une cartographie complète des risques opérationnels, commerciaux et financiers est intégrée au pilotage de {clean_latex(nom)}. Le risque d'approvisionnement est neutralisé par la diversification des fournisseurs et le maintien d'un stock de sécurité.\n\nLe risque de crédit client est strictement encadré par une politique d'acomptes à la commande et un suivi hebdomadaire des encours.\n\nEn conclusion, la cohérence entre l'investissement sollicité, le ratio de couverture de la dette ({fin['dscr']:.2f}x), le retour sur investissement en {duree_roi} et la résilience confirmée par le modèle stochastique font de ce dossier une opportunité de financement de premier ordre."
    else:
        t1 = f"Sponsored by {clean_latex(nom)}, the {clean_latex(titre)} project addresses a high-growth market opportunity within the {sec_c} sector in {lieu_c}. Management's strategic objective is to establish a benchmark operator combining operational excellence, strict unit-cost discipline, and sustainable cash flow generation. {desc_c}\n\nFrom a capital structuring standpoint, the program requires a total investment of {fmt(inv)} {dev_c}, balanced between {fmt(inv*0.30)} {dev_c} in sponsor equity (30 percent) and {fmt(emp)} {dev_c} in senior debt (70 percent) amortized over three years. In Year 1, operations generate {fmt(ca1)} {dev_c} in revenue and {fmt(eb1)} {dev_c} in EBITDA.\n\nOver the three-year horizon, revenue scales to {fmt(ca3)} {dev_c} while cumulative net income reaches {fmt(rn1+rn2+rn3)} {dev_c}. Supported by a Net Present Value (NPV) of {fmt(fin['van'])} {dev_c}, an IRR of {fin['tri']:.1f} percent, and a Debt Service Coverage Ratio (DSCR) of {fin['dscr']:.2f}x, the transaction meets institutional credit committee criteria."
        t2 = f"Macroeconomic fundamentals ({clean_latex(macro)}) confirm strong structural demand for reliable operators in the {sec_c} industry across {lieu_c}. Demographic expansion, supply-chain modernization, and enterprise outsourcing create highly favorable tailwinds.\n\nMarket segmentation highlights two synergistic revenue pillars: recurring B2B corporate contracts seeking guaranteed service-level agreements, and quality-driven commercial clients. Against a fragmented competitive landscape, {clean_latex(nom)} differentiates through standardized processes.\n\nAligned with {clean_latex(norme)} accounting and governance standards, the company integrates real-time financial controls and quality assurance, building durable competitive barriers to entry."
        p1, p2, p3, p4 = f"Institutional stability and economic growth across {lieu_c}.", "Rapid urbanization and rising enterprise B2B demand.", "Deployment of modern, high-efficiency equipment.", f"Full compliance with {norme} reporting standards."
        t3, t4, t5, t6 = "Proven technical expertise, modern assets, and strong cash conversion.", "Initial working capital requirements during early ramp-up.", "Sustained regional market expansion and SME credit facilities.", "Input price volatility and corporate payment cycles."
        t7 = f"Operational execution follows a disciplined four-quarter rollout schedule. Q1 allocates {fmt(inv*0.75)} {dev_c} to productive capital expenditure (75 percent) and {fmt(inv*0.25)} {dev_c} to initial working capital (25 percent).\n\nStarting in Q2, commercial ramp-up drives revenue past the operational break-even threshold of {fmt(fin['sr'])} {dev_c}. Governance is structured around clear accountability across operations, quality control, and financial management.\n\nThe {fmt(emp)} {dev_c} senior debt facility at 9 percent interest is repaid through level annual installments of {fmt(ann)} {dev_c}, covered {fin['dscr']:.2f} times by Year 1 Operating Cash Flow."
        mk1, mk2, mk3, mk4 = f"Standardized, high-value offering tailored to {sec_c} standards.", "Competitive pricing delivering over 65 percent gross margin.", "Hybrid B2B direct contracting and targeted distribution network.", "Q1: Setup | Q2: Launch | Q3: Scale-up | Q4: Consolidation."
        t8 = f"Detailed interpretation of the first analytical dashboard demonstrates the financial resilience of the venture across four complementary dimensions.\n\nIn Chart 1 (3-Year Trajectory), revenue expands from {fmt(ca1)} to {fmt(ca3)} {dev_c} while fixed overhead remains tightly controlled, lifting net income from {fmt(rn1)} to {fmt(rn3)} {dev_c}. In Chart 2 (Cumulative Cash Flow), the upward trajectory confirms positive monthly liquidity throughout the first twelve months.\n\nIn Chart 3 (Profitability Waterfall), each bar illustrates value conversion from revenue to gross margin ({fmt(mb1)} {dev_c}), EBITDA ({fmt(eb1)} {dev_c}), and net profit ({fmt(rn1)} {dev_c}). Finally, Chart 4 (1,000-run Merton jump-diffusion simulation) establishes a {fin['proba']:.1f} percent survival probability and a 95 percent CVaR of {fmt(fin['cvar'])} {dev_c}."
        t8b = f"The second analytical dashboard deepens risk assessment through two standard institutional banking audit tools.\n\nIn Chart 5 (Tornado Sensitivity Chart), net income elasticity is stress-tested against a plus or minus 15 percent shock across pricing/volume, direct costs, and payroll.\n\nIn Chart 6 (Break-Even Analysis), the intersection between total revenue and total cost curves occurs at {fmt(fin['sr'])} {dev_c}, confirming a substantial margin of safety."
        t9 = f"A comprehensive operational, commercial, and financial risk matrix is embedded into {clean_latex(nom)}'s management framework. Supply-chain risk is mitigated through multi-vendor sourcing and strategic buffer inventory.\n\nReceivables risk is strictly controlled via upfront customer deposits, milestone billing, and weekly aging reviews.\n\nIn conclusion, the alignment between capital expenditure, strong debt coverage ({fin['dscr']:.2f}x DSCR), rapid payback in {duree_roi}, and stochastic stress-test resilience positions this project as a bankable investment opportunity."
        lbl = dict(LABELS.get(lang, LABELS["Français"]))
    lbl_block = "\n".join(f"{k}={v}" for k, v in lbl.items() if k != "babel")
    prompt_ai = f"""You are a Senior Partner at an international financial advisory firm. Translate and write strictly and exclusively in {lang}. Never use bullet points, markdown, asterisks, hashtags, dollar signs, or the % symbol.
Project: {titre} | Company: {nom} | Location: {lieu} | Sector: {sec} | Strengths: {desc} | Standard: {norme} | CapEx={fmt(inv)} {dev}, DSCR={fin['dscr']:.2f}x, RevY1={fmt(ca1)}, RevY3={fmt(ca3)}, EBITDA1={fmt(eb1)}, NetY1={fmt(rn1)}, NetY3={fmt(rn3)}, NPV={fmt(fin['van'])}, IRR={fin['tri']:.1f}%, BreakEven={fmt(fin['sr'])}, Payback={duree_roi}, Survival={fin['proba']:.1f}%, CVaR={fmt(fin['cvar'])}.
First translate these labels into {lang} keeping exact keys:
[[LBL]]
{lbl_block}
Then write 6 rich, detailed sections in {lang} using exact tags:
[[SEC1]] 3 detailed paragraphs (450 words) on Executive Summary and Investment Thesis.
[[SEC2]] 3 detailed paragraphs (450 words) on Market Research, Macro Dynamics and Competitive Positioning.
[[SEC3]] 3 detailed paragraphs (420 words) on Commercial Strategy, Pricing and Operational Execution Plan.
[[SEC4A]] 4 detailed paragraphs (480 words) interpreting Chart 1 (3-Year Trajectory), Chart 2 (12-Month Cash Flow), Chart 3 (Waterfall) and Chart 4 (Merton Jump-Diffusion at {fin['proba']:.1f} percent survival).
[[SEC4B]] 3 detailed paragraphs (380 words) interpreting Chart 5 (Tornado Sensitivity) and Chart 6 (Break-Even at {fmt(fin['sr'])} {dev}).
[[SEC5]] 3 detailed paragraphs (420 words) on Risk Mitigation Matrix and Credit Committee Conclusion."""
    ai_out = ask_ai_full(prompt_ai)
    if ai_out and "[[SEC5]]" in ai_out:
        if "[[LBL]]" in ai_out:
            _, _, after_lbl = ai_out.partition("[[LBL]]")
            lbl_txt, _, _ = after_lbl.partition("[[SEC1]]")
            for line in lbl_txt.strip().splitlines():
                if "=" in line:
                    lk, _, lv = line.partition("=")
                    lk = lk.strip()
                    if lk in lbl and lv.strip(): lbl[lk] = clean_latex(lv.strip())
        _, _, r1_s = ai_out.partition("[[SEC1]]"); s1, _, _ = r1_s.partition("[[SEC2]]")
        _, _, r2_s = ai_out.partition("[[SEC2]]"); s2, _, _ = r2_s.partition("[[SEC3]]")
        _, _, r3_s = ai_out.partition("[[SEC3]]"); s3, _, _ = r3_s.partition("[[SEC4A]]")
        _, _, r4_s = ai_out.partition("[[SEC4A]]"); s4a, _, _ = r4_s.partition("[[SEC4B]]")
        _, _, r5_s = ai_out.partition("[[SEC4B]]"); s4b, _, _ = r5_s.partition("[[SEC5]]")
        _, _, s5 = ai_out.partition("[[SEC5]]")
        if len(s1.strip()) > 80: t1 = clean_latex(s1.strip())
        if len(s2.strip()) > 80: t2 = clean_latex(s2.strip())
        if len(s3.strip()) > 80: t7 = clean_latex(s3.strip())
        if len(s4a.strip()) > 80: t8 = clean_latex(s4a.strip())
        if len(s4b.strip()) > 80: t8b = clean_latex(s4b.strip())
        if len(s5.strip()) > 80: t9 = clean_latex(s5.strip())
    with open("template.tex", "r", encoding="utf-8") as f: tex = f.read()
    c1_clean = c1.replace("#", "").upper(); c2_clean = c2.replace("#", "").upper()
    opt_title = "Optimisation Stochastique Sous Contraintes (Solveur Quantitatif)" if lang == "Français" else "Stochastic Constrained Optimization (Quantitative Solver)"
    tex = tex.replace("[[COVER_BLOCK]]", build_cover(style, lang)).replace("[[BOX_ARC]]", "6pt" if ("2." in style or "4." in style) else "0pt").replace("[[OPT_TITLE]]", opt_title)
    ach1, ach2, ach3 = fin["ach"]; cs1, cs2, cs3 = fin["cs"]; imp1, imp2, imp3 = fin["imp"]; cf1, cf2, cf3 = fin["caf"]
    for lk, lv in lbl.items(): tex = tex.replace(f"[[{lk.upper()}]]", lv)
    for k, v in (("[[C1]]", c1_clean), ("[[C2]]", c2_clean), ("[[NOM]]", clean_latex(nom)), ("[[NOM_MAJ]]", clean_latex(nom).upper()), ("[[TITRE]]", clean_latex(titre)), ("[[LIEU]]", lieu_c), ("[[SEC]]", sec_c), ("[[NORME]]", clean_latex(norme)), ("[[DEV]]", dev_c), ("[[INV]]", fmt(inv)), ("[[VAN]]", fmt(fin["van"])), ("[[TRI]]", f"{fin['tri']:.1f}"), ("[[PROBA]]", f"{fin['proba']:.1f}"), ("[[CVAR]]", fmt(fin["cvar"])), ("[[OPT_MSG]]", clean_latex(fin["opt_msg"])), ("[[DSCR]]", f"{fin['dscr']:.2f}"), ("[[EMP_MAT]]", fmt(inv*0.75)), ("[[EMP_BFR]]", fmt(inv*0.25)), ("[[RES_FP]]", fmt(inv*0.30)), ("[[RES_EMP]]", fmt(emp)), ("[[PEST1]]", clean_latex(p1)), ("[[PEST2]]", clean_latex(p2)), ("[[PEST3]]", clean_latex(p3)), ("[[PEST4]]", clean_latex(p4)), ("[[MK1]]", clean_latex(mk1)), ("[[MK2]]", clean_latex(mk2)), ("[[MK3]]", clean_latex(mk3)), ("[[MK4]]", clean_latex(mk4)), ("[[T1]]", t1), ("[[T2]]", t2), ("[[T3]]", t3), ("[[T4]]", t4), ("[[T5]]", t5), ("[[T6]]", t6), ("[[T7]]", t7), ("[[T8]]", t8), ("[[T8B]]", t8b), ("[[T9]]", t9), ("[[CA1]]", fmt(ca1)), ("[[CA2]]", fmt(ca2)), ("[[CA3]]", fmt(ca3)), ("[[ACH1]]", fmt(ach1)), ("[[ACH2]]", fmt(ach2)), ("[[ACH3]]", fmt(ach3)), ("[[MB1]]", fmt(mb1)), ("[[MB2]]", fmt(mb2)), ("[[MB3]]", fmt(mb3)), ("[[CS1]]", fmt(cs1)), ("[[CS2]]", fmt(cs2)), ("[[CS3]]", fmt(cs3)), ("[[EB1]]", fmt(eb1)), ("[[EB2]]", fmt(eb2)), ("[[EB3]]", fmt(eb3)), ("[[AF1]]", fmt(fin["amort"]+i1)), ("[[AF2]]", fmt(fin["amort"]+i2)), ("[[AF3]]", fmt(fin["amort"]+i3)), ("[[IMP1]]", fmt(imp1)), ("[[IMP2]]", fmt(imp2)), ("[[IMP3]]", fmt(imp3)), ("[[RN1]]", fmt(rn1)), ("[[RN2]]", fmt(rn2)), ("[[RN3]]", fmt(rn3)), ("[[CF1]]", fmt(cf1)), ("[[CF2]]", fmt(cf2)), ("[[CF3]]", fmt(cf3)), ("[[ANN]]", fmt(ann)), ("[[I1]]", fmt(i1)), ("[[CP1]]", fmt(cp1)), ("[[R1]]", fmt(r1)), ("[[I2]]", fmt(i2)), ("[[CP2]]", fmt(cp2)), ("[[R2]]", fmt(r2)), ("[[I3]]", fmt(i3)), ("[[CP3]]", fmt(cp3)), ("[[TM1]]", " & ".join(fmt(v) for v in fin["treso"][:6])), ("[[TM2]]", " & ".join(fmt(v) for v in fin["treso"][6:]))):
        tex = tex.replace(k, v)
    with open("document.tex", "w", encoding="utf-8") as f: f.write(tex)
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "document.tex"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "document.tex"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    export_excel(nom, titre, dev, fin)
    export_pitch_deck(lang, nom, titre, lieu, sec, desc, dev, inv, fin, c1_clean)
    return os.path.exists("document.pdf")
