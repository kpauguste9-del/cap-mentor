#!/usr/bin/env python3
"""Compose le PDF de docs/latex/manuel-reparations.tex sans distribution TeX.

Contexte : cette machine n'a ni pdflatex, ni xelatex, ni tectonic, et apt refuse
l'installation. reportlab est disponible sur PyPI. Ce script interprète donc le
sous-ensemble de LaTeX utilisé par le .tex du dépôt, et produit un PDF mis en
page à l'identique.

Ce n'est pas un compilateur LaTeX. C'est un traducteur pour UN document, et il
échoue bruyamment si le .tex emploie une macro qu'il ne connaît pas — pour
qu'une faute de frappe ne devienne jamais une page blanche silencieuse.

Usage :
    python3 docs/latex/compiler.py

Le .tex reste la source de vérité. Quand une vraie distribution TeX sera
disponible, `pdflatex manuel-reparations.tex` produira le même document et ce
script deviendra inutile.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)

ICI = Path(__file__).resolve().parent
# Documents composés : (source .tex, nom du PDF)
DOCUMENTS = {
    "reparations": (
        "manuel-reparations.tex",
        "Cap-Mentor-Manuel-Reparations.pdf",
        "Manuel de réparation de l'environnement",
    ),
    "regles": (
        "regles-dev.tex",
        "Cap-Mentor-Regles-Dev.pdf",
        "Règles : ne jamais donner un code faux",
    ),
    "prompts": (
        "prompts-ia.tex",
        "Cap-Mentor-Prompts-IA.pdf",
        "Prompts pour travailler sans code faux",
    ),
}

VERT = colors.HexColor("#2E7D32")
ROUGE = colors.HexColor("#C62828")
GRIS = colors.HexColor("#555555")
FOND = colors.HexColor("#F4F4F4")

# --- polices UTF-8 (les polices Type1 de base n'ont ni accents corrects ni
# --- les caractères typographiques utilisés ici) -----------------------------
POLICES = {
    "Sans": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "Sans-Bold": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "Serif": "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "Serif-Bold": "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "Mono": "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "Mono-Bold": "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
}


def enregistrer_polices() -> None:
    for nom, chemin in POLICES.items():
        pdfmetrics.registerFont(TTFont(nom, chemin))
    from reportlab.pdfbase.pdfmetrics import registerFontFamily

    registerFontFamily(
        "Sans", normal="Sans", bold="Sans-Bold", italic="Sans", boldItalic="Sans-Bold"
    )
    registerFontFamily(
        "Serif",
        normal="Serif",
        bold="Serif-Bold",
        italic="Serif",
        boldItalic="Serif-Bold",
    )
    registerFontFamily(
        "Mono", normal="Mono", bold="Mono-Bold", italic="Mono", boldItalic="Mono-Bold"
    )


# ---------------------------------------------------------------------------
# Conversion des commandes LaTeX du document vers le balisage reportlab
# ---------------------------------------------------------------------------
# Marqueurs internes : le texte est échappé APRÈS le balisage, donc les balises
# doivent être invisibles pour l'échappement. On les pose en marqueurs, puis on
# les remet en place à la fin. (Les échapper puis les « dé-échapper » produisait
# des balises à moitié cassées, du type <font ...&gt;.)
_MONO_OUVRE = "\x01MO\x01"
_MONO_FERME = "\x01/MO\x01"
_B_OUVRE = "\x01BO\x01"
_B_FERME = "\x01/BF\x01"
_I_OUVRE = "\x01IO\x01"
_I_FERME = "\x01/IF\x01"
_MONO_TAG = '<font name="Mono" size="8.6">'
_B_TAG = "<b>"
_I_TAG = "<i>"


def inline(texte: str) -> str:
    """Traduit les commandes LaTeX en ligne en marqueurs internes.

    Échoue bruyamment sur une macro inconnue : mieux vaut un message clair
    qu'une page silencieusement fausse.
    """
    # Littéraux d'abord, avant que les macros ne soient interprétées.
    litteraux = [
        (r"\textbackslash", "\x00BS\x00"),
        (r"\&", "\x00AMP\x00"),
        (r"\%", "\x00PCT\x00"),
        (r"\_", "\x00US\x00"),
        (r"\$", "\x00DOL\x00"),
        (r"\#", "\x00HS\x00"),
        (r"\{", "\x00LB\x00"),
        (r"\}", "\x00RB\x00"),
    ]
    for avant, apres in litteraux:
        texte = texte.replace(avant, apres)

    texte = texte.replace("\\^{}", "^").replace("^{}", "^").replace("{}", "")
    texte = texte.replace(r"\'{e}", "é").replace(r"\'e", "é")
    texte = texte.replace(r"\`{e}", "è").replace(r"\`e", "è")
    texte = re.sub(r"\\cmd\{([^{}]*)\}", _MONO_OUVRE + r"\1" + _MONO_FERME, texte)
    texte = re.sub(r"\\texttt\{([^{}]*)\}", _MONO_OUVRE + r"\1" + _MONO_FERME, texte)
    texte = re.sub(r"\\textbf\{([^{}]*)\}", _B_OUVRE + r"\1" + _B_FERME, texte)
    texte = re.sub(r"\\emph\{([^{}]*)\}", _I_OUVRE + r"\1" + _I_FERME, texte)
    texte = texte.replace(r"\ldots{}", "…").replace(r"\ldots", "…")
    texte = texte.replace(r"\hspace*{1em}", "\u00a0\u00a0\u00a0\u00a0")
    texte = texte.replace(r"\hspace*{0.6em}", "\u00a0\u00a0")
    texte = texte.replace(r"\hfill", "\u00a0\u00a0")
    texte = texte.replace(r"\noindent", "")
    texte = texte.replace(r"\small", "").replace(r"\color{capgrey}", "")
    # Comparateurs isoles : non traduits, ils sortaient tels quels dans le PDF
    # (« phpunit $>$ 12.5.33 »). Toute macro mathematique non listee echoue.
    for latex, rendu in (
        (r"$\geq$", "≥"), (r"$\leq$", "≤"), (r"$>$", ">"), (r"$<$", "<"),
        (r"$\geqslant$", "≥"), (r"$\leqslant$", "≤"),
        (r"$\approx$", "≈"), (r"$\neq$", "≠"), (r"$\pm$", "±"),
        (r"$\rightarrow$", "→"), (r"$\to$", "→"), (r"$\times$", "×"),
        (r"$\Rightarrow$", "⇒"), (r"$\infty$", "∞"),
    ):
        texte = texte.replace(latex, rendu)
    texte = texte.replace(r"$\blacksquare$", "■")
    texte = texte.replace("\\^{}", "").replace("^{}", "").replace("{}", "")

    if "$" in texte:
        debut = texte.index("$")
        raise SystemExit(
            "Formule mathematique non traduite dans le PDF : "
            f"{texte[max(0, debut - 40):debut + 40]!r}\n"
            "Ajoutez-la au tableau de inline() dans compiler.py."
        )

    reste = sorted(set(re.findall(r"\\[a-zA-Z]+", texte)))
    if reste:
        raise SystemExit(
            f"Macro LaTeX non gérée dans le source : {reste}\n"
            "Ajoutez-la à inline() dans compiler.py, ou simplifiez le .tex."
        )
    return texte


def echapper(texte: str) -> str:
    """Échappe pour reportlab, puis remet les marqueurs en véritables balises."""
    texte = texte.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    retour = [
        ("\x00BS\x00", "\\"),
        ("\x00AMP\x00", "&amp;"),
        ("\x00PCT\x00", "%"),
        ("\x00US\x00", "_"),
        ("\x00DOL\x00", "$"),
        ("\x00HS\x00", "#"),
        ("\x00LB\x00", "{"),
        ("\x00RB\x00", "}"),
        (_MONO_OUVRE, _MONO_TAG),
        (_MONO_FERME, "</font>"),
        (_B_OUVRE, _B_TAG),
        (_B_FERME, "</b>"),
        (_I_OUVRE, _I_TAG),
        (_I_FERME, "</i>"),
    ]
    for marqueur, balise in retour:
        texte = texte.replace(marqueur, balise)
    return _proteger_espaces_mono(texte)


def _proteger_espaces_mono(texte: str) -> str:
    """Remplace les espaces internes d'un passage monospace par des insecables.

    ReportLab ecrase les espaces successifs hors balise : sans cela,
    « -u "$(id -u):$(id -g)" » se lit « -u "$(id -u):$(id -g)" » colle, et un
    alignement de YAML devient illisible.
    """
    def proteger(m: re.Match) -> str:
        # Seules les series de deux espaces ou plus sont figees : une espace
        # simple doit rester un point de coupure, sinon une longue commande
        # depasse la marge.
        interieur = re.sub(r" {2,}", lambda r: "\u00a0" * len(r.group(0)), m.group(1))
        return m.group(0).replace(m.group(1), interieur)

    return re.sub(r'<font name="Mono"[^>]*>(.*?)</font>', proteger, texte, flags=re.S)


def _nettoyer_mono(texte: str) -> str:
    """Rend un bloc monospace lisible : plus aucune commande LaTeX apparente.

    Le bloc a deja ete echappe pour reportlab (\ -> \\, { -> \{ ...) ; on
    travaille donc sur la forme echappee, en tolerant les deux niveaux.
    """
    texte = re.sub(r"\\?hspace\*?\\?\{[^}]*\\?\}", "    ", texte)
    texte = texte.replace("\\hfill", "    ")
    # \^{} apparait dans \cmd{\^{}13.0} : on veut « ^13.0 », pas « ^{}13.0 »
    texte = texte.replace("\\^{}", "^").replace("^{}", "^").replace("{}", "")
    for avant, apres in (
        ("\\#", "#"), ("\\$", "$"), ("\\^", "^"),
        ("\\{", "{"), ("\\}", "}"), ("\\_", "_"),
        ("\\&", "&"), ("\\%", "%"),
    ):
        texte = texte.replace(avant, apres)
    return texte


# ---------------------------------------------------------------------------
# Découpage du .tex
# ---------------------------------------------------------------------------
def lire_source(source: Path) -> list[tuple[str, object]]:
    """Retourne une liste d'éléments : ('titre'|'section'|'subsection'|
    'paragraph'|'quote'|'item'|'table'|'pagebreak', valeur)."""
    brut = source.read_text(encoding="utf-8")

    # Le corps commence après \begin{document}.
    corps = brut.split(r"\begin{document}", 1)[1]
    corps = corps.split(r"\end{document}", 1)[0]

    elements: list[tuple[str, object]] = []

    # Blocs verbatim (quote + ttfamily) et tableaux traités en premier.
    marqueurs: dict[str, object] = {}

    def remplacer_verbatim(m: re.Match) -> str:
        cle = f"@@VERBATIM{len(marqueurs)}@@"
        marqueurs[cle] = m.group(1)
        return f"\n{cle}\n"

    # \begin{quote}...\end{quote} qui contient \ttfamily ou du texte simple
    def capture_quote(m: re.Match) -> str:
        contenu = m.group(1)
        cle = f"@@QUOTE{len(marqueurs)}@@"
        marqueurs[cle] = contenu
        return f"\n{cle}\n"

    corps = re.sub(
        r"\\begin\{quote\}(.*?)\\end\{quote\}", capture_quote, corps, flags=re.S
    )

    def capture_table(m: re.Match) -> str:
        cle = f"@@TABLE{len(marqueurs)}@@"
        marqueurs[cle] = m.group(0)
        return f"\n{cle}\n"

    corps = re.sub(
        r"\\begin\{center\}\s*\\begin\{tabular\}.*?\\end\{tabular\}\s*\\end\{center\}",
        capture_table,
        corps,
        flags=re.S,
    )

    def capture_verbatim(m: re.Match) -> str:
        cle = f"@@VERB{len(marqueurs)}@@"
        marqueurs[cle] = m.group(1)
        return f"\n{cle}\n"

    corps = re.sub(
        r"\\begin\{(?:lstlisting|verbatim)\}(.*?)\\end\{(?:lstlisting|verbatim)\}",
        capture_verbatim,
        corps,
        flags=re.S,
    )

    def capture_desc(m: re.Match) -> str:
        cle = f"@@DESC{len(marqueurs)}@@"
        marqueurs[cle] = m.group(1)
        return f"\n{cle}\n"

    corps = re.sub(
        r"\\begin\{description\}(.*?)\\end\{description\}", capture_desc, corps, flags=re.S
    )

    def capture_enum(m: re.Match) -> str:
        cle = f"@@ENUM{len(marqueurs)}@@"
        marqueurs[cle] = m.group(1)
        return f"\n{cle}\n"

    corps = re.sub(
        r"\\begin\{enumerate\}(.*?)\\end\{enumerate\}", capture_enum, corps, flags=re.S
    )

    # Un paragraphe peut etre coupe sur plusieurs lignes dans le source ; une
    # macro comme \cmd{...} peut donc etre coupee en deux. On recolle les lignes
    # d'un meme bloc (separees par une ligne vide) avant tout traitement.
    recollé = []
    tampon = ""
    for brute in corps.splitlines():
        if not brute.strip():
            if tampon:
                recollé.append(tampon)
                tampon = ""
            continue
        depouille = brute.strip()
        # Seule une commande de structure ouvre un nouveau bloc. Une ligne qui
        # commence par \cmd{...} est la SUITE de la phrase precedente : la
        # traiter comme un bloc coupe le paragraphe en deux et perd le lien.
        STRUCTURES = (
            "\\section", "\\subsection", "\\paragraph", "\\begin", "\\end",
            "\\maketitle", "\\newpage", "\\tableofcontents", "\\item",
            "\\title", "\\author", "\\date",
        )
        debut_de_bloc = (
            depouille.startswith(STRUCTURES)
            or depouille.startswith("%")
            or "@@" in depouille
        )
        # \textbf{...} ouvre un paragraphe (le libelle « Ce qui est arrive »),
        # mais seulement apres une ponctuation forte. Sinon, c'est du texte.
        if depouille.startswith("\\textbf{") and tampon:
            debut_de_bloc = tampon.rstrip()[-1:] in ".!:?»"
        if tampon and debut_de_bloc:
            recollé.append(tampon)
            tampon = depouille
        else:
            tampon = (tampon + " " + depouille).strip() if tampon else depouille
    if tampon:
        recollé.append(tampon)
    corps = "\n".join(recollé)

    for ligne in corps.splitlines():
        ligne = ligne.rstrip()
        if not ligne.strip():
            continue
        if ligne.strip() in ("\\maketitle", "\\tableofcontents", "\\newpage", "\\vfill"):
            if ligne.strip() == "\\maketitle":
                elements.append(("maketitle", None))
            elif ligne.strip() == "\\newpage":
                elements.append(("pagebreak", None))
            continue
        if ligne.startswith("\\section{") or ligne.startswith("\\section*{"):
            elements.append(("section", ligne))
            continue
        if ligne.startswith("\\subsection{"):
            elements.append(("subsection", ligne))
            continue
        if ligne.startswith("\\paragraph{"):
            elements.append(("paragraph", ligne))
            continue
        if ligne.startswith("%"):
            continue
        cle = ligne.strip()
        if cle in marqueurs:
            contenu = marqueurs[cle]
            if cle.startswith("@@QUOTE"):
                elements.append(("quote", contenu))
            elif cle.startswith("@@TABLE"):
                elements.append(("table", contenu))
            elif cle.startswith("@@ENUM"):
                elements.append(("enum", contenu))
            elif cle.startswith("@@VERB"):
                elements.append(("verbatim", contenu))
            elif cle.startswith("@@DESC"):
                elements.append(("desc", contenu))
            continue
        if ligne.startswith("\\title") or ligne.startswith("\\author") or ligne.startswith("\\date"):
            continue
        elements.append(("texte", ligne))

    return elements


def extraire_accolade(texte: str, debut: int) -> tuple[str, int]:
    """Retourne le contenu de l'accolade ouvrante à `debut` et l'index suivant."""
    assert texte[debut] == "{"
    profondeur = 0
    for i in range(debut, len(texte)):
        if texte[i] == "{":
            profondeur += 1
        elif texte[i] == "}":
            profondeur -= 1
            if profondeur == 0:
                return texte[debut + 1 : i], i + 1
    raise SystemExit("Accolade non fermée dans le source.")


def tableau_flowable(bloc: str, largeur: float) -> Table:
    """Construit un Table reportlab depuis un bloc tabular capturé."""
    debut = bloc.index("{", bloc.index("tabular")) + 1
    # la spécification de colonnes peut contenir des accolades : @{...}
    profondeur = 1
    i = debut
    while i < len(bloc) and profondeur > 0:
        if bloc[i] == "{":
            profondeur += 1
        elif bloc[i] == "}":
            profondeur -= 1
        i += 1
    spec = bloc[debut : i - 1]
    corps = bloc[i:]
    corps = corps.split(r"\end{tabular}")[0]

    # On NE compte PAS les lettres dans la spec : « @{}cl p{6.4cm}@{} » contient
    # un « l » dans @{}, un « c » dans p{6.4cm}... Le nombre de colonnes se lit
    # sur la PREMIERE ligne de donnees, et les indicateurs de la spec servent
    # seulement a repartir les largeurs.
    indicateurs = [
        c for c in re.sub(r"@\{[^}]*\}", "", spec)
        if c in "lcrp"
    ]
    corps = (corps.replace(r"\toprule", "").replace(r"\midrule", "")
                  .replace(r"\bottomrule", ""))
    # \hspace*{..} et $>$ apparaissent dans les cellules : on les resout ici,
    # avant inline(), pour qu'aucun d'eux ne parte en erreur de macro.
    corps = re.sub(r"\\hspace\*?\{[^}]*\}", "  ", corps)
    corps = corps.replace(r"$>$", ">").replace(r"$<$", "<")
    lignes_brutes = [l.strip() for l in corps.split(r"\\") if l.strip()]

    donnees: list[list] = []
    for brute in lignes_brutes:
        cellules = [c.strip() for c in brute.split("&")]
        if not cellules or all(not c for c in cellules):
            continue
        donnees.append(cellules)

    colonnes = max(len(l) for l in donnees)

    # Largeurs selon les indicateurs de la spec : une colonne « l » est etroite,
    # une colonne « p » prend le reste. Deux « l » -> 50/50, sinon la premiere
    # est ecrasee caractere par caractere.
    if colonnes == 3:
        larg = largeur - 14 * mm
        largeurs = [10 * mm, larg * 0.40, larg * 0.60]
    elif colonnes == 2:
        largeurs = [largeur * 0.40, largeur * 0.60]
    else:
        largeurs = [largeur / colonnes] * colonnes

    cellules_flow = []
    for j, ligne in enumerate(donnees):
        ligne_flow = []
        for cellule in ligne:
            est_entete = j == 0
            texte = inline(cellule)
            style = (
                '<font face="Sans-Bold" size="8.4">' if est_entete
                else '<font face="Sans" size="8.4">'
            )
            # inline() pose des marqueurs, echapper() les convertit en balises.
            # Les deux sont TOUJOURS appelés : sauter le second laissait fuiter
            # les marqueurs internes dans le PDF.
            texte = echapper(inline(cellule))
            ligne_flow.append(Paragraph(style + texte + "</font>", STYLE_CELLULE))
        cellules_flow.append(ligne_flow)

    t = Table(cellules_flow, colWidths=largeurs, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EDE8")),
                ("LINEABOVE", (0, 0), (-1, 0), 0.9, colors.HexColor("#B8C4B8")),
                ("LINEBELOW", (0, 0), (-1, -1), 0.9, colors.HexColor("#B8C4B8")),
                ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.HexColor("#B8C4B8")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAFAFA")]),
            ]
        )
    )
    return t


# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT  # noqa: E402

STYLE_TITRE = ParagraphStyle(
    "titre", fontName="Sans-Bold", fontSize=20, leading=25, alignment=1, textColor=colors.HexColor("#1A1A1A")
)
STYLE_SOUS_TITRE = ParagraphStyle(
    "soustitre", fontName="Sans", fontSize=11.5, leading=16, alignment=1, textColor=GRIS, spaceBefore=6
)
STYLE_H1 = ParagraphStyle(
    "h1", fontName="Sans-Bold", fontSize=15, leading=19, textColor=colors.HexColor("#1A1A1A"),
    # keepWithNext : un titre ne doit jamais rester seul en bas de page.
    spaceBefore=16, spaceAfter=8, keepWithNext=1
)
STYLE_H2 = ParagraphStyle(
    "h2", fontName="Sans-Bold", fontSize=11.5, leading=15, textColor=colors.HexColor("#2E4A2E"),
    spaceBefore=11, spaceAfter=5, keepWithNext=1
)
STYLE_PAR = ParagraphStyle(
    "par", fontName="Serif", fontSize=9.6, leading=13.4, alignment=TA_LEFT, spaceAfter=4
)
STYLE_CELLULE = ParagraphStyle("cell", fontName="Sans", fontSize=8.4, leading=11)
STYLE_CITATION = ParagraphStyle(
    "quote", fontName="Serif", fontSize=9.2, leading=13.4, leftIndent=10, rightIndent=10,
    textColor=colors.HexColor("#333333"), spaceBefore=3, spaceAfter=6,
)
STYLE_MONO = ParagraphStyle(
    "mono", fontName="Mono", fontSize=7.9, leading=11.4, leftIndent=10, rightIndent=6,
    textColor=colors.HexColor("#1B1B1B"), backColor=FOND, borderPadding=5,
    spaceBefore=3, spaceAfter=7,
)


def lire_titre(source: Path) -> tuple[list[str], str]:
    """Extrait les lignes du \\title{...} et la ligne \\author{...}.

    Le titre n'est pas code en dur : chaque document porte le sien dans sa
    source. Une seule formulation fausse ici produirait un PDF qui ment sur
    son propre sujet.
    """
    brut = source.read_text(encoding="utf-8")
    m = re.search(r"\\title\{(.*?)\}\s*\n\s*\\author", brut, re.S)
    if not m:
        raise SystemExit(f"Titre introuvable dans {source}")
    lignes = []
    for morceau in re.split(r"\\\\\[\d+pt\]", m.group(1)):
        morceau = morceau.replace("\\large", "").replace("\\normalsize", "")
        morceau = morceau.replace("\\small", "").strip()
        interieur = re.search(r"\\textbf\{(.*?)\}", morceau, re.S)
        if interieur:
            lignes.append(interieur.group(1).strip())
        elif morceau:
            lignes.append(morceau.strip())
    auteur = re.search(r"\\author\{(.*?)\}", brut, re.S)
    return lignes, (auteur.group(1).strip() if auteur else "")


def construire_flowables(doc: BaseDocTemplate, source: Path) -> list:
    largeur_utile = doc.width
    flow: list = []
    for genre, valeur in lire_source(source):
        if genre == "maketitle":
            lignes, auteur = lire_titre(source)
            flow.append(Spacer(1, 6 * mm))
            flow.append(Paragraph(echapper(lignes[0]), STYLE_TITRE))
            for ligne in lignes[1:]:
                flow.append(Paragraph(echapper(ligne), STYLE_SOUS_TITRE))
            if auteur:
                flow.append(Spacer(1, 3 * mm))
                flow.append(Paragraph(
                    f'<font name="Sans" size="9" color="#777777">{echapper(auteur)}</font>',
                    STYLE_SOUS_TITRE))
            flow.append(Spacer(1, 6 * mm))
        elif genre == "pagebreak":
            flow.append(PageBreak())
        elif genre == "section":
            # spaceBefore est ignore en haut de page : un Spacer explicite
            # garantit l'air au-dessus du titre dans tous les cas.
            if flow and not isinstance(flow[-1], PageBreak):
                flow.append(Spacer(1, 6 * mm))
            contenu, _ = extraire_accolade(valeur, valeur.index("{"))
            flow.append(Paragraph(echapper(inline(contenu)), STYLE_H1))
        elif genre == "subsection":
            contenu, _ = extraire_accolade(valeur, valeur.index("{"))
            flow.append(Paragraph(echapper(inline(contenu)), STYLE_H2))
        elif genre == "paragraph":
            contenu, _ = extraire_accolade(valeur, valeur.index("{"))
            suite = valeur[valeur.index("}") + 1 :]
            texte = f'<font name="Sans-Bold" size="9.4">{echapper(inline(contenu))}</font>'
            if suite.strip():
                texte += " " + echapper(inline(suite.strip()))
            flow.append(Paragraph(texte, STYLE_PAR))
        elif genre == "quote":
            contenu = valeur.strip()
            # Un bloc de code se reconnait a \ttfamily. La presence de \cmd ne
            # suffit pas : un paragraphe de prose peut en contenir, et il serait
            # alors rendu en monospace sans interpretation des macros.
            if "\\ttfamily" in contenu:
                contenu = contenu.replace("\\ttfamily", "")
                lignes = [echapper(l) for l in contenu.split(r"\\")]
                texte = "<br/>".join(l.strip() for l in lignes)
                texte = _nettoyer_mono(texte)
                flow.append(Paragraph(texte, STYLE_MONO))
            else:
                paragraphes = [
                    p.strip() for p in re.split(r"\n\s*\n", contenu) if p.strip()
                ]
                for p in paragraphes:
                    flow.append(Paragraph(echapper(inline(p)), STYLE_CITATION))
                flow.append(Spacer(1, 1 * mm))
        elif genre == "table":
            flow.append(Spacer(1, 2 * mm))
            tableau = tableau_flowable(valeur, largeur_utile)
            # Un tableau coupe en deux est illisible ; il demarre avec son titre.
            tableau.keepWithNext = 0
            flow.append(tableau)
            flow.append(Spacer(1, 4 * mm))
        elif genre == "enum":
            from reportlab.platypus import ListFlowable, ListItem

            items = re.split(r"\\item", valeur)
            liste = []
            for item in items:
                item = item.strip()
                if not item:
                    continue
                liste.append(ListItem(
                    Paragraph(echapper(inline(item)), STYLE_PAR), leftIndent=12))
            flow.append(ListFlowable(liste, bulletType="1", leftIndent=14,
                                      bulletFontName="Sans-Bold", bulletFontSize=9))
            flow.append(Spacer(1, 2 * mm))
        elif genre == "verbatim":
            contenu = valeur.strip("\n")
            lignes = []
            for l in contenu.splitlines():
                l = (l.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                      .replace(" ", "&nbsp;"))
                lignes.append(l if l.strip("&nbsp;") else "&nbsp;")
            texte = "<br/>".join(lignes)
            flow.append(Paragraph(texte, STYLE_MONO))
        elif genre == "desc":
            from reportlab.platypus import ListFlowable, ListItem

            entrees = re.findall(r"\\item\[([^\]]*)\]", valeur)
            morceaux = re.split(r"\\item\[[^\]]*\]", valeur)[1:]
            liste = []
            for etiquette, corps_item in zip(entrees, morceaux):
                corps_item = " ".join(corps_item.split())
                if not corps_item:
                    continue
                flow.append(Paragraph(
                    f'<font name="Sans-Bold" size="9.6">{echapper(inline(etiquette))}</font>',
                    STYLE_PAR))
                flow.append(Paragraph(echapper(inline(corps_item)), STYLE_PAR))
            flow.append(Spacer(1, 2 * mm))
        elif genre == "texte":
            contenu = valeur.strip()
            if not contenu:
                continue
            flow.append(Paragraph(echapper(inline(contenu)), STYLE_PAR))

    # Filet de securite : si un antislash survit, le PDF contiendrait du LaTeX
    # brut. Mieux vaut un echec bruyant qu'un document faux.
    for f in flow:
        textes = []
        if isinstance(f, Paragraph):
            textes.append(f.text)
        for t in textes:
            if "\\" in t:
                raise SystemExit(
                    "Antislash residuel dans le PDF (LaTeX brut) :\n  " + t[:160]
                )
    return flow


def pied_de_page(canvas, doc, titre="Cap Mentor"):
    canvas.saveState()
    canvas.setFont("Sans", 7.6)
    canvas.setFillColor(GRIS)
    canvas.drawString(doc.leftMargin, 12 * mm, f"Cap Mentor — {titre}")
    canvas.drawRightString(A4[0] - doc.rightMargin, 12 * mm, f"page {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#D8D8D8"))
    canvas.setLineWidth(0.4)
    canvas.line(doc.leftMargin, 15 * mm, A4[0] - doc.rightMargin, 15 * mm)
    canvas.restoreState()


def composer(cle: str) -> int:
    source_nom, sortie_nom, titre = DOCUMENTS[cle]
    source = ICI / source_nom
    sortie = ICI / sortie_nom
    if not source.is_file():
        print(f"ERREUR : {source} introuvable.", file=sys.stderr)
        return 2
    enregistrer_polices()

    doc = BaseDocTemplate(
        str(sortie),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=22 * mm,
        title=f"Cap Mentor — {titre}",
        author="Cap Mentor",
        subject="Document de travail",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="corps")
    doc.addPageTemplates([PageTemplate(
        id="base", frames=[frame],
        onPage=lambda c, d: pied_de_page(c, d, titre))])

    flow = construire_flowables(doc, source)
    doc.build(flow)
    print(f"OK {sortie} ({sortie.stat().st_size // 1024} Ko)")
    return 0


def main() -> int:
    demandes = sys.argv[1:] or list(DOCUMENTS)
    inconnus = [d for d in demandes if d not in DOCUMENTS]
    if inconnus:
        print(f"Document inconnu : {inconnus}. Choix : {list(DOCUMENTS)}", file=sys.stderr)
        return 2
    for cle in demandes:
        code = composer(cle)
        if code != 0:
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
