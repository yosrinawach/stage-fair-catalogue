import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


# --------------------------------------------------
# Charger JSON
# --------------------------------------------------
def charger_json(chemin):
    with open(chemin, "r", encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------
# Convertir liste en texte lisible
# --------------------------------------------------
def liste_vers_texte(valeur):
    if isinstance(valeur, list):
        return ", ".join(valeur)

    if valeur is None:
        return "Vide"

    return str(valeur)


# --------------------------------------------------
# Indexer résultats LLM par @id
# --------------------------------------------------
def indexer_resultats(resultats):
    index = {}

    for item in resultats:
        identifiant = item.get("@id")

        if identifiant:
            index[identifiant] = item

    return index


# --------------------------------------------------
# Style Excel
# --------------------------------------------------
def styliser_feuille(ws):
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

        ws.column_dimensions[col_letter].width = min(max_length + 2, 70)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


# --------------------------------------------------
# Feuille principale : comparaison
# --------------------------------------------------
def creer_feuille_comparaison(wb, ressources, index_groq, index_ollama):
    ws = wb.active
    ws.title = "comparaison"

    headers = [
        "id",
        "title",
        "format",

        "keywords_nlp",
        "keywords_groq",
        "keywords_ollama",

        "description_nlp",
        "description_groq",
        "description_ollama",

        "concepts_nlp",
        "concepts_groq",
        "concepts_ollama",

        "observation"
    ]

    ws.append(headers)

    for ressource in ressources:
        identifiant = ressource.get("@id")

        groq = index_groq.get(identifiant, {})
        ollama = index_ollama.get(identifiant, {})

        ws.append([
            identifiant,
            ressource.get("dct:title", "Vide"),
            ressource.get("dct:format", "Vide"),

            liste_vers_texte(ressource.get("dcat:keyword")),
            liste_vers_texte(groq.get("llm_keywords")),
            liste_vers_texte(ollama.get("llm_keywords")),

            ressource.get("dct:description", "Vide"),
            groq.get("llm_description", "Vide"),
            ollama.get("llm_description", "Vide"),

            liste_vers_texte(ressource.get("concepts")),
            liste_vers_texte(groq.get("llm_concepts")),
            liste_vers_texte(ollama.get("llm_concepts")),

            ""
        ])

    styliser_feuille(ws)


# --------------------------------------------------
# Feuille notes
# --------------------------------------------------
def creer_feuille_notes(wb):
    ws = wb.create_sheet("notes")

    ws.append(["Élément", "Explication"])

    lignes = [
        [
            "Objectif",
            "Comparer les méthodes NLP classiques avec deux modèles LLM : Groq API et Ollama local."
        ],
        [
            "keywords_nlp",
            "Mots-clés générés par la méthode NLP classique basée sur TF-IDF."
        ],
        [
            "keywords_groq",
            "Mots-clés générés par le modèle LLM via API Groq."
        ],
        [
            "keywords_ollama",
            "Mots-clés générés par le modèle LLM local via Ollama."
        ],
        [
            "description_nlp",
            "Description obtenue par extraction directe ou résumé NLP extractif."
        ],
        [
            "description_groq",
            "Description générée par le modèle Groq."
        ],
        [
            "description_ollama",
            "Description générée par le modèle local Ollama."
        ],
        [
            "concepts_nlp",
            "Concepts candidats extraits avec TF-IDF sur n-grams."
        ],
        [
            "concepts_groq",
            "Concepts générés par le modèle Groq."
        ],
        [
            "concepts_ollama",
            "Concepts générés par le modèle local Ollama."
        ],
        [
            "observation",
            "Colonne libre pour noter les différences observées : bruit, concision, précision, sémantique."
        ],
        [
            "Remarque",
            "Cette comparaison est qualitative. Elle permet d’observer les forces et limites des approches NLP, LLM API et LLM local."
        ]
    ]

    for ligne in lignes:
        ws.append(ligne)

    styliser_feuille(ws)

    ws.column_dimensions["A"].width = 25
    ws.column_dimensions["B"].width = 100


# --------------------------------------------------
# Générer le fichier Excel
# --------------------------------------------------
def generer_comparaison():
    catalogue = charger_json("catalogue.jsonld")

    if not Path("llm_enrichment_groq.json").exists():
        raise FileNotFoundError("llm_enrichment_groq.json introuvable.")

    if not Path("llm_enrichment_ollama.json").exists():
        raise FileNotFoundError("llm_enrichment_ollama.json introuvable.")

    resultats_groq = charger_json("llm_enrichment_groq.json")
    resultats_ollama = charger_json("llm_enrichment_ollama.json")

    ressources = catalogue["dcat:dataset"]

    index_groq = indexer_resultats(resultats_groq)
    index_ollama = indexer_resultats(resultats_ollama)

    wb = Workbook()

    creer_feuille_comparaison(wb, ressources, index_groq, index_ollama)
    creer_feuille_notes(wb)

    wb.save("comparaison_nlp_groq_ollama.xlsx")


# --------------------------------------------------
# Programme principal
# --------------------------------------------------
generer_comparaison()

print("Fichier 'comparaison_nlp_groq_ollama.xlsx' généré avec succès.")