import csv
import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv
from groq import Groq

from sklearn.metrics import accuracy_score, classification_report
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


# --------------------------------------------------
# 1. Paramètres
# --------------------------------------------------
DATASET_DIR = Path("classification_dataset")
LABELS_FILE = DATASET_DIR / "labels.csv"

CATEGORIES = [
    "cours",
    "tp",
    "examen",
    "fiche_module",
    "presentation"
]

GROQ_MODEL = "openai/gpt-oss-20b"
OLLAMA_MODEL = "qwen2.5:1.5b"
OLLAMA_URL = "http://localhost:11434/api/chat"

RESULTS_FILE = "classification_llm_results.xlsx"


# --------------------------------------------------
# 2. Charger les clés API
# --------------------------------------------------
load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("GROQ_API_KEY introuvable. Vérifie ton fichier .env")

groq_client = Groq(api_key=groq_api_key)


# --------------------------------------------------
# 3. Charger dataset
# --------------------------------------------------
def charger_dataset():
    textes = []
    categories = []
    fichiers = []

    with open(LABELS_FILE, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            chemin = DATASET_DIR / row["file_path"]

            texte = chemin.read_text(encoding="utf-8")

            textes.append(texte)
            categories.append(row["category"])
            fichiers.append(row["file_path"])

    return textes, categories, fichiers


# --------------------------------------------------
# 4. Construire prompt classification
# --------------------------------------------------
def construire_prompt_classification(texte):
    categories_str = ", ".join(CATEGORIES)

    prompt = f"""
Tu es un classifieur de documents pédagogiques.

Tu dois classer le document dans UNE SEULE des catégories suivantes :
{categories_str}

Définitions rapides :
- cours : document explicatif ou théorique
- tp : travail pratique, activité à réaliser
- examen : sujet d'évaluation, questions, exercices notés
- fiche_module : fiche descriptive d'un module avec semestre, crédits, responsable, objectifs
- presentation : contenu de diapositives ou support de présentation

Règles :
1. Réponds uniquement avec le nom exact de la catégorie.
2. N'ajoute aucune explication.
3. Ne choisis qu'une seule catégorie.

Document :
{texte[:2000]}
"""
    return prompt.strip()


# --------------------------------------------------
# 5. Nettoyer réponse catégorie
# --------------------------------------------------
def nettoyer_categorie(reponse):
    reponse = reponse.strip().lower()

    # garder seulement le premier mot/ligne si le modèle bavarde
    reponse = reponse.splitlines()[0].strip()
    reponse = reponse.replace(".", "").replace("`", "").strip()

    for categorie in CATEGORIES:
        if categorie in reponse:
            return categorie

    return "unknown"


# --------------------------------------------------
# 6. Classification Groq
# --------------------------------------------------
def classifier_groq(texte):
    prompt = construire_prompt_classification(texte)

    response = groq_client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": "Tu es un classifieur strict. Tu réponds uniquement avec une catégorie valide."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        max_tokens=300,
        top_p=0.9,
        reasoning_format="hidden"
    )

    reponse = response.choices[0].message.content

    return nettoyer_categorie(reponse)


# --------------------------------------------------
# 7. Classification Ollama local
# --------------------------------------------------
def classifier_ollama(texte):
    prompt = construire_prompt_classification(texte)

    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "Tu es un classifieur strict. Tu réponds uniquement avec une catégorie valide."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "stream": False,
        "options": {
            "temperature": 0,
            "top_p": 0.9,
            "num_predict": 20
        }
    }

    response = requests.post(OLLAMA_URL, json=payload)
    response.raise_for_status()

    data = response.json()
    reponse = data["message"]["content"]

    return nettoyer_categorie(reponse)


# --------------------------------------------------
# 8. Style Excel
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

        ws.column_dimensions[col_letter].width = min(max_length + 2, 50)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


# --------------------------------------------------
# 9. Sauvegarder résultats Excel
# --------------------------------------------------
def sauvegarder_resultats(fichiers, y_true, pred_groq, pred_ollama):
    wb = Workbook()

    # Feuille summary
    ws = wb.active
    ws.title = "summary"

    ws.append([
        "model",
        "accuracy",
        "macro_precision",
        "macro_recall",
        "macro_f1",
        "weighted_f1"
    ])

    for nom, predictions in [
        ("Groq LLM zero-shot", pred_groq),
        ("Ollama local zero-shot", pred_ollama)
    ]:
        rapport = classification_report(
            y_true,
            predictions,
            output_dict=True,
            zero_division=0
        )

        ws.append([
            nom,
            round(accuracy_score(y_true, predictions), 4),
            round(rapport["macro avg"]["precision"], 4),
            round(rapport["macro avg"]["recall"], 4),
            round(rapport["macro avg"]["f1-score"], 4),
            round(rapport["weighted avg"]["f1-score"], 4),
        ])

    styliser_feuille(ws)

    # Feuille predictions
    ws2 = wb.create_sheet("predictions")
    ws2.append([
        "file",
        "true_category",
        "groq_prediction",
        "ollama_prediction"
    ])

    for i in range(len(fichiers)):
        ws2.append([
            fichiers[i],
            y_true[i],
            pred_groq[i],
            pred_ollama[i]
        ])

    styliser_feuille(ws2)

    # Feuille notes
    ws3 = wb.create_sheet("notes")
    ws3.append(["Élément", "Explication"])

    notes = [
        ["Objectif", "Comparer deux variantes LLM pour la classification zero-shot."],
        ["Groq", GROQ_MODEL],
        ["Ollama", OLLAMA_MODEL],
        ["Méthode", "Zero-shot : aucune phase d'entraînement, le modèle choisit une catégorie parmi une liste."],
        ["Catégories", ", ".join(CATEGORIES)],
        ["Limite", "Les résultats peuvent varier selon le prompt, le modèle et la taille du corpus."]
    ]

    for ligne in notes:
        ws3.append(ligne)

    styliser_feuille(ws3)
    ws3.column_dimensions["A"].width = 25
    ws3.column_dimensions["B"].width = 100

    wb.save(RESULTS_FILE)


# --------------------------------------------------
# 10. Programme principal
# --------------------------------------------------
def main():
    textes, y_true, fichiers = charger_dataset()

    pred_groq = []
    pred_ollama = []

    for i, texte in enumerate(textes):
        print(f"Classification document {i+1}/{len(textes)} : {fichiers[i]}")

        prediction_groq = classifier_groq(texte)
        prediction_ollama = classifier_ollama(texte)

        pred_groq.append(prediction_groq)
        pred_ollama.append(prediction_ollama)

        print("  True   :", y_true[i])
        print("  Groq   :", prediction_groq)
        print("  Ollama :", prediction_ollama)

    print("\n=== Groq LLM zero-shot ===")
    print(classification_report(y_true, pred_groq, zero_division=0))
    print("Accuracy :", accuracy_score(y_true, pred_groq))

    print("\n=== Ollama local zero-shot ===")
    print(classification_report(y_true, pred_ollama, zero_division=0))
    print("Accuracy :", accuracy_score(y_true, pred_ollama))

    sauvegarder_resultats(fichiers, y_true, pred_groq, pred_ollama)
    print(f"\nFichier '{RESULTS_FILE}' généré avec succès.")


main()