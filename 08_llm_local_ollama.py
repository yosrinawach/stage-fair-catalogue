import json
from pathlib import Path

import requests


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:1.5b"


# --------------------------------------------------
# Message système
# --------------------------------------------------
SYSTEM_PROMPT = """
Tu es un expert en métadonnées FAIR, en standard DCAT et en analyse de ressources pédagogiques.
Ta tâche est d'enrichir des métadonnées extraites automatiquement.
Tu dois produire des réponses fiables, concises et directement exploitables dans un catalogue JSON-LD.
Tu dois répondre uniquement en JSON valide, sans Markdown, sans explication et sans texte supplémentaire.
"""


# --------------------------------------------------
# Construire le texte de la ressource
# --------------------------------------------------
def construire_texte_ressource(ressource):
    titre = ressource.get("dct:title", "")
    description = ressource.get("dct:description", "")
    keywords = ressource.get("dcat:keyword", [])
    concepts = ressource.get("concepts", [])

    texte = f"""
Titre actuel :
{titre}

Description actuelle :
{description}

Mots-clés NLP :
{keywords}

Concepts NLP :
{concepts}
"""
    return texte.strip()


# --------------------------------------------------
# Construire le prompt utilisateur
# --------------------------------------------------
def construire_prompt(texte):
    prompt = f"""
Analyse la ressource pédagogique suivante et génère des métadonnées enrichies.

Objectif :
Produire une description synthétique, des mots-clés pertinents et des concepts importants pour un catalogue FAIR/DCAT.

Règles :
1. Réponds uniquement avec un JSON valide.
2. N'utilise pas de Markdown.
3. N'ajoute aucune explication.
4. Réponds toujours en français.
5. La description doit faire entre 1 et 2 phrases.
6. Les keywords doivent être courts et utiles pour retrouver la ressource.
7. Évite les mots trop génériques comme : module, chapter, course, document, resource.
8. Les concepts doivent être des notions importantes, idéalement des expressions de 2 à 4 mots.
9. Ne crée pas d'information absente du texte fourni.
10. Garde exactement les clés JSON suivantes : description, keywords, concepts.

Format obligatoire :
{{
  "description": "...",
  "keywords": ["...", "...", "...", "...", "..."],
  "concepts": ["...", "...", "...", "...", "..."]
}}

Texte de la ressource :
{texte[:4000]}
"""
    return prompt.strip()


# --------------------------------------------------
# Nettoyer la réponse JSON
# --------------------------------------------------
def nettoyer_reponse_json(contenu):
    contenu = contenu.strip()

    if contenu.startswith("```json"):
        contenu = contenu.replace("```json", "", 1)
        contenu = contenu.replace("```", "")
        contenu = contenu.strip()

    elif contenu.startswith("```"):
        contenu = contenu.replace("```", "")
        contenu = contenu.strip()

    return contenu


# --------------------------------------------------
# Appeler Ollama local
# --------------------------------------------------
def enrichir_avec_ollama(texte):
    prompt = construire_prompt(texte)

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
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

    response = requests.post(OLLAMA_URL, json=payload)
    response.raise_for_status()

    data = response.json()
    contenu = data["message"]["content"]
    contenu = nettoyer_reponse_json(contenu)

    try:
        resultat = json.loads(contenu)

    except json.JSONDecodeError:
        resultat = {
            "description": "Erreur parsing JSON",
            "keywords": [],
            "concepts": [],
            "raw_response": contenu
        }

    return resultat


# --------------------------------------------------
# Charger le catalogue
# --------------------------------------------------
def charger_catalogue(chemin="catalogue.jsonld"):
    with open(chemin, "r", encoding="utf-8") as fichier:
        return json.load(fichier)


# --------------------------------------------------
# Sauvegarder JSON
# --------------------------------------------------
def sauvegarder_json(objet, chemin):
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(objet, fichier, ensure_ascii=False, indent=2)


# --------------------------------------------------
# Programme principal
# --------------------------------------------------
catalogue_path = Path("catalogue.jsonld")

if catalogue_path.exists():
    catalogue = charger_catalogue(catalogue_path)

    resultats = []

    for ressource in catalogue.get("dcat:dataset", []):
        texte = construire_texte_ressource(ressource)
        enrichissement = enrichir_avec_ollama(texte)

        resultats.append({
            "@id": ressource.get("@id"),
            "dct:title": ressource.get("dct:title"),
            "llm_model": MODEL_NAME + " via Ollama local",
            "llm_description": enrichissement.get("description"),
            "llm_keywords": enrichissement.get("keywords"),
            "llm_concepts": enrichissement.get("concepts"),
            "raw_response": enrichissement.get("raw_response", "")
        })

    sauvegarder_json(resultats, "llm_enrichment_ollama.json")

    print(f"Enrichissement Ollama généré pour {len(resultats)} ressource(s).")
    print("Fichier 'llm_enrichment_ollama.json' créé.")

else:
    print("catalogue.jsonld introuvable. Lance d'abord 01_catalogue.py.")