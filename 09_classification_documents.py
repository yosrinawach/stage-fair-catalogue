import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC


# --------------------------------------------------
# 1. Paramètres
# --------------------------------------------------
DATASET_DIR = Path("classification_dataset")
LABELS_FILE = DATASET_DIR / "labels.csv"
RESULTS_FILE = "classification_results.xlsx"


# --------------------------------------------------
# 2. Charger le corpus annoté
# --------------------------------------------------
def charger_dataset():
    textes = []
    categories = []
    fichiers = []

    if not LABELS_FILE.exists():
        raise FileNotFoundError(
            "labels.csv introuvable. Vérifie que le dossier classification_dataset existe."
        )

    with open(LABELS_FILE, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            chemin = DATASET_DIR / row["file_path"]
            categorie = row["category"]

            texte = chemin.read_text(encoding="utf-8")

            textes.append(texte)
            categories.append(categorie)
            fichiers.append(row["file_path"])

    return textes, categories, fichiers


# --------------------------------------------------
# 3. Créer les modèles
# --------------------------------------------------
def creer_modeles():
    modeles = {
        "TF-IDF + Naive Bayes": Pipeline([
            ("tfidf", TfidfVectorizer(stop_words=None)),
            ("model", MultinomialNB())
        ]),

        "TF-IDF + SVM": Pipeline([
            ("tfidf", TfidfVectorizer(stop_words=None)),
            ("model", LinearSVC())
        ])
    }

    return modeles


# --------------------------------------------------
# 4. Évaluer un modèle
# --------------------------------------------------
def evaluer_modele(nom, modele, X_train, X_test, y_train, y_test):
    modele.fit(X_train, y_train)
    predictions = modele.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)
    rapport = classification_report(y_test, predictions, output_dict=True, zero_division=0)
    matrice = confusion_matrix(y_test, predictions, labels=sorted(set(y_test)))

    return {
        "nom": nom,
        "accuracy": accuracy,
        "rapport": rapport,
        "matrice": matrice,
        "labels": sorted(set(y_test)),
        "predictions": predictions
    }


# --------------------------------------------------
# 5. Style Excel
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

        ws.column_dimensions[col_letter].width = min(max_length + 2, 45)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


# --------------------------------------------------
# 6. Sauvegarder les résultats dans Excel
# --------------------------------------------------
def sauvegarder_resultats(resultats, y_test, fichiers_test):
    wb = Workbook()

    # Feuille summary
    ws = wb.active
    ws.title = "summary"
    ws.append(["model", "accuracy", "macro_precision", "macro_recall", "macro_f1", "weighted_f1"])

    for res in resultats:
        rapport = res["rapport"]
        ws.append([
            res["nom"],
            round(res["accuracy"], 4),
            round(rapport["macro avg"]["precision"], 4),
            round(rapport["macro avg"]["recall"], 4),
            round(rapport["macro avg"]["f1-score"], 4),
            round(rapport["weighted avg"]["f1-score"], 4),
        ])
    styliser_feuille(ws)

    # Feuille détails par classe
    ws2 = wb.create_sheet("classification_report")
    ws2.append(["model", "class", "precision", "recall", "f1-score", "support"])

    for res in resultats:
        rapport = res["rapport"]
        for classe, valeurs in rapport.items():
            if isinstance(valeurs, dict) and classe not in ["accuracy", "macro avg", "weighted avg"]:
                ws2.append([
                    res["nom"],
                    classe,
                    round(valeurs["precision"], 4),
                    round(valeurs["recall"], 4),
                    round(valeurs["f1-score"], 4),
                    valeurs["support"],
                ])
    styliser_feuille(ws2)

    # Feuille prédictions
    ws3 = wb.create_sheet("predictions")
    headers = ["file", "true_category"] + [res["nom"] for res in resultats]
    ws3.append(headers)

    for i, fichier in enumerate(fichiers_test):
        ligne = [fichier, y_test[i]]
        for res in resultats:
            ligne.append(res["predictions"][i])
        ws3.append(ligne)
    styliser_feuille(ws3)

    # Feuille notes
    ws4 = wb.create_sheet("notes")
    notes = [
        ["Élément", "Explication"],
        ["Objectif", "Tester la partie optionnelle de classification des documents."],
        ["Corpus", "Corpus synthétique annoté avec 5 catégories : cours, tp, examen, fiche_module, presentation."],
        ["Méthode 1", "TF-IDF + Naive Bayes."],
        ["Méthode 2", "TF-IDF + SVM."],
        ["Métriques", "Accuracy, précision, rappel et F1-score."],
        ["Limite", "Les résultats sont indicatifs car le corpus de test est synthétique et petit."],
    ]
    for ligne in notes:
        ws4.append(ligne)
    styliser_feuille(ws4)
    ws4.column_dimensions["A"].width = 25
    ws4.column_dimensions["B"].width = 100

    wb.save(RESULTS_FILE)


# --------------------------------------------------
# 7. Programme principal
# --------------------------------------------------
def main():
    textes, categories, fichiers = charger_dataset()

    X_train, X_test, y_train, y_test, fichiers_train, fichiers_test = train_test_split(
        textes,
        categories,
        fichiers,
        test_size=0.4,
        random_state=42,
        stratify=categories
    )

    modeles = creer_modeles()
    resultats = []

    for nom, modele in modeles.items():
        resultat = evaluer_modele(nom, modele, X_train, X_test, y_train, y_test)
        resultats.append(resultat)

        print(f"\n=== {nom} ===")
        print(f"Accuracy : {resultat['accuracy']:.4f}")
        print(classification_report(y_test, resultat["predictions"], zero_division=0))

    sauvegarder_resultats(resultats, y_test, fichiers_test)
    print(f"\nFichier '{RESULTS_FILE}' généré avec succès.")


main()
