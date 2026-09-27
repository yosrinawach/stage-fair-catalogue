import os
import sys
import json
from datetime import datetime
from pathlib import Path

import requests
from pymongo import MongoClient
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv


# --------------------------------------------------
# 1. Charger les variables d'environnement
# --------------------------------------------------
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()

OLLAMA_MODEL = "qwen2.5:1.5b"
OLLAMA_URL_CHAT = "http://localhost:11434/api/chat"


# --------------------------------------------------
# Connexion MongoDB (historique + futur corpus)
# --------------------------------------------------
MONGO_URI = os.getenv("MONGO_URI")

collection_catalogue = None
if MONGO_URI:
    try:
        client_mongo = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        collection_catalogue = client_mongo["fair_catalogue"]["rapports"]
    except Exception as e:
        print("[WARN] MongoDB indisponible, historique désactivé :", e)


# --------------------------------------------------
# Corpus de référence pour le TF-IDF 
# --------------------------------------------------
_CORPUS_DATASET_CACHE = None


def corpus_dataset():
   
    global _CORPUS_DATASET_CACHE
    if _CORPUS_DATASET_CACHE is not None:
        return _CORPUS_DATASET_CACHE

    textes = []
    racine = Path(__file__).resolve().parent.parent
    for dossier in ("classification_dataset_v2", "classification_dataset"):
        chemin = racine / dossier
        if chemin.exists():
            for fichier in sorted(chemin.rglob("*.txt"))[:300]:
                try:
                    textes.append(fichier.read_text(encoding="utf-8", errors="ignore")[:5000])
                except Exception:
                    pass
            break   

    _CORPUS_DATASET_CACHE = textes
    return textes


def corpus_mongodb():
    if collection_catalogue is None:
        return []
    try:
        return [d["texte"] for d in collection_catalogue.find(
            {}, {"texte": 1}
        ).limit(500) if d.get("texte")]
    except Exception:
        return []


def construire_corpus_reference():
    return corpus_dataset() + corpus_mongodb()


# --------------------------------------------------
# 2. Importer 01_catalogue.py
# --------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

import importlib.util

catalogue_path = ROOT_DIR / "01_catalogue.py"
spec = importlib.util.spec_from_file_location("catalogue_module", catalogue_path)
catalogue_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalogue_module)


# --------------------------------------------------
# 3. Initialiser Flask
# --------------------------------------------------
app = Flask(__name__)

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".pptx"}

CATEGORIES = [
    "cours",
    "tp",
    "examen",
    "fiche_module",
    "presentation"
]


# --------------------------------------------------
# 4. Fonctions utilitaires
# --------------------------------------------------
def allowed_file(filename):
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def nettoyer_reponse_json(contenu):
    contenu = contenu.strip()

    if contenu.startswith("```json"):
        contenu = contenu.replace("```json", "", 1)
        contenu = contenu.replace("```", "")
        contenu = contenu.strip()

    elif contenu.startswith("```"):
        contenu = contenu.replace("```", "")
        contenu = contenu.strip()
    if "{" in contenu and "}" in contenu:
        debut = contenu.find("{")
        fin = contenu.rfind("}") + 1
        contenu = contenu[debut:fin].strip()

    return contenu


# --------------------------------------------------
# 5. Prompt LLM enrichissement
# --------------------------------------------------
SYSTEM_PROMPT_ENRICHISSEMENT = """
Tu es un expert en métadonnées FAIR, en standard DCAT et en analyse de ressources pédagogiques.
Tu dois produire des métadonnées fiables, concises et exploitables dans un catalogue JSON-LD.
Tu dois répondre uniquement en JSON valide, sans Markdown et sans explication.
"""


def construire_prompt_enrichissement(titre, texte):
    return f"""
Analyse cette ressource pédagogique.

Objectif :
Générer des métadonnées enrichies pour un catalogue FAIR/DCAT.

Tu dois produire uniquement un JSON valide avec cette structure :
{{
  "description": "...",
  "keywords": ["...", "...", "...", "...", "..."],
  "concepts": ["...", "...", "...", "...", "..."]
}}

Règles :
1. Réponds uniquement en JSON valide.
2. Réponds en français.
3. La description doit être courte.
4. Les mots-clés doivent être utiles pour retrouver la ressource.
5. Les concepts doivent être des notions importantes.
6. N'ajoute aucune explication.
7. Ta réponse doit commencer par {{ et se terminer par }}.

Titre actuel :
{titre}

Texte extrait :
{texte[:4000]}
""".strip()


