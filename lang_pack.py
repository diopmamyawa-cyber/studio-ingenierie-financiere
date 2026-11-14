
CODES_AUTO = {
    f"MP-{1042 + i * 173}" for i in range(50)
}
CODES_AUTO.add("DAKAR2026")

LABELS = {
    "Français": {
        "babel": "french",
        "main_title": r"DOSSIER D'INGÉNIERIE FINANCIÈRE \& BUSINESS PLAN STRATÉGIQUE",
        "lbl_struct": "Structure / Promoteur :", "lbl_loc": "Implantation :", "lbl_sec": "Secteur d'Activité :",
        "lbl_ref": "Référentiel Comptable :",
        "sub_ref": "Étude économique, actuarielle et stratégique complète établie à l'attention des comités de crédit bancaires et investisseurs.",
        "sec1": "Synthèse Exécutive et Thèse d'Investissement",
        "k_inv": "Investissement Global :", "k_van": "VAN (Actualisée 10\%) :", "k_dscr": "Ratio Couverture Dette (DSCR) :", "k_mc": "Proba Gain (Monte Carlo) :",
        "sec2": "Étude de Marché, Analyse PESTEL et Positionnement",
        "sub_pest": "Analyse Macro-Environnementale (PESTEL)",
        "p1": r"Politique \& Économique", "p2": r"Socioculturel \& Marché", "p3": r"Technologique \& Écologique", "p4": r"Cadre Légal \& Réglementaire",
        "sub_swot": "Matrice de Diagnostic Stratégique (SWOT)",
        "sw1": "FORCES (Atouts Internes)", "sw2": "FAIBLESSES (Points de Vigilance)", "sw3": "OPPORTUNITÉS (Leviers Externes)", "sw4": "MENACES (Risques Marché)",
        "sec3": "Stratégie Commerciale (4P) et Plan Opérationnel",
        "sub_4p": r"Stratégie Marketing Mix (4P) \& Jalons Trimestriels",
        "m1": r"Offre \& Valeur Ajoutée", "m2": r"Politique Tarifaire \& Marges", "m3": r"Distribution \& Canaux B2B/B2C", "m4": "Calendrier Déploiement (T1 à T4)",
        "sec4": "Ingénierie Financière et Projections d'Audit (3 Ans)",
        "sub_pf": "Plan de Financement Initial (Emplois vs Ressources)",
        "pf_e": "Emplois", "pf_r": "Ressources", "pf_m": "Montant",
        "pf_e1": r"Investissements Productifs \& Équipements", "pf_e2": "Besoin en Fonds de Roulement (BFR)", "pf_et": "Total des Emplois",
        "pf_r1": "Apport en Fonds Propres (30 \%)", "pf_r2": "Concours Bancaire Sollicité (70 \%)", "pf_rt": "Total des Ressources",
        "sub_cr": "Compte de Résultat Prévisionnel Détaillé",
        "cr_p": "Postes Comptables", "y1": "Année 1", "y2": "Année 2", "y3": "Année 3",
        "r_ca": "Chiffre d'Affaires", "r_ach": r"Achats \& Approvisionnements", "r_mb": "Marge Brute",
        "r_cs": r"Charges Externes \& Salaires", "r_eb": "Excédent Brut d'Exploitation (EBE)", "r_af": r"Amortissements \& Intérêts",
        "r_is": "Impôts sur les Sociétés (IS)", "r_rn": "Résultat Net de l'Exercice", "r_cf": "Capacité d'Autofinancement (CAF)",
        "sub_emp": "Tableau d'Amortissement de l'Emprunt Bancaire",
        "e_c1": "Année", "e_c2": "Annuité", "e_c3": "Intérêts", "e_c4": "Capital", "e_c5": "Restant Dû",
        "sub_tr": "Plan de Trésorerie Mensuel Cumulé (Année 1)", "s1": "Semestre 1", "s2": "Semestre 2", "tr_l": "Trésorerie",
        "sub_g1": r"Planche 1 : Trajectoire, Trésorerie, Cascade \& Monte Carlo",
        "sub_g2": r"Planche 2 : Analyse de Sensibilité (Tornade) \& Point Mort",
        "sec5": "Cartographie des Risques et Conclusion pour le Comité de Crédit",
        "sign": "Direction Générale —", "date_l": "Fait le :"
    },
    "English": {
        "babel": "english",
        "main_title": r"FINANCIAL ENGINEERING \& STRATEGIC BUSINESS PLAN",
        "lbl_struct": "Company / Sponsor :", "lbl_loc": "Location :", "lbl_sec": "Industry Sector :",
        "lbl_ref": "Accounting Standard :",
        "sub_ref": "Comprehensive economic, actuarial, and strategic feasibility study prepared for credit committees, institutional investors, and banking partners.",
        "sec1": "Executive Summary and Investment Thesis",
        "k_inv": "Total Capital Expenditure :", "k_van": "NPV (Discounted 10\%) :", "k_dscr": "Debt Service Coverage (DSCR) :", "k_mc": "Profit Probability (Monte Carlo) :",
        "sec2": "Market Research, PESTEL Analysis and Positioning",
        "sub_pest": "Macro-Environmental Analysis (PESTEL)",
        "p1": r"Political \& Economic", "p2": r"Sociocultural \& Demand", "p3": r"Technological \& Ecological", "p4": r"Legal \& Regulatory Framework",
        "sub_swot": "Strategic Diagnostic Matrix (SWOT)",
        "sw1": "STRENGTHS (Internal Assets)", "sw2": "WEAKNESSES (Watchpoints)", "sw3": "OPPORTUNITIES (External Drivers)", "sw4": "THREATS (Market Risks)",
        "sec3": "Commercial Strategy (4P) and Operational Roadmap",
        "sub_4p": r"Marketing Mix (4P) \& Quarterly Milestones",
        "m1": r"Value Proposition \& Offering", "m2": r"Pricing Policy \& Margins", "m3": r"Distribution \& B2B/B2C Channels", "m4": "Rollout Schedule (Q1 to Q4)",
        "sec4": "Financial Engineering and 3-Year Audit Projections",
        "sub_pf": "Initial Sources and Uses of Funds",
        "pf_e": "Uses of Funds", "pf_r": "Sources of Funds", "pf_m": "Amount",
        "pf_e1": r"Capital Equipment \& Productive Assets", "pf_e2": "Initial Working Capital (NWC)", "pf_et": "Total Uses of Funds",
        "pf_r1": "Sponsor Equity Contribution (30 \%)", "pf_r2": "Senior Bank Loan Facility (70 \%)", "pf_rt": "Total Sources of Funds",
        "sub_cr": "Projected Income Statement (3 Years)",
        "cr_p": "Financial Line Items", "y1": "Year 1", "y2": "Year 2", "y3": "Year 3",
        "r_ca": "Gross Revenue", "r_ach": r"Cost of Goods Sold (COGS)", "r_mb": "Gross Margin",
        "r_cs": r"Operating Expenses \& Payroll", "r_eb": "EBITDA", "r_af": r"Depreciation \& Interest",
        "r_is": "Corporate Income Tax", "r_rn": "Net Income", "r_cf": "Operating Cash Flow (OCF)",
        "sub_emp": "Senior Debt Amortization Schedule",
        "e_c1": "Year", "e_c2": "Annuity", "e_c3": "Interest", "e_c4": "Principal", "e_c5": "Ending Balance",
        "sub_tr": "Cumulative Monthly Cash Flow Statement (Year 1)", "s1": "H1 (Months 1-6)", "s2": "H2 (Months 7-12)", "tr_l": "Cash Balance",
        "sub_g1": r"Dashboard 1 : 3-Year Trajectory, Cash Flow, Waterfall \& Monte Carlo",
        "sub_g2": r"Dashboard 2 : Sensitivity Tornado Chart \& Break-Even Point",
        "sec5": "Risk Matrix and Credit Committee Conclusion",
        "sign": "Executive Management —", "date_l": "Date :"
    }
}
LABELS["Español"] = LABELS["English"]
LABELS["Português"] = LABELS["English"]

for extra in ("Deutsch", "Italiano", "Nederlands", "العربية (Arabe)"):
    LABELS[extra] = LABELS["English"]
