"""Fiche descriptive du porteur de projet (Word, à compléter), puis PDF via LibreOffice."""
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

CO = RGBColor(0x12, 0x40, 0xE0); INK = RGBColor(0x0F, 0x14, 0x24); SOFT = RGBColor(0x4A, 0x52, 0x68)
BLANK = "à compléter"

d = Document()
for s in d.sections:
    s.top_margin = s.bottom_margin = Cm(1.6); s.left_margin = s.right_margin = Cm(1.9)
st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5); st.font.color.rgb = INK

def shade(cell, hex_):
    tc = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hex_); tc.append(sh)

def para(text="", size=10.5, bold=False, color=INK, after=4, align=None):
    p = d.add_paragraph(); p.paragraph_format.space_after = Pt(after)
    if align: p.alignment = align
    r = p.add_run(text); r.font.size = Pt(size); r.bold = bold; r.font.color.rgb = color
    return p

def heading(text):
    p = para(text.upper(), 10, True, CO, after=3); p.paragraph_format.space_before = Pt(10)

def table(rows, w=(5.2, 12.2)):
    t = d.add_table(rows=0, cols=2); t.style = "Table Grid"
    for k, v in rows:
        c = t.add_row().cells
        c[0].width, c[1].width = Cm(w[0]), Cm(w[1]); shade(c[0], "EAEFFD")
        c[0].paragraphs[0].add_run(k).bold = True
        r = c[1].paragraphs[0].add_run(v)
        if v.startswith("["): r.font.color.rgb = RGBColor(0xC6, 0x2E, 0x25); r.italic = True
    t.autofit = False
    for i, wd in enumerate(w):
        t.columns[i].width = Cm(wd)
        t._tbl.tblGrid.findall(qn("w:gridCol"))[i].set(qn("w:w"), str(int(wd * 567)))
    return t

para("AI VENTURE 2026 · Faculté des Sciences d’El Jadida", 9, True, CO, after=2)
para("Fiche descriptive du porteur de projet", 20, True, INK, after=2)
para("Cadmium-Fate AI : une IA pour un acide phosphorique bas cadmium au moindre coût, sans polluer le phosphogypse", 11.5, False, SOFT, after=8)

heading("1. Porteur de projet")
table([
    ("Nom", "KRAIFA"),
    ("Prénom", "Anass"),
    ("Date de naissance", f"[{BLANK}]"),
    ("Téléphone", f"[{BLANK}]"),
    ("E-mail", "anasskraifa79@gmail.com"),
    ("Ville", f"[{BLANK}]"),
    ("Niveau d’études", "3e année de licence"),
    ("Filière", f"[{BLANK}]"),
    ("Établissement", f"[{BLANK} : faculté / école, université]"),
    ("Situation", "Étudiant, en activité professionnelle en parallèle"),
])

heading("2. Équipe")
table([
    ("Composition", "Porteur unique : projet conçu et réalisé seul"),
    ("Rôle du porteur", "Idée, recherche bibliographique, modélisation chimique, développement de l’IA et de l’application, tests et présentation"),
    ("Encadrant / référent", f"[{BLANK} si applicable, sinon « aucun »]"),
])

heading("3. Le projet en bref")
table([
    ("Intitulé", "Cadmium-Fate AI"),
    ("Axe", "Environnement & climat · IA appliquée à l’industrie des phosphates"),
    ("Problème", "Pour respecter la limite européenne de cadmium dans les engrais, on retire le Cd de l’acide phosphorique. Mais le Cd retiré finit dans une boue : remise dans le phosphogypse, elle le rend 5 fois plus chargé que la limite agricole. Le réglage du procédé se fait aujourd’hui avec ≈ 30 essais d’usine planifiés à l’aveugle."),
    ("Solution", "Une IA hybride (chimie des manuels + apprentissage automatique avec barre d’erreur) qui apprend de chaque essai et choisit le suivant, couplée à un jumeau numérique qui suit le cadmium dans l’acide, le gypse et la boue."),
    ("Innovation", "Relie deux domaines qui ne se parlaient pas : la chimie de la décadmiation (études UM6P 2026) et l’optimisation bayésienne guidée par la physique. Optimise à la fois le coût, l’acide et la qualité du gypse."),
    ("Résultats (simulation)", "14 essais au lieu de 36 pour approcher le meilleur réglage ; 3 fois plus précis que l’apprentissage seul après 10 essais ; barres d’erreur justes à 92 % ; ≈ 9 M$ par an et par ligne ; ≈ 200 t de Cd par an en moins dans le gypse de Jorf Lasfar."),
    ("État d’avancement", "Prototype fonctionnel : application web (français / anglais), 7 onglets, tourne hors ligne sur un ordinateur portable. Validé sur une usine test cachée et sur 4 études publiées."),
    ("Bénéficiaires", "OCP et les producteurs d’acide phosphorique ; agriculteurs et consommateurs (engrais plus propres) ; environnement (phosphogypse valorisable)."),
    ("Prochaine étape", "Un pilote de 14 essais sur une ligne OCP, avec les données d’essais existantes."),
    ("Besoins", "Accès à des données d’essais pilotes ; accompagnement scientifique et industriel ; mise en relation avec OCP / UM6P."),
])

heading("4. Pièces présentées")
para("Prototype (démonstration en direct) · Présentation de 5 minutes · Poster A0 · Présente fiche", 10.5, after=10)

p = para("Fait à El Jadida, le ____ / 12 / 2026", 10.5, after=2)
para("Signature du porteur de projet :", 10.5, after=30)
d.save("kit/out/Fiche_porteur_de_projet_Cadmium-Fate_AI.docx")