# --------------------------------------------------
# 6. Enrichissement Groq
# --------------------------------------------------
def enrichir_avec_groq(titre, texte):
    if not GROQ_API_KEY:
        return {
            "available": False,
            "error": "GROQ_API_KEY introuvable dans .env"
        }

    try:
        from groq import Groq

        client = Groq(api_key=GROQ_API_KEY)
        prompt = construire_prompt_enrichissement(titre, texte)

        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT_ENRICHISSEMENT
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            max_tokens=1500,
            top_p=0.9,
            reasoning_format="hidden",
            response_format={"type": "json_object"}
        )

        contenu = response.choices[0].message.content
        contenu = nettoyer_reponse_json(contenu)

        try:
            resultat = json.loads(contenu)

            return {
                "available": True,
                "model": GROQ_MODEL + " via Groq",
                "description": resultat.get("description", ""),
                "keywords": resultat.get("keywords", []),
                "concepts": resultat.get("concepts", [])
            }

        except json.JSONDecodeError:
            return {
                "available": True,
                "model": GROQ_MODEL + " via Groq",
                "error": "Erreur parsing JSON",
                "raw_response": contenu
            }

    except Exception as e:
        return {
            "available": False,
            "error": str(e)
        }


# --------------------------------------------------
# 7. Enrichissement Ollama local
# --------------------------------------------------
def enrichir_avec_ollama(titre, texte):
    try:
        prompt = construire_prompt_enrichissement(titre, texte)

        payload = {
            "model": OLLAMA_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT_ENRICHISSEMENT
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "options": {
                "temperature": 0.2,
                "top_p": 0.9,
                "num_predict": 700
            }
        }

        response = requests.post(OLLAMA_URL_CHAT, json=payload, timeout=60)
        response.raise_for_status()

        data = response.json()
        contenu = data["message"]["content"]
        contenu = nettoyer_reponse_json(contenu)

        try:
            resultat = json.loads(contenu)

            return {
                "available": True,
                "model": OLLAMA_MODEL + " via Ollama local",
                "description": resultat.get("description", ""),
                "keywords": resultat.get("keywords", []),
                "concepts": resultat.get("concepts", [])
            }

        except json.JSONDecodeError:
            return {
                "available": True,
                "model": OLLAMA_MODEL + " via Ollama local",
                "error": "Erreur parsing JSON",
                "raw_response": contenu
            }

    except Exception as e:
        return {
            "available": False,
            "error": "Ollama indisponible : " + str(e)
        }


# --------------------------------------------------
# 8. Prompt classification
# --------------------------------------------------
def construire_prompt_classification(texte):
    categories_str = ", ".join(CATEGORIES)

    return f"""
Tu es un classifieur de documents pédagogiques.

Tu dois classer le document dans UNE SEULE des catégories suivantes :
{categories_str}

Définitions :
- cours : document explicatif ou théorique
- tp : travail pratique ou activité à réaliser
- examen : sujet d'évaluation, questions ou exercices notés
- fiche_module : fiche descriptive d'un module avec semestre, crédits, responsable ou objectifs
- presentation : contenu de diapositives ou support de présentation

Règles :
1. Réponds uniquement avec le nom exact de la catégorie.
2. N'ajoute aucune explication.
3. Ne choisis qu'une seule catégorie.

Document :
{texte[:2000]}
""".strip()


def nettoyer_categorie(reponse):
    reponse = (reponse or "").strip().lower()
    lignes = reponse.splitlines()
    if not lignes:
        return "unknown"

    reponse = lignes[0].strip()
    reponse = reponse.replace(".", "").replace("`", "").strip()

    for categorie in CATEGORIES:
        if categorie in reponse:
            return categorie

    return "unknown"


