import json
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


# --------------------------------------------------
# 1. Charger la clé API Groq depuis .env
# --------------------------------------------------
load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY introuvable. Vérifie ton fichier .env")

client = Groq(api_key=api_key)


# --------------------------------------------------
# 2. Message système : rôle global du modèle
# --------------------------------------------------
SYSTEM_PROMPT = """
Tu es un expert en métadonnées FAIR, en standard DCAT et en analyse de ressources pédagogiques.
Ta tâche est d'enrichir des métadonnées extraites automatiquement.
Tu dois produire des réponses fiables, concises et directement exploitables dans un catalogue JSON-LD.
Tu dois répondre uniquement en JSON valide, sans Markdown, sans explication et sans texte supplémentaire.
"""


# --------------------------------------------------
# 3. Construire le texte de la ressource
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
# 4. Construire le prompt utilisateur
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
# 5. Nettoyer la réponse du LLM avant json.loads
# --------------------------------------------------
def nettoyer_reponse_json(contenu):
    contenu = contenu.strip()

    # Cas fréquent : le modèle répond avec ```json ... ```
    if contenu.startswith("```json"):
        contenu = contenu.replace("```json", "", 1)
        contenu = contenu.replace("```", "")
        contenu = contenu.strip()

    elif contenu.startswith("```"):
        contenu = contenu.replace("```", "")
        contenu = contenu.strip()

    return contenu


# --------------------------------------------------
# 6. Appeler Groq
# --------------------------------------------------
def enrichir_avec_groq(texte):
    prompt = construire_prompt(texte)

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_tokens=700,
        top_p=0.9
    )

    contenu = response.choices[0].message.content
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
# 7. Charger le catalogue JSON-LD
# --------------------------------------------------
def charger_catalogue(chemin="catalogue.jsonld"):
    with open(chemin, "r", encoding="utf-8") as fichier:
        return json.load(fichier)


# --------------------------------------------------
# 8. Sauvegarder un JSON
# --------------------------------------------------
def sauvegarder_json(objet, chemin):
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(objet, fichier, ensure_ascii=False, indent=2)


# --------------------------------------------------
# 9. Programme principal
# --------------------------------------------------
catalogue_path = Path("catalogue.jsonld")

if catalogue_path.exists():
    catalogue = charger_catalogue(catalogue_path)

    resultats = []

    for ressource in catalogue.get("dcat:dataset", []):
        texte = construire_texte_ressource(ressource)

        enrichissement = enrichir_avec_groq(texte)

        resultats.append({
            "@id": ressource.get("@id"),
            "dct:title": ressource.get("dct:title"),
            "llm_model": "llama-3.1-8b-instant via Groq",
            "llm_description": enrichissement.get("description"),
            "llm_keywords": enrichissement.get("keywords"),
            "llm_concepts": enrichissement.get("concepts"),
            "raw_response": enrichissement.get("raw_response", "")
        })

    sauvegarder_json(resultats, "llm_enrichment_groq.json")

    print(f"Enrichissement Groq généré pour {len(resultats)} ressource(s).")
    print("Fichier 'llm_enrichment_groq.json' créé.")

else:
    print("catalogue.jsonld introuvable. Lance d'abord catalogue.py.")