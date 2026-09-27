# Catalogue FAIR de ressources pédagogiques

## 1. Objectif du projet

Ce projet est réalisé dans le cadre d'un stage d'été de 1ère année au
laboratoire RIADI (ENSI, Université de la Manouba).

L'objectif est de développer un prototype Python capable de générer
automatiquement un catalogue FAIR de ressources pédagogiques.

Le système permet de :

- extraire automatiquement les métadonnées des documents ;
- structurer les métadonnées selon le standard DCAT ;
- générer un catalogue au format JSON-LD ;
- enrichir les ressources avec des techniques NLP ;
- enrichir les ressources avec deux modèles LLM (distant et local) ;
- stocker les ressources dans MongoDB Atlas ;
- classer automatiquement les documents (supervisé et zero-shot) ;
- comparer les résultats NLP et LLM ;
- démontrer le pipeline via une interface web.

---

## 2. Formats supportés

Le prototype accepte actuellement les formats suivants :

```text
PDF
DOCX
TXT
PPTX
```

Les formats multimédias comme images, vidéos et audios ne sont pas intégrés
dans cette version. Ils sont considérés comme perspectives futures.

---

## 3. Pipeline général

```text
Ressources pédagogiques
        |
        v
Dossier data/
        |
        v
Extraction selon le format (PDF, DOCX, TXT, PPTX)
        |
        v
Métadonnées + texte brut
        |
        v
Mapping vers DCAT
        |
        v
Enrichissement NLP (mots-clés, concepts, description)
        |
        v
Catalogue JSON-LD
        |
        v
MongoDB Atlas
        |
        v
Enrichissement LLM (Groq distant + Ollama local)
        |
        v
Classification (supervisée + zero-shot)
        |
        v
Évaluation et comparaison
```

---

## 4. Structure du projet

