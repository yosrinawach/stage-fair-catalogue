import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


# --------------------------------------------------
# 1. Charger le catalogue JSON-LD
# --------------------------------------------------
def charger_catalogue(chemin="catalogue.jsonld"):
    with open(chemin, "r", encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------
# 2. Vérifier si une valeur est remplie
# --------------------------------------------------
def est_rempli(valeur):
    if valeur is None:
        return False

    if valeur == "Vide":
        return False

    if valeur == "":
        return False

    if isinstance(valeur, list) and len(valeur) == 0:
        return False

    return True


# --------------------------------------------------
# 3. Évaluer la complétude d'une ressource
# --------------------------------------------------
def evaluer_completude(ressource):
    champs_a_evaluer = [
        "dct:title",
        "dct:creator",
        "dct:issued",
        "dct:format",
        "dct:description",
        "dct:language",
        "dcat:keyword",
        "concepts"
    ]

    total = len(champs_a_evaluer)
    remplis = 0
    vides = []

    for champ in champs_a_evaluer:
        valeur = ressource.get(champ)

        if est_rempli(valeur):
            remplis += 1
        else:
            vides.append(champ)

    score = round((remplis / total) * 100, 2)

    return remplis, total, score, vides


# --------------------------------------------------
# 4. Convertir une liste en texte lisible
# --------------------------------------------------
def liste_vers_texte(valeur):
    if isinstance(valeur, list):
        return ", ".join(valeur)

    if valeur is None:
        return "Vide"

    return str(valeur)


# --------------------------------------------------
# 5. Générer le fichier Excel d'évaluation
# --------------------------------------------------
def generer_excel_evaluation(catalogue, fichier_sortie="evaluation_metadata.xlsx"):
    ressources = catalogue["dcat:dataset"]

    wb = Workbook()

    # ================================
    # Feuille 1 : qualité métadonnées
    # ================================
    ws = wb.active
    ws.title = "metadata_quality"

    headers = [
        "file_id",
        "title",
        "format",
        "creator",
        "filled_fields",
        "total_fields",
        "completeness_score",
        "empty_fields",
        "keywords",
        "concepts",
        "keyword_relevance_manual",
        "description_quality_manual"
    ]

    ws.append(headers)

    for ressource in ressources:
        remplis, total, score, vides = evaluer_completude(ressource)

        ws.append([
            ressource.get("@id", ""),
            ressource.get("dct:title", "Vide"),
            ressource.get("dct:format", "Vide"),
            ressource.get("dct:creator", "Vide"),
            remplis,
            total,
            score,
            ", ".join(vides),
            liste_vers_texte(ressource.get("dcat:keyword")),
            liste_vers_texte(ressource.get("concepts")),
            "",   # note manuelle mots-clés
            ""    # note manuelle description
        ])

    # ================================
    # Feuille 2 : comparaison NLP / LLM
    # ================================
    ws2 = wb.create_sheet("comparison_nlp_llm")

    headers2 = [
        "file_id",
        "title",
        "keywords_nlp",
        "keywords_llm_api",
        "keywords_llm_local",
        "description_nlp",
        "description_llm_api",
        "description_llm_local",
        "concepts_nlp",
        "concepts_llm_api",
        "concepts_llm_local",
        "comments"
    ]

    ws2.append(headers2)

    for ressource in ressources:
        ws2.append([
            ressource.get("@id", ""),
            ressource.get("dct:title", "Vide"),
            liste_vers_texte(ressource.get("dcat:keyword")),
            "",
            "",
            ressource.get("dct:description", "Vide"),
            "",
            "",
            liste_vers_texte(ressource.get("concepts")),
            "",
            "",
            ""
        ])

    # ================================
    # Mise en forme
    # ================================
    for sheet in [ws, ws2]:
        header_fill = PatternFill("solid", fgColor="1F4E78")

        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)

        for col in sheet.columns:
            max_length = 0
            col_letter = get_column_letter(col[0].column)

            for cell in col:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))

            sheet.column_dimensions[col_letter].width = min(max_length + 2, 45)

        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions

    wb.save(fichier_sortie)


# --------------------------------------------------
# Programme principal
# --------------------------------------------------
catalogue = charger_catalogue("catalogue.jsonld")
generer_excel_evaluation(catalogue)

print("Fichier 'evaluation_metadata.xlsx' généré avec succès.")