# --------------------------------------------------
# 9. Classification Groq
# --------------------------------------------------
def classifier_groq(texte):
    if not GROQ_API_KEY:
        return {
            "available": False,
            "error": "GROQ_API_KEY introuvable dans .env",
            "document_type": None
        }

    try:
        from groq import Groq

        client = Groq(api_key=GROQ_API_KEY)
        prompt = construire_prompt_classification(texte)
        response = client.chat.completions.create(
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

        categorie = nettoyer_categorie(response.choices[0].message.content)

        return {
            "available": True,
            "model": GROQ_MODEL + " via Groq",
            "document_type": categorie
        }

    except Exception as e:
        return {
            "available": False,
            "error": str(e),
            "document_type": None
        }


# --------------------------------------------------
# 10. Classification Ollama
# --------------------------------------------------
def classifier_ollama(texte):
    try:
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

        response = requests.post(OLLAMA_URL_CHAT, json=payload, timeout=60)
        response.raise_for_status()

        data = response.json()
        categorie = nettoyer_categorie(data["message"]["content"])

        return {
            "available": True,
            "model": OLLAMA_MODEL + " via Ollama local",
            "document_type": categorie
        }

    except Exception as e:
        return {
            "available": False,
            "error": "Ollama indisponible : " + str(e),
            "document_type": None
        }


# --------------------------------------------------
# 10bis. Sauvegarde du rapport dans MongoDB (historique)
# --------------------------------------------------
def sauvegarder_rapport(nom_fichier, type_doc, texte, rapport):
    if collection_catalogue is None:
        return {"ok": False, "update": False,
                "erreur": "MONGO_URI absente du .env"}

    try:
        deja_present = collection_catalogue.find_one(
            {"nom_fichier": nom_fichier}, {"_id": 1}
        ) is not None

        document = {
            "nom_fichier": nom_fichier,
            "date_upload": datetime.now().isoformat(timespec="seconds"),
            "type": type_doc,
            "updated": deja_present,      
            "texte": texte[:20000],       
            "rapport": rapport,           
        }

        collection_catalogue.update_one(
            {"nom_fichier": nom_fichier}, 
            {"$set": document},
            upsert=True,
        )

        return {"ok": True, "update": deja_present, "erreur": None}

    except Exception as e:
        return {"ok": False, "update": False, "erreur": str(e)}


# --------------------------------------------------
# 10ter. Filet de secours : classification par règles
# --------------------------------------------------
REGLES_TYPE = {
    "fiche_module": ["module designation", "module name", "credit points",
                     "semester", "semestre", "crédits", "coefficient",
                     "objectifs du module", "person responsible", "responsable"],
    "examen": ["reading comprehension", "mks", "examen", "épreuve", "devoir",
               "compréhension écrite", "answer the following", "barème"],
    "tp": ["travail demandé", "travail pratique", "atelier", "consignes",
           "exercice 1", "webographie"],
    "presentation": ["diapositive", "slide", "slides", "présentation",
                     "sommaire", "plan du cours"],
}


def classifier_par_regles(texte):
    
    t = " " + texte.lower() + " "
    scores = {}
    for type_doc, indices in REGLES_TYPE.items():
        scores[type_doc] = sum(t.count(" " + indice) for indice in indices)

    meilleur = max(scores, key=lambda k: scores[k])
    if scores[meilleur] == 0:
        return "cours"  
    return meilleur


# --------------------------------------------------
# 11. Routes Flask
# --------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "Aucun fichier envoyé"}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "Nom de fichier vide"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Format non supporté"}), 400

    file_path = UPLOAD_DIR / file.filename
    file.save(file_path)

    try:
        # Extraction + DCAT
        fiche, texte = catalogue_module.construire_fiche_sans_enrichissement(file_path)

        # NLP — étape 6 : TF-IDF calculé par rapport au corpus de référence
        # (dataset + fichiers déjà analysés dans MongoDB). Le dernier élément
        # de la liste renvoyée correspond à NOTRE document.
        corpus = construire_corpus_reference()
        keywords_nlp = catalogue_module.calculer_motscles_tfidf(corpus + [texte], n=5)[-1]
        concepts_nlp = catalogue_module.calculer_concepts_tfidf(corpus + [texte], n=5)[-1]

        description_nlp = fiche.get("dct:description", "Vide")

        if description_nlp == "Vide":
            description_nlp = catalogue_module.generer_description_nlp(texte)
            fiche["dct:description"] = description_nlp

        fiche["dcat:keyword"] = keywords_nlp
        fiche["concepts"] = concepts_nlp

        titre = fiche.get("dct:title", "Vide")

        # LLM sur texte brut
        groq_result = enrichir_avec_groq(titre, texte)
        ollama_result = enrichir_avec_ollama(titre, texte)

        # Classification
        groq_classification = classifier_groq(texte)
        ollama_classification = classifier_ollama(texte)

        # --------------------------------------------------
        # Sauvegarde dans l'historique (MongoDB)
        # --------------------------------------------------
        reponse = {
            "file_name": file.filename,

         
            "metadata": fiche,

         
            "dcat": fiche,

            # Résultats NLP
            "nlp": {
                "title": titre,
                "description": description_nlp,
                "keywords": keywords_nlp,
                "concepts": concepts_nlp
            },

            # Résultats LLM
            "llm": {
                "groq": groq_result,
                "ollama": ollama_result
            },

            # Classification LLM
            "classification": {
                "groq": groq_classification,
                "ollama": ollama_classification
            }
        }


        type_pour_historique = (
            groq_classification.get("document_type")
            or (ollama_classification or {}).get("document_type")
            or classifier_par_regles(texte)
        )

        reponse["sauvegarde"] = sauvegarder_rapport(
            file.filename, type_pour_historique, texte, reponse
        )

        return jsonify(reponse)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# --------------------------------------------------
# 11bis. Historique des uploads
# --------------------------------------------------
@app.route("/historique", methods=["GET"])
def historique():
    
    if collection_catalogue is None:
        return jsonify({"erreur": "MongoDB non configuré",
                        "fichiers": [],
                        "corpus_total": len(corpus_dataset())})

    try:
        curseur = collection_catalogue.find(
            {},                       
            {                         
                "_id": 0,            
                "nom_fichier": 1,
                "date_upload": 1,
                "type": 1,
                "updated": 1,
            }
        ).sort("date_upload", -1).limit(10)  

        corpus_total = len(corpus_dataset()) + collection_catalogue.count_documents({})

        return jsonify({"fichiers": list(curseur), "corpus_total": corpus_total})

    except Exception as e:
        return jsonify({"erreur": str(e), "fichiers": [],
                        "corpus_total": len(corpus_dataset())})


# --------------------------------------------------
# 11ter. Rapport complet d'un fichier
# --------------------------------------------------
@app.route("/rapport/<nom_fichier>", methods=["GET", "DELETE"])
def rapport(nom_fichier):
   
    if collection_catalogue is None:
        return jsonify({"erreur": "MongoDB non configuré"}), 503

    if request.method == "DELETE":
        try:
            resultat = collection_catalogue.delete_one({"nom_fichier": nom_fichier})

            if resultat.deleted_count == 0:
                return jsonify({"erreur": "Fichier introuvable dans l'historique"}), 404

            return jsonify({"ok": True, "supprime": nom_fichier})

        except Exception as e:
            return jsonify({"erreur": str(e)}), 500

    try:
        document = collection_catalogue.find_one(
            {"nom_fichier": nom_fichier},
            {"_id": 0, "texte": 0}  
        )

        if document is None:
            return jsonify({"erreur": "Fichier introuvable dans l'historique"}), 404

        return jsonify(document)

    except Exception as e:
        return jsonify({"erreur": str(e)}), 500


# --------------------------------------------------
# 11quater. Résultats d'évaluation (classification)
# --------------------------------------------------
import io
from openpyxl import load_workbook, Workbook
from flask import send_file


def _lire_xlsx(chemin):
   
    try:
        wb = load_workbook(chemin, data_only=True)
        feuilles = {}
        for ws in wb.worksheets:
            lignes = []
            for row in ws.iter_rows(values_only=True):
                if any(c is not None for c in row):
                    lignes.append(list(row))
            feuilles[ws.title] = lignes
        return feuilles
    except Exception:
        return None


@app.route("/resultats", methods=["GET"])
def resultats():
   
    racine = Path(__file__).resolve().parent.parent

    ml = _lire_xlsx(racine / "classification_results.xlsx")
    llm = _lire_xlsx(racine / "classification_llm_results.xlsx")

    if ml is None and llm is None:
        return jsonify({"erreur": "Fichiers de résultats introuvables "
                                  "(classification_results.xlsx et "
                                  "classification_llm_results.xlsx)"}), 404

    return jsonify({"ml": ml, "llm": llm})


@app.route("/export/excel", methods=["GET"])
def export_excel():
    
    racine = Path(__file__).resolve().parent.parent

    ml = _lire_xlsx(racine / "classification_results.xlsx")
    llm = _lire_xlsx(racine / "classification_llm_results.xlsx")

    if ml is None and llm is None:
        return jsonify({"erreur": "Aucun résultat à exporter"}), 404

    wb = Workbook()
    ws = wb.active
    ws.title = "synthese"
    ws.append(["model", "accuracy", "macro_precision", "macro_recall",
               "macro_f1", "weighted_f1"])

    for source in (ml, llm):
        if source and "summary" in source:
            for ligne in source["summary"][1:]:   # on saute l'en-tête
                ws.append(ligne)

    for colonne in ws.columns:
        ws.column_dimensions[colonne[0].column_letter].width = 24

    tampon = io.BytesIO()
    wb.save(tampon)
    tampon.seek(0)

    return send_file(
        tampon,
        as_attachment=True,
        download_name="resultats_classification.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument."
                 "spreadsheetml.sheet"
    )


# --------------------------------------------------
# 12. Lancer Flask
# --------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)