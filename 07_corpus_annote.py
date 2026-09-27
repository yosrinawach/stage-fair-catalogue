import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


# --------------------------------------------------
# Charger le catalogue JSON-LD
# --------------------------------------------------
def charger_catalogue(chemin="catalogue.jsonld"):
    with open(chemin, "r", encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------
# Convertir une liste en texte lisible
# --------------------------------------------------
def liste_vers_texte(valeur):
    if isinstance(valeur, list):
        return ", ".join(valeur)

    if valeur is None:
        return "Vide"

    return str(valeur)


# --------------------------------------------------
# Générer le fichier Excel du corpus annoté
# --------------------------------------------------
def generer_corpus_annote(catalogue, fichier_sortie="corpus_annote_final.xlsx"):
    ressources = catalogue["dcat:dataset"]

    wb = Workbook()
    ws = wb.active
    ws.title = "corpus_annote"

    headers = [
        "file_id",
        "file_name",
        "resource_type",
        "dct:title",
        "dct:creator",
        "dct:issued",
        "dct:format",
        "pages",
        "slides",
        "dct:description",
        "dcat:keyword",
        "concepts",
        "dcat:theme",
        "dct:license"
    ]

    ws.append(headers)

    for ressource in ressources:
        file_id = ressource.get("@id", "")
        file_name = file_id.replace("urn:ressource:", "")

        ws.append([
            file_id,
            file_name,
            ressource.get("resource_type", "Vide"),
            ressource.get("dct:title", "Vide"),
            ressource.get("dct:creator", "Vide"),
            ressource.get("dct:issued", "Vide"),
            ressource.get("dct:format", "Vide"),
            ressource.get("pages", "Vide"),
            ressource.get("slides", "Vide"),
            ressource.get("dct:description", "Vide"),
            liste_vers_texte(ressource.get("dcat:keyword")),
            liste_vers_texte(ressource.get("concepts")),
            ressource.get("dcat:theme", "Vide"),
            ressource.get("dct:license", "Vide"),
        ])

    # Mise en forme
    header_fill = PatternFill("solid", fgColor="1F4E78")

    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    for col in ws.columns:
        max_length = 0
        col_letter = get_column_letter(col[0].column)

        for cell in col:
            if cell.value:
                max_length = max(max_length, len(str(cell.value)))

        ws.column_dimensions[col_letter].width = min(max_length + 2, 60)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    wb.save(fichier_sortie)


# --------------------------------------------------
# Programme principal
# --------------------------------------------------
catalogue = charger_catalogue("catalogue.jsonld")
generer_corpus_annote(catalogue)

print("Fichier 'corpus_annote_final.xlsx' généré avec succès.")