# -*- coding: utf-8 -*-
"""
Génère le PDF « Compilation des personnes âgées : Maroc, Bénin, Afrique de l'Ouest,
Afrique et Europe » à partir des indicateurs publiés par les documents officiels
(HCP, INStaD/INSAE, OOAS-CEDEAO, ONU, OMS, UNFPA, Banque mondiale, Eurostat).
Les données sont reproduites à l'identique des sources citées.
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    KeepTogether, HRFlowable,
)

# ----------------------------------------------------------------------------
# Palette et styles
# ----------------------------------------------------------------------------
BLEU_FONCE = colors.HexColor("#1F4E79")
BLEU_CLAIR = colors.HexColor("#EEF4FA")
GRILLE = colors.HexColor("#9DB5CC")
GRIS = colors.HexColor("#555555")

STYLES = {
    "titre": ParagraphStyle("titre", fontName="Helvetica-Bold", fontSize=20,
                            leading=26, alignment=TA_CENTER, textColor=BLEU_FONCE),
    "soustitre": ParagraphStyle("soustitre", fontName="Helvetica", fontSize=12.5,
                                leading=17, alignment=TA_CENTER, textColor=GRIS),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=13.5,
                         leading=17, spaceBefore=14, spaceAfter=6,
                         textColor=BLEU_FONCE),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11,
                         leading=14, spaceBefore=9, spaceAfter=4,
                         textColor=colors.HexColor("#2E6DA4")),
    "corps": ParagraphStyle("corps", fontName="Helvetica", fontSize=9.5,
                            leading=13.5, alignment=TA_JUSTIFY, spaceAfter=5),
    "puce": ParagraphStyle("puce", fontName="Helvetica", fontSize=9.5,
                           leading=13.5, alignment=TA_JUSTIFY, leftIndent=14,
                           bulletIndent=4, spaceAfter=3),
    "note": ParagraphStyle("note", fontName="Helvetica-Oblique", fontSize=8.5,
                           leading=11.5, alignment=TA_JUSTIFY, spaceAfter=5,
                           textColor=GRIS),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8,
                           leading=10, alignment=TA_LEFT),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=8,
                            leading=10, alignment=TA_LEFT, textColor=colors.white),
    "legende": ParagraphStyle("legende", fontName="Helvetica-Oblique", fontSize=8,
                              leading=10, spaceBefore=2, spaceAfter=8,
                              textColor=GRIS),
    "source_ligne": ParagraphStyle("source_ligne", fontName="Helvetica-Bold",
                                   fontSize=9.5, leading=13, spaceBefore=8,
                                   spaceAfter=3, textColor=BLEU_FONCE),
}


def P(text, style="corps"):
    return Paragraph(text, STYLES[style])


def bullet(text):
    return Paragraph(text, STYLES["puce"], bulletText="\u2022")


def table(data, widths=None, fs=8, header=True, keep=False):
    """data : liste de lignes (listes de chaînes). Première ligne = en-tête."""
    rows = []
    for i, ligne in enumerate(data):
        cellules = []
        for val in ligne:
            style = "cellb" if (header and i == 0) else "cell"
            ps = ParagraphStyle("tmp", parent=STYLES[style], fontSize=fs,
                                leading=fs + 2.2)
            cellules.append(Paragraph(str(val), ps))
        rows.append(cellules)
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLEU_FONCE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BLEU_CLAIR]),
        ("GRID", (0, 0), (-1, -1), 0.4, GRILLE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    return KeepTogether([t]) if keep else t


def legende(texte):
    return P(texte, "legende")


def titre_page(story):
    story.append(Spacer(1, 2.2 * cm))
    story.append(P("LES PERSONNES ÂGÉES AU MAROC, AU BÉNIN, "
                   "EN AFRIQUE DE L'OUEST ET DANS LE MONDE", "titre"))
    story.append(Spacer(1, 0.5 * cm))
    story.append(P("Compilation des indicateurs officiels issus des documents "
                   "de référence", "soustitre"))
    story.append(Spacer(1, 0.3 * cm))
    story.append(P("HCP · INStaD / INSAE · OOAS-CEDEAO · ONU (UN DESA, UNSD) · OMS · "
                   "UNFPA · Banque mondiale · Eurostat", "soustitre"))
    story.append(Spacer(1, 0.8 * cm))
    story.append(HRFlowable(width="80%", thickness=1.2, color=BLEU_FONCE))
    story.append(Spacer(1, 0.8 * cm))

    encadre = [
        ["Documents fusionnés dans cette compilation"],
        ["1. Haut-Commissariat au Plan (Maroc) — « Les personnes âgées au Maroc : "
         "analyse issue du RGPH de 2024 » (hcp.ma, réf. 246236)"],
        ["2. INStaD (Bénin) — « Principaux indicateurs socio-démographiques et "
         "économiques » du RGPH-4 (février 2016) et « Projections démographiques "
         "révisées 2014-2063 »"],
        ["3. Ministère des Affaires sociales et de la Microfinance (Bénin) — "
         "« Directives de prise en charge psychosociale des personnes âgées au "
         "niveau communautaire » (mars 2019)"],
        ["4. OOAS / CEDEAO — « Plan stratégique régional 2020-2024 pour le "
         "vieillissement en bonne santé dans la région CEDEAO » et Plan "
         "stratégique 2027-2031 (validé en décembre 2026 à Abuja)"],
        ["5. ONU — UN DESA Division de la population (World Population Ageing, "
         "World Population Prospects 2022/2023) et UNSD (Demographic Yearbook)"],
        ["6. Banque mondiale (WDI, seuil 65 ans et plus, année 2024/2025) et "
         "Eurostat (structure de la population, 1er janvier 2025)"],
        ["7. CEPED / revue Population — « L'Afrique face au vieillissement "
         "annoncé de sa population » (2024)"],
    ]
    t = table(encadre, widths=[17 * cm], fs=9, header=True)
    story.append(t)
    story.append(Spacer(1, 1.1 * cm))
    story.append(P("Décembre 2026 — Document de synthèse : toutes les données sont "
                   "reproduites à l'identique des sources citées ; chaque partie "
                   "indique le document d'origine.", "soustitre"))
    story.append(PageBreak())


def note_metho(story):
    story.append(P("1. OBJET DU DOCUMENT ET NOTE MÉTHODOLOGIQUE", "h1"))
    story.append(P(
        "Ce document fusionne, sans modification des données, les indicateurs "
        "publiés dans les documents officiels recensés au cours de la recherche "
        "sur les personnes âgées au Maroc, au Bénin et en Afrique de l'Ouest. "
        "Chaque partie restitue les chiffres tels qu'ils figurent dans le "
        "document d'origine, en citant la source. Les intitulés des indicateurs "
        "reprennent le vocabulaire des institutions (effectif, poids, indice de "
        "vieillissement, rapport de dépendance de vieillesse, taux d'accroissement "
        "annuel moyen, etc.)."))
    story.append(P("Seuils d'âge retenus par chaque source", "h2"))
    story.append(table([
        ["Source", "Seuil utilisé", "Précision publiée par la source"],
        ["HCP (Maroc)", "60 ans et plus",
         "Retenu « afin de garantir la comparabilité et la cohérence avec les "
         "analyses statistiques et sociodémographiques » antérieures (RGPH 2004, "
         "2014). Population « municipale » recensée au 1er septembre 2024."],
        ["INStaD / INSAE (Bénin)", "60 ans et 65 ans et plus",
         "Le RGPH-4 publie les deux seuils (60 ans et + : 4,4 % ; 65 ans et + : "
         "2,8 %). L'OMS définit la personne âgée comme quelqu'un de plus de "
         "60 ans ; selon le découpage des tranches d'âges admis au Bénin, il "
         "s'agit d'une personne ayant 60 ans et plus."],
        ["OOAS / CEDEAO", "60 ans et plus",
         "OMS : 65 ans et plus ; définition sociale : 60 ans (âge de cessation "
         "d'activité). L'étude OOAS retient 60 ans, « âge moyen de retraite dans "
         "la région »."],
        ["ONU (UN DESA)", "60 ans puis 65 ans",
         "Statistiquement, le seuil de 60 ans a prévalu jusqu'à la fin des "
         "années 2010 ; plus récemment, le seuil utilisé est généralement celui "
         "de 65 ans."],
        ["Banque mondiale", "65 ans et plus",
         "Population âgée de 65 ans et plus en pourcentage de la population "
         "totale."],
    ], widths=[3.2 * cm, 3.3 * cm, 10.5 * cm]))
    story.append(legende("Sources : HCP RGPH 2024 ; INStaD RGPH-4 et Directives "
                         "PEC 2019 ; OOAS plan stratégique 2020-2024 ; UN DESA ; "
                         "Banque mondiale (WDI)."))
    story.append(P(
        "Avertissement : les chiffres exprimés au seuil de 60 ans et plus (HCP, "
        "INStaD, OOAS, ONU-Afrique) et ceux exprimés au seuil de 65 ans et plus "
        "(Banque mondiale, Eurostat) ne sont pas directement comparables sans "
        "tenir compte de cette différence de seuil. Les quelques divergences "
        "entre documents d'un même pays (par exemple au Bénin) sont signalées "
        "dans la partie correspondante et laissées telles que publiées.", "note"))


def cadre_mondial(story):
    story.append(P("2. LE CADRE MONDIAL : QUI RECENSE LES PERSONNES ÂGÉES ?", "h1"))
    story.append(P("2.1 Les organismes de référence", "h2"))
    story.append(bullet(
        "<b>Nations Unies — UN DESA, Division de la population</b> : publie "
        "périodiquement depuis 2002 les rapports sur le vieillissement "
        "démographique (série « World Population Ageing ») et les « World "
        "Population Prospects » ; le dernier rapport, datant de 2023, concerne "
        "le vieillissement dans les pays les moins avancés."))
    story.append(bullet(
        "<b>Nations Unies — UNSD (Division de statistique)</b> : le Demographic "
        "Yearbook centralise les données de recensement par âge et par sexe "
        "transmises par les instituts nationaux de statistique."))
    story.append(bullet(
        "<b>Instituts nationaux de statistique</b> : ils réalisent les "
        "recensements généraux de la population — Haut-Commissariat au Plan "
        "(RGPH 2004, 2014 et 2024 au Maroc), INSAE / INStaD (RGPH 1979, 1992, "
        "2002 et 2013 au Bénin)."))
    story.append(bullet(
        "<b>Autres organismes</b> cités par les documents : OMS, UNFPA, "
        "HelpAge International, Banque mondiale (WDI), Eurostat, ainsi que "
        "l'OOAS (Organisation ouest-africaine de la Santé) pour l'espace "
        "CEDEAO."))
    story.append(P("Jalons institutionnels cités par le rapport du HCP", "h2"))
    story.append(table([
        ["Année", "Jalon"],
        ["1948", "Résolution 213 de l'Assemblée générale de l'ONU sur les droits "
                 "des personnes âgées"],
        ["1977", "Le Conseil économique et social de l'ONU traite "
                 "spécifiquement la problématique du vieillissement"],
        ["1982", "Première Assemblée mondiale sur le vieillissement, à Vienne"],
        ["1991", "Résolution « Les principes des Nations Unies pour les "
                 "personnes âgées » (5 principes et 17 sous-principes)"],
        ["2002", "Deuxième Assemblée (Madrid) : Plan d'action international de "
                 "Madrid sur le vieillissement — personnes âgées et "
                 "développement ; santé et bien-être ; environnements favorables"],
        ["2002-2023", "Publications périodiques de la Division de la population "
                      "(UN DESA) ; dernier rapport (2023) sur le vieillissement "
                      "dans les pays les moins avancés"],
    ], widths=[2.2 * cm, 14.8 * cm], keep=True))
    story.append(legende("Source : HCP, « Les personnes âgées au Maroc — analyse "
                         "issue du RGPH de 2024 », chapitre 1 (cadre de référence)."))
    story.append(P("2.2 Le monde vieillit : chiffres publiés", "h2"))
    story.append(table([
        ["Indicateur", "Valeur publiée", "Source"],
        ["Part mondiale des 65 ans et plus", "5,5 % en 1974 ; 10,3 % en 2024 ; "
         "20,7 % en 2074 (projetée)", "Nations Unies (2023)"],
        ["Nombre de personnes âgées (65 ans et plus)", "761 millions en 2021 ; "
         "1,6 milliard en 2050 (plus que doublement)", "Nations Unies"],
        ["Personnes de 80 ans et plus", "Plus que triplement prévu entre 2024 "
         "et 2074", "Nations Unies (2023)"],
        ["Pays les moins avancés (2023)", "3,7 % de personnes âgées (structure "
         "démographique encore jeune)", "Nations Unies (2023)"],
        ["Pays en développement / développés", "9 % dans les pays en "
         "développement ; 20 % dans les pays développés", "Nations Unies (2023)"],
        ["Part des 60 ans et plus (monde)", "Une personne sur six aura 60 ans "
         "ou plus d'ici 2030 ; 2,1 milliards de 60 ans et plus en 2050 ; "
         "426 millions de 80 ans et plus en 2050 (triplés depuis 2020)",
         "OMS"],
    ], widths=[5.2 * cm, 8.3 * cm, 3.5 * cm]))
    story.append(legende("Sources : HCP RGPH 2024 (chapitre 1, statistiques "
                         "mondiales ; OMS cité par les documents béninois)."))


def afrique(story):
    story.append(P("3. L'AFRIQUE", "h1"))
    story.append(table([
        ["Indicateur (60 ans et plus)", "Valeur publiée", "Source"],
        ["Effectif de 60 ans et plus (2015)", "64,4 millions", "UN DESA"],
        ["Projection 2030", "105,4 millions", "UN DESA"],
        ["Effectif de 60 ans et plus (2022)", "78 millions, soit 5,5 % de la "
         "population", "Nations Unies (WPP 2022)"],
        ["Projection 2050", "215 millions, soit 8,7 % de la population ; "
         "triplement en trois décennies ; croissance jusqu'à 7 % par an dans "
         "certains pays", "Nations Unies (WPP 2022)"],
        ["Disparités sous-régionales (2022)", "Environ 8-9 % en Afrique du Nord "
         "et en Afrique australe ; en deçà de 5 % en Afrique de l'Ouest, "
         "centrale et de l'Est", "Nations Unies (WPP 2022)"],
        ["Fécondité du continent", "4,2 enfants par femme en 2022 (de 2,4 au "
         "sud à 5,5 en Afrique centrale ; 5 en Afrique de l'Ouest)", "Nations "
         "Unies (WPP 2022)"],
        ["Espérance de vie à la naissance", "62 ans en 2022 (inférieure de "
         "10 ans à la moyenne mondiale) ; de 53 ans au Tchad à 77 ans en "
         "Algérie", "Nations Unies (WPP 2022)"],
    ], widths=[5.4 * cm, 8.6 * cm, 3.0 * cm]))
    story.append(legende("Sources : UN DESA (« Strengthening data collection to "
                         "address ageing in Africa ») ; Nations Unies, World "
                         "Population Prospects 2022, repris par le CEPED / revue "
                         "Population (2024)."))


def afrique_ouest(story):
    story.append(P("4. L'AFRIQUE DE L'OUEST ET LA CEDEAO", "h1"))
    story.append(P("4.1 Démographie du vieillissement (seuil : 60 ans et plus)", "h2"))
    story.append(table([
        ["Indicateur", "Estimation 2022", "Projection 2050", "Source"],
        ["Personnes de 60 ans et plus", "20 millions", "53 millions",
         "Nations Unies (WPP 2022)"],
        ["Proportion dans la population totale", "4,7 %", "6,9 %",
         "Nations Unies (WPP 2022)"],
        ["Part des femmes parmi les 60 ans et plus", "53,2 %", "52,4 %",
         "Nations Unies (WPP 2022)"],
        ["Indice synthétique de fécondité", "4,9 enfants par femme",
         "3,1 enfants par femme", "Nations Unies (WPP 2022)"],
        ["Espérance de vie à la naissance (ensemble)", "57 ans", "64 ans",
         "Nations Unies (WPP 2022)"],
        ["Espérance de vie — femmes / hommes (2022)", "58 ans / 56 ans",
         "65 ans / 62 ans", "Nations Unies (WPP 2022)"],
        ["Proportion de 60 ans et plus (CEPED)", "4,9 % en 2005", "9,3 %",
         "CEPED"],
    ], widths=[6.0 * cm, 3.6 * cm, 3.2 * cm, 4.2 * cm]))
    story.append(legende("Sources : Nations Unies, World Population Prospects "
                         "2022 (via CEPED / revue Population, 2024) ; CEPED, "
                         "« Les relations intergénérationnelles en Afrique »."))
    story.append(P(
        "Selon les données de l'Organisation ouest-africaine de la Santé "
        "(OOAS) et de la CEDEAO : la population âgée de 60 ans et plus dans "
        "l'espace CEDEAO, estimée à 16,7 millions en 2017, devrait atteindre "
        "près de 53 millions à l'horizon 2050, soit plus de 30 % de la "
        "population âgée de l'Afrique. La CEDEAO regroupe 15 États membres "
        "(Bénin, Burkina Faso, Cap-Vert, Côte d'Ivoire, Gambie, Ghana, Guinée, "
        "Guinée-Bissau, Liberia, Mali, Niger, Nigeria, Sénégal, Sierra Leone "
        "et Togo) avec une population de plus de 350 millions d'habitants."))
    story.append(P("4.2 OOAS : Plan stratégique régional pour le vieillissement "
                   "en bonne santé", "h2"))
    story.append(table([
        ["Élément", "Contenu publié"],
        ["Plan stratégique 2020-2024",
         "Élaboré par l'OOAS sur instruction de l'Assemblée des ministres de la "
         "Santé de la CEDEAO (Abuja, juin 2017) ; adopté en mai 2019 par l'AMS "
         "de Cotonou ; mise en oeuvre commencée en 2020 ; arrivé à échéance en "
         "2024."],
        ["Coût prévisionnel",
         "11 769 300 000 francs CFA (environ 23 536 600 dollars US, à 1 USD = "
         "500 FCFA)."],
        ["Analyse de situation santé",
         "Rapport d'analyse de la situation de la santé des personnes âgées "
         "dans les pays membres, permettant d'identifier le profil "
         "épidémiologique de la région."],
        ["Profil épidémiologique",
         "Transition épidémiologique : persistance des maladies infectieuses et "
         "émergence des maladies chroniques non transmissibles — au premier "
         "rang les maladies cardiovasculaires (hypertension artérielle), puis "
         "le diabète, les affections ostéo-articulaires, oculaires et les "
         "troubles cognitifs, ainsi que la dépression. Mortalité communément "
         "liée aux accidents vasculaires cérébraux, au choc septique, au "
         "paludisme et au cancer."],
        ["Obstacles identifiés",
         "Freins et facteurs favorables au vieillissement en bonne santé "
         "recensés dans tous les pays CEDEAO (environnement et systèmes de "
         "santé) ; prise en charge médicale assurée par des structures de soins "
         "conventionnelles « généralement non adaptées à leurs besoins »."],
        ["Projections citées",
         "Le nombre de personnes de 60 ans et plus en Afrique passerait de "
         "64 millions en 2015 à 147 millions en 2050, pour l'essentiel en "
         "Afrique subsaharienne, particulièrement dans les pays membres de la "
         "CEDEAO."],
        ["Suite du dispositif",
         "Évaluation externe finale du plan 2020-2024 ; Plan stratégique "
         "2027-2031 pour le vieillissement actif et en bonne santé, validé à "
         "Abuja du 8 au 10 décembre 2026 ; lancement du Réseau de recherche sur "
         "la santé des personnes âgées en Afrique de l'Ouest (RR SPA AO), "
         "hébergé par l'OOAS (agenda régional de recherche, base de données sur "
         "la santé des personnes âgées, formation de chercheurs)."],
    ], widths=[4.2 * cm, 12.8 * cm]))
    story.append(legende("Sources : OOAS, « 2020-2024 Regional Strategic Plan on "
                         "Healthy Ageing in ECOWAS Region » ; OOAS, termes de "
                         "référence de l'évaluation du plan ; APS / SenePlus "
                         "(décembre 2026), atelier d'Abuja."))


def comparaison_intl(story):
    story.append(P("5. COMPARAISON INTERNATIONALE : AFRIQUE ET EUROPE "
                   "(seuil : 65 ans et plus)", "h1"))
    story.append(P(
        "Contrairement aux parties précédentes (seuil 60 ans), le classement "
        "ci-dessous utilise le seuil de 65 ans et plus, base statistique de la "
        "Banque mondiale (année 2024) et d'Eurostat.", "note"))
    story.append(P("5.1 Les pays d'Afrique les plus concernés (2024)", "h2"))
    story.append(table([
        ["Rang", "Pays", "Part des 65 ans et plus (2024)"],
        ["1", "Maurice", "13,53 %"],
        ["2", "Tunisie", "9,53 %"],
        ["3", "Seychelles", "8,54 %"],
        ["4", "Maroc", "8,14 %"],
        ["5", "Cap-Vert", "6,86 %"],
        ["6", "Afrique du Sud", "6,69 %"],
        ["7", "Algérie", "6,58 %"],
        ["8", "Égypte", "5,12 %"],
        ["9", "Libye", "5,02 %"],
        ["10", "Djibouti", "4,85 %"],
        ["—", "Moyenne africaine", "environ 4 %"],
        ["—", "Bénin", "3,12 % en 2024 ; 3,15 % en 2025"],
    ], widths=[1.4 * cm, 7.6 * cm, 8.0 * cm], keep=True))
    story.append(legende("Source : Banque mondiale (WDI), classement publié par "
                         "TheGlobalEconomy.com (« Elderly population », Afrique, "
                         "2024) ; valeurs Bénin 2024/2025 : TheGlobalEconomy.com."))
    story.append(P(
        "En effectifs absolus de personnes de 65 ans et plus, les plus gros "
        "contingents d'Afrique sont le Nigeria (environ 7,1 millions), "
        "l'Afrique du Sud (environ 4,3 millions) et le Ghana (environ "
        "1,3 million). La moyenne mondiale s'établit à 10,69 % (données 2025, "
        "196 pays)."))
    story.append(P("5.2 Les pays d'Europe les plus concernés (2024)", "h2"))
    story.append(table([
        ["Rang", "Pays", "Part des 65 ans et plus (2024)"],
        ["1", "Italie", "24,62 %"],
        ["2", "Portugal", "24,53 %"],
        ["3", "Grèce", "23,94 %"],
        ["4", "Finlande", "23,90 %"],
        ["5", "Allemagne", "23,20 %"],
        ["6", "Croatie", "23,19 %"],
        ["7", "France", "22,15 %"],
        ["8", "Bulgarie", "22,03 %"],
        ["9", "Slovénie", "21,77 %"],
        ["10", "Lettonie", "21,74 %"],
        ["—", "Union européenne (UE-27)", "21,6 % en 2024 ; 22,0 % au "
         "1er janvier 2025, soit 99 millions de personnes"],
    ], widths=[1.4 * cm, 7.6 * cm, 8.0 * cm], keep=True))
    story.append(legende("Sources : Eurostat (Statistics Explained, structure de "
                         "la population au 1er janvier 2025 : Italie 24,7 %, "
                         "Portugal 24,3 %, Bulgarie 24,0 %) ; Banque mondiale / "
                         "TheGlobalEconomy.com pour le classement 2024."))


def maroc(story):
    story.append(P("6. LE MAROC — « Les personnes âgées au Maroc : analyse issue "
                   "du RGPH de 2024 » (HCP)", "h1"))
    story.append(P(
        "Tous les chiffres de cette partie proviennent du rapport du "
        "Haut-Commissariat au Plan analysé à partir du Recensement Général de "
        "la Population et de l'Habitat de 2024 (population municipale recensée "
        "au 1er septembre 2024 ; seuil retenu : 60 ans et plus).", "note"))

    story.append(P("6.1 Un vieillissement démographique rapide et irréversible", "h2"))
    story.append(table([
        ["Année (RGPH)", "Effectif des 60 ans et plus (milliers)",
         "TAAM 60 ans et plus", "TAAM population totale"],
        ["2004", "2 376", "—", "—"],
        ["2014", "3 168", "2,92 %", "1,25 %"],
        ["2024", "5 027", "4,73 %", "0,83 %"],
        ["Variation 2004-2024", "+ 2 651", "—", "—"],
    ], widths=[3.6 * cm, 6.2 * cm, 3.6 * cm, 3.6 * cm], keep=True))
    story.append(legende("Tableau 1 du rapport HCP : effectif et taux "
                         "d'accroissement de la population totale et des "
                         "personnes âgées, 2004 à 2024. La population âgée a "
                         "augmenté de 33,3 % sur 2004-2014 puis de 58,7 % sur "
                         "2014-2024 (plus que doublement en vingt ans)."))
    story.append(P(
        "En 2024, le Maroc compte un peu plus de cinq millions de personnes "
        "âgées, soit près de 14 % de l'ensemble de la population. Les femmes "
        "âgées représentent 2,576 millions contre 2,451 millions pour les "
        "hommes ; leur poids est passé de 52,3 % en 2004 à 50,8 % en 2014 puis "
        "51,2 % en 2024."))
    story.append(table([
        ["Structure de la population totale (%)", "1960", "2004", "2014", "2024"],
        ["0-14 ans", "44,4", "31,0", "28,2", "26,5"],
        ["15-59 ans", "48,4", "61,0", "62,4", "59,7"],
        ["60 ans et plus", "7,2", "8,0", "9,4", "13,8"],
    ], widths=[7.4 * cm, 2.4 * cm, 2.4 * cm, 2.4 * cm, 2.4 * cm], keep=True))
    story.append(legende("Figure 2 du rapport HCP : évolution de la structure de "
                         "la population totale du Maroc, 1960, 2004, 2014 et 2024."))

    story.append(P("6.2 Indice de vieillissement et rapport de dépendance de "
                   "vieillesse", "h2"))
    story.append(table([
        ["Indicateur", "2004", "2014", "2024"],
        ["Indice de vieillissement (PA pour 100 moins de 15 ans) — ensemble",
         "25,7", "33,4", "52,3"],
        ["— milieu urbain", "26,9", "41,9", "56,4"],
        ["— milieu rural", "24,4", "31,5", "45,5"],
        ["Rapport de dépendance de vieillesse (PA / population 15-59 ans)",
         "13,1 %", "14,9 %", "22,8 %"],
    ], widths=[10.4 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm], keep=True))
    story.append(legende("Figures 3 et 7 du rapport HCP : en 2024, on recense "
                         "près de 52 personnes âgées pour 100 jeunes de moins de "
                         "15 ans, contre 37 en 2014 et 26 en 2004 ; "
                         "l'indicateur a doublé en vingt ans."))

    story.append(P("6.3 Causes du vieillissement : la transition démographique", "h2"))
    story.append(table([
        ["Indice synthétique de fécondité (enfants par femme)", "1962", "1994",
         "2004", "2014", "2024"],
        ["Ensemble", "7,2", "3,28", "2,47", "2,21", "1,97"],
        ["Urbain", "7,77", "2,56", "2,05", "2,01", "1,80"],
        ["Rural", "6,91", "4,25", "3,06", "2,55", "2,40"],
    ], widths=[6.6 * cm, 2.08 * cm, 2.08 * cm, 2.08 * cm, 2.08 * cm, 2.08 * cm],
        keep=True))
    story.append(legende("Figure 4 du rapport HCP (série intermédiaire : 1975 : "
                         "5,91 ; 1982 : 5,52 ; 2010 : 2,19). La fécondité est "
                         "passée sous le seuil de remplacement des générations "
                         "(2,1 enfants par femme)."))
    story.append(bullet(
        "Âge moyen au premier mariage : de 17,5 ans à 24,6 ans pour les femmes "
        "et de 24 ans à 32,4 ans pour les hommes, entre 1960 et 2024."))
    story.append(bullet(
        "Prévalence contraceptive : moins de 10 % dans les années 1970, 63 % "
        "en 2004, 71 % en 2018."))
    story.append(bullet(
        "Espérance de vie à la naissance : 42,9 ans en 1952 (Nations Unies), "
        "47 ans en 1962, 74,8 ans en 2010, 77,2 ans atteints en 2024 selon le "
        "texte du rapport (série du graphique : 76,4 ans en 2024) ; urbain "
        "78,6 ans, rural 73,9 ans ; écart urbain-rural stabilisé autour de "
        "5 ans."))

    story.append(P("6.4 Variations spatiales : milieux de résidence et régions", "h2"))
    story.append(table([
        ["Part des PA dans la population (RGPH 2024, %)", "Masculin", "Féminin",
         "Total"],
        ["National", "13,5", "14,1", "13,8"],
        ["Urbain", "13,8", "14,2", "14,0"],
        ["Rural", "12,9", "13,9", "13,4"],
    ], widths=[7.4 * cm, 3.2 * cm, 3.2 * cm, 3.2 * cm], keep=True))
    story.append(table([
        ["Effectif des PA (milliers) et TAAM 2004-2024", "2004", "2014", "2024",
         "TAAM"],
        ["Urbain", "1 241", "1 880", "3 205", "4,86 %"],
        ["Rural", "1 135", "1 288", "1 822", "2,39 %"],
        ["Ensemble", "2 376", "3 168", "5 027", "3,82 %"],
    ], widths=[7.0 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm], keep=True))
    story.append(legende("Tableau 2 du rapport HCP : la population âgée urbaine "
                         "a été multipliée par plus de 2,6 entre 2004 et 2024, "
                         "la rurale par 1,6. La part des personnes âgées "
                         "citadines est passée de 52,2 % en 2004 à 59,3 % en "
                         "2014 puis 63,7 % en 2024."))
    story.append(table([
        ["Poids des PA par région (%)", "2004", "2014", "2024"],
        ["Tanger-Tétouan-Al Hoceima", "7,7", "8,4", "11,8"],
        ["Oriental", "8,7", "10,2", "16,1"],
        ["Fès-Meknès", "8,3", "9,7", "14,5"],
        ["Rabat-Salé-Kénitra", "7,3", "9,2", "14,0"],
        ["Béni Mellal-Khénifra", "8,6", "10,0", "15,2"],
        ["Casablanca-Settat", "8,0", "9,6", "14,1"],
        ["Marrakech-Safi", "8,4", "9,5", "13,6"],
        ["Drâa-Tafilalet", "7,7", "9,2", "12,8"],
        ["Souss-Massa", "8,3", "9,7", "13,4"],
        ["Guelmim-Oued Noun", "8,0", "9,7", "14,1"],
        ["Laâyoune-Sakia El Hamra", "4,0", "5,3", "8,6"],
        ["Dakhla-Oued Eddahab", "2,8", "3,1", "4,8"],
        ["Total Maroc", "8,0", "9,4", "13,8"],
    ], widths=[9.0 * cm, 2.66 * cm, 2.66 * cm, 2.68 * cm]))
    story.append(legende("Tableau 3 du rapport HCP : les régions de l'Oriental "
                         "et de Béni Mellal-Khénifra affichent des proportions "
                         "supérieures à la moyenne nationale ; les régions du "
                         "Sud (Laâyoune-Sakia El Hamra, Dakhla-Oued Eddahab) "
                         "demeurent relativement jeunes."))

    story.append(P("6.5 Distribution par âge et sexe des personnes âgées", "h2"))
    story.append(table([
        ["Groupe d'âges", "Part dans les PA (RGPH 2024, %)"],
        ["60-64 ans (« jeunes vieux »)", "34,0"],
        ["65-69 ans", "24,9"],
        ["70-74 ans", "18,7"],
        ["75-79 ans", "9,6"],
        ["80 ans et plus (« très âgées »)", "12,9"],
    ], widths=[8.5 * cm, 8.5 * cm], keep=True))
    story.append(bullet(
        "Rapport de masculinité des PA : 95,1 hommes pour 100 femmes en 2024 "
        "(91 en 2004) ; dès 65 ans, les femmes deviennent majoritaires "
        "(103 hommes pour 100 femmes à 65-69 ans ; 78 pour 100 à 80 ans et "
        "plus)."))
    story.append(bullet(
        "Extrêmes régionaux du rapport de masculinité (2024) : Oriental 90,1 "
        "(surreprésentation des femmes) ; Dakhla-Oued Eddahab 146,2 "
        "(surreprésentation des hommes)."))

    story.append(P("6.6 Profil social : état matrimonial et vie domestique", "h2"))
    story.append(bullet(
        "État matrimonial : 90,5 % des hommes âgés sont mariés contre une "
        "femme âgée sur deux ; le veuvage touche 37,6 % des femmes âgées "
        "contre 4,1 % des hommes."))
    story.append(bullet(
        "9 % des personnes âgées vivent seules ; le phénomène touche "
        "particulièrement le milieu urbain et les femmes, et s'est accentué "
        "depuis 2014 (affaiblissement des solidarités familiales "
        "traditionnelles)."))
    story.append(bullet(
        "La cohabitation intergénérationnelle reste une caractéristique "
        "majeure du modèle familial marocain."))

    story.append(P("6.7 Niveau d'instruction", "h2"))
    story.append(bullet(
        "58 % des personnes âgées ne savent ni lire ni écrire ; 72,6 % chez "
        "les femmes contre 42,8 % chez les hommes. Les difficultés se cumulent "
        "en milieu rural avec l'isolement géographique et l'accès restreint aux "
        "infrastructures de base."))

    story.append(P("6.8 Activité économique et retraite", "h2"))
    story.append(table([
        ["Taux d'activité des PA (2024, %)", "Masculin", "Féminin", "Total",
         "Urbain", "Rural"],
        ["60 ans et plus", "29,3", "3,6", "16,1", "16,3", "15,9"],
        ["60-69 ans", "40,2", "5,5", "22,7", "22,5", "23,0"],
        ["70 ans et plus", "13,2", "1,0", "6,8", "6,6", "7,2"],
    ], widths=[6.0 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm],
        keep=True))
    story.append(legende("Tableau 9 du rapport HCP : participation au marché du "
                         "travail faible (16,1 %) et en baisse constante depuis "
                         "2004."))
    story.append(table([
        ["Type d'activité des PA (RGPH 2024, %)", "Total", "Urbain", "Rural"],
        ["Personne âgée (inactif dépendant)", "31,7", "23,3", "46,3"],
        ["Femme au foyer", "24,8", "25,9", "22,8"],
        ["Retraité", "19,2", "26,8", "5,9"],
        ["Actif occupé", "13,9", "14,0", "13,8"],
        ["Infirme ou malade", "6,4", "5,9", "7,3"],
        ["Chômeur", "2,2", "2,2", "2,2"],
        ["Rentier", "0,3", "0,3", "0,2"],
        ["Autre inactif", "1,6", "1,6", "1,5"],
    ], widths=[9.0 * cm, 2.66 * cm, 2.66 * cm, 2.68 * cm]))
    story.append(legende("Tableau 10 du rapport HCP. 48,3 % des femmes âgées se "
                         "déclarent femmes au foyer (50,4 % en urbain, 44,7 % "
                         "en rural)."))
    story.append(bullet(
        "Situation dans la profession des PA actives occupées : indépendants "
        "45,1 % (urbain 41 %, rural 52,5 % ; hommes 47,4 %, femmes 28,1 %) ; "
        "secteur privé 27 % ; secteur public 14,4 % (urbain 17,3 % ; femmes "
        "22,8 % contre hommes 13,3 %) ; employeurs 5,4 %."))
    story.append(bullet(
        "Bénéficiaires d'une pension de retraite : 33,6 % des hommes et "
        "seulement 6,7 % des femmes, dont la majorité n'a jamais eu accès à un "
        "emploi formel."))

    story.append(P("6.9 Santé, handicap et couverture médicale", "h2"))
    story.append(bullet(
        "Handicap : 18,5 % des personnes âgées sont en situation de handicap ; "
        "près de 38 % au-delà de 75 ans."))
    story.append(bullet(
        "Couverture médicale : 69,2 % des personnes âgées (urbain 71,4 %, "
        "rural 65,2 % ; hommes 73,4 %, femmes 65,1 %)."))
    story.append(bullet(
        "3,2 % des personnes âgées déclarent ne bénéficier d'aucun traitement "
        "médical."))
    story.append(bullet(
        "Lieu de soins : les soins sont principalement assurés par les "
        "institutions publiques, surtout en milieu rural ; les citadins ont "
        "davantage recours aux structures privées."))

    story.append(P("6.10 Habitat et conditions de vie", "h2"))
    story.append(bullet(
        "En milieu rural : 54 % seulement des personnes âgées ont accès à "
        "l'eau courante, 40 % disposent d'une pièce d'eau et 7,7 % sont "
        "raccordées au réseau d'assainissement."))
    story.append(bullet(
        "Propriété du logement : 81,6 % des personnes âgées sont "
        "propriétaires, jusqu'à 91 % en milieu rural ; la majorité des "
        "personnes âgées urbaines disposent d'un logement équipé et relié aux "
        "infrastructures essentielles."))

    story.append(P("6.11 Analyse prospective 2024-2050 (HCP)", "h2"))
    story.append(table([
        ["Projection", "Valeur publiée"],
        ["Effectif des personnes âgées", "6 millions dès 2030 ; plus de "
         "7,5 millions en 2040 ; près de 10 millions à l'horizon 2050 "
         "(quasi-doublement d'ici 2050)"],
        ["Poids dans la population totale", "De 13,8 % aujourd'hui à 22,9 % en "
         "2050 (près d'un quart des Marocains)"],
        ["Rapport de dépendance des personnes âgées", "De 25 à 39 pour 100 "
         "adultes en âge de travailler"],
        ["Disparités attendues", "Croissance plus rapide en milieu urbain "
         "(demande renforcée sur les infrastructures de santé) ; en milieu "
         "rural, augmentation plus progressive mais dépendance maintenue envers "
         "les soins familiaux"],
    ], widths=[6.0 * cm, 11.0 * cm]))
    story.append(legende("Le rapport conclut à la nécessité d'une révision en "
                         "profondeur des politiques publiques (dépendance, "
                         "retraites, services de santé, adaptation des "
                         "logements, lutte contre l'isolement, protection "
                         "sociale) et à une « fenêtre d'opportunité » pour une "
                         "stratégie nationale intégrée."))


def benin(story):
    story.append(P("7. LE BÉNIN — INStaD / INSAE (RGPH-4) et documents du "
                   "ministère des Affaires sociales", "h1"))
    story.append(P(
        "Sources de cette partie : INStaD, « Principaux indicateurs "
        "socio-démographiques et économiques » du RGPH-4 (février 2016) ; "
        "INStaD, « Projections démographiques révisées 2014-2063 » ; Ministère "
        "des Affaires sociales et de la Microfinance, « Directives de prise en "
        "charge psychosociale des personnes âgées au niveau communautaire » "
        "(mars 2019) ; Banque mondiale (WDI).", "note"))

    story.append(P("7.1 Population et structure par âge (RGPH-4, mai 2013)", "h2"))
    story.append(table([
        ["Population totale résidente (RGPH-4, 2013)", "Effectif"],
        ["Ensemble", "10 008 749"],
        ["Hommes", "4 887 820"],
        ["Femmes", "5 120 929"],
        ["Milieu urbain", "4 460 503"],
        ["Milieu rural", "5 548 246"],
        ["Enfants en âge scolaire (6-14 ans)", "2 591 650"],
        ["Personnes en âge de voter (18 ans et +)", "4 707 271"],
        ["Population de 10 ans et +", "6 639 951"],
    ], widths=[11.0 * cm, 6.0 * cm], keep=True))
    story.append(table([
        ["Grands groupes d'âges (%)", "RGPH-1 (1979)", "RGPH-2 (1992)",
         "RGPH-3 (2002)", "RGPH-4 (2013)"],
        ["0-14 ans", "48,9", "48,6", "46,8", "46,7"],
        ["15-59 ans", "43,9", "45,4", "47,7", "48,9"],
        ["60 ans et plus", "7,2", "6,0", "5,5", "4,4"],
        ["— dont hommes", "3,7", "2,9", "2,5", "2,0"],
        ["— dont femmes", "3,5", "3,1", "3,0", "2,4"],
    ], widths=[6.6 * cm, 2.6 * cm, 2.6 * cm, 2.6 * cm, 2.6 * cm]))
    story.append(legende("Tableau 1.1 des projections INStaD : proportion de la "
                         "population du Bénin par grands groupes d'âges, "
                         "recensements de 1979 à 2013. L'âge médian s'établit à "
                         "17,7 ans chez les femmes et 15,5 ans chez les hommes "
                         "(2013)."))
    story.append(table([
        ["Indicateur (RGPH-4, 2013)", "Total", "Urbain", "Rural"],
        ["Proportion des 15-59 ans (%)", "48,9", "52,2", "46,3"],
        ["Proportion des 15-64 ans (%)", "50,5", "53,8", "47,9"],
        ["Proportion des 60 ans et + (%)", "4,4", "4,2", "4,6"],
        ["Proportion des 65 ans et + (%)", "2,8", "2,7", "2,9"],
    ], widths=[7.8 * cm, 3.06 * cm, 3.06 * cm, 3.08 * cm], keep=True))
    story.append(legende("« Principaux indicateurs socio-démographiques et "
                         "économiques », INStaD, février 2016."))

    story.append(P("7.2 Effectifs et projections de la population âgée (60 ans "
                   "et plus)", "h2"))
    story.append(table([
        ["Année", "Effectif publié", "Source citée"],
        ["2002", "374 549", "INSAE (données de recensement)"],
        ["2005", "397 411", "OMS"],
        ["2010", "452 475", "OMS"],
        ["2013", "environ 600 000", "INSAE"],
        ["2015", "523 945", "OMS"],
        ["2019", "691 183 (dont 338 679 hommes et 352 503 femmes)",
         "Projection INSAE (RGPH-4)"],
        ["2025", "1 million (atteint en 2025)", "INSAE, cité par une étude "
         "universitaire (UAC)"],
    ], widths=[2.2 * cm, 8.6 * cm, 6.2 * cm]))
    story.append(legende("Sources : Directives PEC psychosociale (mars 2019) ; "
                         "INSAE cité en 2017 ; étude de l'Université d'Abomey-"
                         "Calavi (2016) : « Elle atteindra en 2025 un million "
                         "d'âmes ». Les estimations OMS et INSAE relèvent de "
                         "méthodes différentes et sont publiées telles quelles."))
    story.append(bullet(
        "Espérance de vie à la naissance : de 42,35 ans dans les années 1970 à "
        "60,85 ans en 2016 (Banque mondiale) ; INSAE : de 59 ans en 2002 à "
        "64 ans en 2013. RGPH-3 (2002) : 59,2 ans au niveau national, 61 ans "
        "en milieu urbain et 66 ans à Cotonou."))
    story.append(bullet(
        "Projections INStaD : réalisées en 2016 sur la base du RGPH-4 pour "
        "2014-2050, puis révisées et étendues à 2063 (horizon de l'Agenda de "
        "l'Union africaine) après actualisation des indicateurs de fécondité "
        "et de mortalité de l'EDSB-V (2017-2018)."))

    story.append(P("7.3 Banque mondiale / ONU (seuil : 65 ans et plus)", "h2"))
    story.append(table([
        ["Indicateur", "Valeur", "Source"],
        ["Part des 65 ans et plus (2024)", "3,12 %", "Banque mondiale (WDI)"],
        ["Part des 65 ans et plus (2025)", "3,15 %", "Banque mondiale (WDI)"],
        ["Effectif des 65 ans et plus (2025)", "467 108 personnes (256 275 "
         "femmes ; 210 833 hommes)", "Banque mondiale (WDI), via CEIC"],
        ["Série historique 1960-2025", "Moyenne 3,88 % ; minimum 3,03 % (2016) ; "
         "maximum 6 % (1960)", "TheGlobalEconomy.com"],
        ["Comparaison mondiale", "Moyenne mondiale : 10,69 % (2025, 196 pays)",
         "TheGlobalEconomy.com"],
    ], widths=[5.6 * cm, 8.0 * cm, 3.4 * cm]))
    story.append(legende("Le classement de la Banque mondiale place le Bénin "
                         "parmi les pays les plus jeunes d'Afrique (3,12 % en "
                         "2024), loin derrière Maurice (13,53 %) et le Maroc "
                         "(8,14 %)."))

    story.append(P("7.4 Politiques, prise en charge et données complémentaires", "h2"))
    story.append(bullet(
        "Constitution du Bénin (article 26) : « L'État protège la famille et "
        "particulièrement la mère et l'enfant. Il veille sur les handicapés et "
        "les personnes âgées »."))
    story.append(bullet(
        "PAG 2021-2026 : les personnes du troisième âge sont intégrées au "
        "troisième pilier (amélioration du bien-être social et de la "
        "protection sociale) ; projets d'appui à l'intégration socio-économique "
        "des personnes vulnérables dans plusieurs communes."))
    story.append(bullet(
        "Mesures publiques citées : guide alimentaire pour les personnes "
        "âgées ; politique holistique pour le vieillissement en bonne santé et "
        "son plan d'actions ; étude diagnostique sur l'identification des "
        "besoins spécifiques des personnes âgées ; séances de soins gratuits "
        "dans certaines communes."))
    story.append(bullet(
        "Directives de prise en charge psychosociale des personnes âgées au "
        "niveau communautaire (mars 2019) : référentiel pour les acteurs "
        "publics et privés (dépendance, maltraitance, prestations par niveaux "
        "de la pyramide sociale, soins de longue durée et soins palliatifs)."))
    story.append(bullet(
        "Cadre légal en cours : avant-projet de loi portant promotion et "
        "protection des personnes âgées ; travail technique achevé et décrets "
        "d'application rédigés (plateforme des personnes âgées du Bénin)."))
    story.append(bullet(
        "Santé des personnes âgées : l'enquête STEP 2015 a montré que 57 % des "
        "personnes âgées avaient des antécédents d'hypertension et 20 % un "
        "diabète (PNLMNT, 2015)."))
    story.append(bullet(
        "Dividende démographique (INStaD, données 2019) : le déficit du cycle "
        "de vie des personnes âgées s'élève à 140,0 milliards de FCFA (1,7 % "
        "du PIB de 2019) ; la demande sociale atteint 2 855,7 milliards de "
        "FCFA (33,9 % du PIB) ; l'indice de couverture de la dépendance "
        "économique est de 75,5 %."))
    story.append(P(
        "Remarque : le document « Directives de prise en charge psychosociale » "
        "(2019) cite un poids des personnes âgées de « 5,5 % de la population "
        "totale (RGPH-4, 2013) », alors que les « Principaux indicateurs » de "
        "l'INStaD issus du même RGPH-4 publient 4,4 % (60 ans et plus) et 2,8 % "
        "(65 ans et plus). Conformément à la consigne de compilation sans "
        "modification, les deux valeurs sont restituées telles que publiées par "
        "chaque document ; l'écart relève des documents d'origine.", "note"))


def synthese(story):
    story.append(P("8. TABLEAU DE SYNTHÈSE COMPARATIVE", "h1"))
    story.append(table([
        ["Indicateur", "Maroc", "Bénin", "Afrique de l'Ouest", "Afrique",
         "UE-27"],
        ["Seuil de la source principale", "60 ans et + (HCP)", "60 ans et 65 "
         "ans et + (INStaD)", "60 ans et + (OOAS / ONU)", "60 ans et + (ONU)",
         "65 ans et + (Eurostat)"],
        ["Effectif de personnes âgées", "5,027 millions (60 ans et +, 2024)",
         "691 183 (60 ans et +, projection 2019) ; 467 108 (65 ans et +, 2025)",
         "20 millions (2022)", "78 millions (2022)", "99 millions "
         "(1er janvier 2025)"],
        ["Part dans la population", "13,8 % (60 ans et +)", "4,4 % (60 ans et "
         "+, 2013) ; 2,8 % (65 ans et +, 2013) ; 3,12 % (65 ans et +, 2024)",
         "4,7 % (2022)", "5,5 % (2022)", "22,0 % (1er janvier 2025)"],
        ["Évolution récente", "+4,73 % par an (2014-2024) contre +0,83 % pour "
         "la population totale", "Baisse du poids (7,2 % en 1979 à 4,4 % en "
         "2013) mais hausse continue des effectifs", "20 millions (4,7 %) en "
         "2022", "Croissance jusqu'à 7 % par an dans certains pays",
         "21,6 % en 2024"],
        ["Projection principale", "Près de 10 millions en 2050 (22,9 %)",
         "1 million en 2025 (INSAE)", "53 millions (6,9 %) en 2050",
         "215 millions (8,7 %) en 2050", "—"],
        ["Femmes parmi les personnes âgées", "51,2 % (2024)",
         "352 503 sur 691 183 en 2019 (51,0 %)", "53,2 % (2022)",
         "55 % (2022)", "—"],
        ["Rapport de dépendance / dépendance de vieillesse",
         "22,8 % en 2024 ; 39 pour 100 adultes en 2050", "Déficit de cycle de "
         "vie des 60 ans et + : 1,7 % du PIB (2019)", "—", "—",
         "—"],
    ], widths=[3.0 * cm, 3.2 * cm, 3.5 * cm, 2.6 * cm, 2.4 * cm, 2.3 * cm],
        fs=7.2))
    story.append(legende("Sources : HCP (RGPH 2024) ; INStaD / INSAE (RGPH-4 et "
                         "projections) ; Banque mondiale (WDI) ; OOAS-CEDEAO ; "
                         "Nations Unies (WPP 2022) ; Eurostat. Les seuils "
                         "d'âge diffèrent selon les sources (60 ans contre "
                         "65 ans) : les valeurs ne sont comparables qu'au sein "
                         "d'une même colonne et à seuil constant."))


def sources(story):
    story.append(P("9. SOURCES ET RÉFÉRENCES", "h1"))
    refs = [
        ("Haut-Commissariat au Plan (Maroc), « Les personnes âgées au Maroc : "
         "analyse issue du RGPH de 2024 »",
         "https://www.hcp.ma/file/246236/"),
        ("Haut-Commissariat au Plan (Maroc), note de synthèse — résultats du "
         "RGPH 2024",
         "https://www.hcp.ma/region-agadir/docs/docs/Note%20de%20synthese-%20"
         "Resultats%20du%20RGPH%202024%20(Version%20Francaise)%20(1.pdf"),
        ("INStaD (Bénin), « Principaux indicateurs socio-démographiques et "
         "économiques », RGPH-4, février 2016",
         "https://instad.bj/images/docs/insae-statistiques/demographiques/"
         "population/Principaux%20Indicateurs%20avec%20projections%20RGPH4/"
         "Principaux%20indicateurs%20socio%20d%C3%A9mographiques%20et%20"
         "%C3%A9conomiques%20RGPH-4.pdf"),
        ("INStaD (Bénin), « Projections démographiques révisées » 2014-2063",
         "https://instad.bj/images/docs/Actualit%C3%A9s/Projection%20r%C3%A9vis"
         "%C3%A9e.pdf"),
        ("INSAE (Bénin), synthèse des résultats du RGPH-3 (2002), dépôt UNSD",
         "https://unstats.un.org/unsd/dnss/docViewer.aspx?docID=1673"),
        ("Ministère des Affaires sociales et de la Microfinance (Bénin), "
         "« Directives de prise en charge psychosociale des personnes âgées au "
         "niveau communautaire », mars 2019",
         "https://www.afro.who.int/sites/default/files/2022-06/Directives%20PEC"
         "%20psychosociale%20des%20PA%20en%20communaut%C3%A9.pdf"),
        ("OOAS / CEDEAO, « 2020-2024 Regional Strategic Plan on Healthy Ageing "
         "in ECOWAS Region »",
         "https://www.wahooas.org/web-ooas/sites/default/files/publications/"
         "2265/2020-2024-regional-strategic-plan-healthy-ageing-ecowas-region.pdf"),
        ("OOAS / CEDEAO, termes de référence de l'évaluation externe finale du "
         "plan stratégique 2020-2024 (stratégie 2026-2030)",
         "https://data.wahooas.org/tenders/uploads/attachment/document/7101/"
         "TdR_recrutement_cabinet_pour_re%CC%81aliser_l_e%CC%81valuation_"
         "externe_finale_FRC.pdf"),
        ("APS (décembre 2026), atelier d'Abuja : Plan stratégique 2027-2031 et "
         "Réseau de recherche RR SPA AO",
         "https://aps.sn/geriatrie-le-professeur-mamadou-coume-nomme-a-la-tete-"
         "de-deux-instances-africaines/"),
        ("UN DESA, Division de la population — thème « Ageing » (World "
         "Population Ageing)",
         "https://www.un.org/development/desa/pd/themes/ageing"),
        ("UN DESA, « Strengthening data collection to address ageing in Africa »",
         "https://www.un.org/fr/desa/strengthening-data-collection-address-"
         "ageing-africa"),
        ("UNSD, Demographic Yearbook (données de recensement par âge et sexe)",
         "https://unstats.un.org/unsd/demographic-social/products/dyb/"),
        ("Nations Unies, World Population Prospects 2022, repris par "
         "« L'Afrique face au vieillissement annoncé de sa population » "
         "(CEPED / revue Population, 2024)",
         "https://shs.cairn.info/l-afrique-face-vieillissement-annonce-"
         "population-1000000149025-page-1?lang=fr"),
        ("CEPED, « Les relations intergénérationnelles en Afrique : approche "
         "plurielle »",
         "https://www.ceped.org/IMG/pdf/les_relations_intergenerationnelles_"
         "en_afrique_approche_plurielle.pdf"),
        ("Banque mondiale (WDI) / TheGlobalEconomy.com, classement « Elderly "
         "population », Afrique, 2024",
         "https://www.theglobaleconomy.com/rankings/elderly_population/Africa/"),
        ("Banque mondiale (WDI) / TheGlobalEconomy.com, « Benin: Population "
         "ages 65 and above »",
         "https://www.theglobaleconomy.com/Benin/elderly_population/"),
        ("CEIC, « Benin Population Total Aged 65 and above » (WDI)",
         "https://www.ceicdata.com/en/benin/population-and-urbanization-"
         "statistics/bj-population-total-aged-65-and-above"),
        ("Eurostat, Statistics Explained — structure de la population au "
         "1er janvier 2025",
         "https://ec.europa.eu/eurostat/statistics-explained/SEPDF/cache/"
         "1271.pdf"),
        ("UNFPA Maroc, « Intelligence démographique et politiques publiques : "
         "bâtir la résilience face au vieillissement »",
         "https://morocco.unfpa.org/fr/news/intelligence-d%C3%A9mographique-"
         "et-politiques-publiques-b%C3%A2tir-la-r%C3%A9silience-face-au-"
         "vieillissement"),
        ("AFRISTAT / UEMOA, annuaire statistique du Bénin (données de "
         "recensement harmonisées)",
         "https://www.afristat.org/wp-content/uploads/2022/02/structBJ.pdf"),
        ("CEPED-Meknès, « Les défis urbains du vieillissement au Bénin » "
         "(vieillissement de la population dans les pays du Sud)",
         "https://archives.ceped.org/meknes/spipbf13.html?article64="),
    ]
    for i, (titre, url) in enumerate(refs, 1):
        story.append(P("[%d] %s" % (i, titre), "source_ligne"))
        story.append(P('<font color="#1F4E79">%s</font>' % url, "legende"))
    story.append(Spacer(1, 0.4 * cm))
    story.append(P(
        "Document de synthèse établi le 26 décembre 2026. Les données sont "
        "reproduites à l'identique des documents sources ; toute citation doit "
        "renvoyer au document original de l'institution concernée.", "note"))


def pied(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(GRIS)
    canvas.drawString(2 * cm, 1.1 * cm,
                      "Les personnes âgées — compilation des sources officielles "
                      "(HCP, INStaD, OOAS-CEDEAO, ONU, Banque mondiale, Eurostat)")
    canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, "Page %d" % doc.page)
    canvas.setStrokeColor(GRILLE)
    canvas.setLineWidth(0.5)
    canvas.line(2 * cm, 1.35 * cm, A4[0] - 2 * cm, 1.35 * cm)
    canvas.restoreState()


def main():
    doc = SimpleDocTemplate(
        "/home/user/cap-mentor/Compilation_personnes_agees_Maroc_Benin_"
        "AfriqueOuest.pdf",
        pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=1.8 * cm, bottomMargin=1.8 * cm,
        title="Les personnes âgées au Maroc, au Bénin, en Afrique de l'Ouest "
              "et dans le monde",
        author="Compilation des sources officielles",
    )
    story = []
    titre_page(story)
    note_metho(story)
    cadre_mondial(story)
    afrique(story)
    afrique_ouest(story)
    comparaison_intl(story)
    maroc(story)
    benin(story)
    synthese(story)
    sources(story)
    doc.build(story, onFirstPage=pied, onLaterPages=pied)
    print("PDF généré.")


if __name__ == "__main__":
    main()