```text
stage-fair-catalogue/
|
|-- data/                    corpus de documents pédagogiques (cours, TD,
|                            examens, fiches de module, présentations)
|-- classification_dataset/  corpus annoté : textes répartis en 5 catégories
|                            + labels.csv (vérité terrain)
|-- mini_web/                interface de démonstration (Flask)
|
|-- 01_catalogue.py                  extraction, mapping DCAT, JSON-LD
|-- 02_mongo_insert.py               insertion du catalogue dans MongoDB
|-- 03_mongo_queries.py              requêtes de test
|-- 04_llm_enrichment.py             enrichissement LLM via l'API Groq
|-- 05_evaluation_metadata.py        complétude des métadonnées
|-- 06_comparaison_nlp_llm.py        comparaison NLP / Groq / Ollama
|-- 07_corpus_annote.py              génération du corpus annoté
|-- 08_llm_local_ollama.py           enrichissement LLM local (Ollama)
|-- 09_classification_documents.py   classification supervisée (NB, SVM)
|-- 10_classification_llm.py         classification zero-shot par LLM
|
|-- catalogue.jsonld                   catalogue généré
|-- llm_enrichment_groq.json          enrichissements Groq
|-- llm_enrichment_ollama.json        enrichissements Ollama
|-- classification_results.xlsx       résultats classification supervisée
|-- classification_llm_results.xlsx   résultats classification zero-shot
|-- comparaison_nlp_groq_ollama.xlsx  comparaison des enrichissements
|-- corpus_annote_final.xlsx          corpus annoté
|
|-- requirements.txt
|-- README.md
|-- .gitignore
`-- .env                           (à créer, jamais versionné)
```

---

## 5. Description des scripts principaux

### `01_catalogue.py`

Script principal du projet.

Il :

- parcourt le dossier `data/` ;
- détecte le format de chaque fichier ;
- extrait les métadonnées ;
- extrait le texte brut ;
- applique le mapping vers DCAT ;
- génère les mots-clés avec TF-IDF ;
- génère des concepts importants avec des n-grams ;
- génère une description synthétique si nécessaire ;
- produit le fichier `catalogue.jsonld`.

```powershell
python 01_catalogue.py
```

---

### `02_mongo_insert.py`

Insère les ressources du catalogue dans MongoDB Atlas
(base `fair_catalogue`, collection `resources`). Chaque ressource est
insérée ou mise à jour (upsert), sans doublons.

```powershell
python 02_mongo_insert.py
```

---

### `03_mongo_queries.py`

Teste les requêtes MongoDB : recherche des ressources par auteur,
par format, par mot-clé ou par concepts.

```powershell
python 03_mongo_queries.py
```

---

### `04_llm_enrichment.py`

Utilise l'API Groq (modèle openai/gpt-oss-20b) pour générer une
description, des mots-clés et des concepts.

Sortie : `llm_enrichment_groq.json`

```powershell
python 04_llm_enrichment.py
```

---

### `05_evaluation_metadata.py`

Évalue la complétude des métadonnées (taux de champs remplis avant
et après enrichissement).

Sortie : `evaluation_metadata.xlsx`

```powershell
python 05_evaluation_metadata.py
```

---

### `06_comparaison_nlp_llm.py`

Compare les enrichissements NLP, Groq et Ollama sur les mêmes documents.

Sortie : `comparaison_nlp_groq_ollama.xlsx`

```powershell
python 06_comparaison_nlp_llm.py
```

---

### `07_corpus_annote.py`

Génère le corpus annoté à partir du catalogue : chaque ressource est
associée à sa catégorie (cours, tp, examen, fiche_module, presentation).

Sortie : `corpus_annote_final.xlsx`

```powershell
python 07_corpus_annote.py
```

---

### `08_llm_local_ollama.py`

Enrichissement via le modèle local Ollama (qwen2.5:1.5b), sans dépendre
d'un service cloud.

Sortie : `llm_enrichment_ollama.json`

```powershell
python 08_llm_local_ollama.py
```

---

### `09_classification_documents.py`

Classification supervisée : TF-IDF + Naive Bayes et TF-IDF + SVM,
sur un corpus séparé en jeu d'entraînement (36 documents) et jeu de
test (24 documents).

Sortie : `classification_results.xlsx`

```powershell
python 09_classification_documents.py
```

---

### `10_classification_llm.py`

Classification zero-shot par les modèles LLM (Groq et Ollama), sans
aucune phase d'entraînement.

Sortie : `classification_llm_results.xlsx`

```powershell
python 10_classification_llm.py
```

---

## 6. Installation

### 6.1 Créer / activer l'environnement virtuel

Sous Windows :

```powershell
python -m venv venv
venv\Scripts\activate
```

### 6.2 Installer les dépendances

```powershell
pip install -r requirements.txt
```

---

## 7. Variables d'environnement

Le projet utilise un fichier `.env` pour stocker les informations sensibles :

```env
MONGO_URI=<chaine de connexion MongoDB Atlas>
GROQ_API_KEY=<cle API Groq>
GROQ_MODEL=openai/gpt-oss-20b
```

Le fichier `.env` ne doit jamais être envoyé sur GitHub (il est présent
dans le `.gitignore`).

---

## 8. Ordre d'exécution

```powershell
python 01_catalogue.py
python 02_mongo_insert.py
python 03_mongo_queries.py
python 04_llm_enrichment.py
python 05_evaluation_metadata.py
python 06_comparaison_nlp_llm.py
python 07_corpus_annote.py
python 08_llm_local_ollama.py
python 09_classification_documents.py
python 10_classification_llm.py
```

---

## 9. Interface de démonstration

Une mini interface web (Flask) permet de démontrer le pipeline :

```powershell
python mini_web/app.py
```

Puis ouvrir http://localhost:5000 dans le navigateur.

L'utilisateur dépose un fichier pédagogique ; le pipeline complet est
exécuté (extraction, mapping DCAT, enrichissement NLP et LLM,
classification) et le rapport est sauvegardé dans MongoDB, avec
l'historique des fichiers déjà analysés. Le corpus de référence du
TF-IDF s'enrichit à chaque document analysé : le catalogue « apprend »
au fil de l'utilisation.

---

## 10. Technologies utilisées

Extraction :

```text
pypdf, pdfplumber, python-docx, python-pptx
```

NLP et classification :

```text
nltk, scikit-learn (TF-IDF, n-grams, Naive Bayes, SVM)
```

LLM :

```text
Groq API (openai/gpt-oss-20b), Ollama (qwen2.5:1.5b)
```

Base de données :

```text
MongoDB Atlas, pymongo
```

Interface :

```text
Flask
```

Évaluation :

```text
openpyxl
```

---

## 11. Résultats de la classification

Corpus annoté : 60 documents répartis en 5 catégories (cours, tp,
examen, fiche_module, presentation), vérité terrain dans `labels.csv`.

| Méthode | Accuracy | F1 (macro) |
|---|---|---|
| Groq zero-shot (gpt-oss-20b) | **93,3 %** | **93,3 %** |
| TF-IDF + SVM | 87,5 % | 82,9 % |
| Ollama zero-shot (qwen2.5:1.5b) | 80,0 % | 79,8 % |
| TF-IDF + Naive Bayes | 66,7 % | 65,4 % |

La classification zero-shot par le modèle distant atteint la meilleure
accuracy, sans aucune phase d'entraînement.

---

## 12. Perspectives

- évaluer le pipeline sur un corpus institutionnel plus grand et plus
  diversifié ;
- compléter le TF-IDF par une détection des noms propres et du
  vocabulaire de consigne ;
- remplacer ou compléter MongoDB par Elasticsearch pour une recherche
  plein texte avancée ;
- ajouter l'authentification et la gestion multi-utilisateurs à
  l'interface de démonstration ;
- explorer d'autres techniques NLP et d'autres modèles de langage.

---

## 13. Auteurs

Yosri Nawach et Mohamed Mokhtar Khaled

Stage d'été — Laboratoire RIADI (LR99ES26), ENSI, Université de la Manouba

Encadrante : Mme Manel Ben Sassi
