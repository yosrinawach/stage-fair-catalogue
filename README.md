# Catalogue FAIR de ressources pédagogiques

## 1. Objectif du projet

Ce projet est réalisé dans le cadre d’un stage de 1ère année à l’ENSI.

L’objectif est de développer un prototype Python capable de générer automatiquement un catalogue FAIR de ressources pédagogiques.

Le système permet de :

- extraire automatiquement les métadonnées des documents ;
- structurer les métadonnées selon le standard DCAT ;
- générer un catalogue au format JSON-LD ;
- enrichir les ressources avec des techniques NLP ;
- enrichir les ressources avec un modèle LLM ;
- stocker les ressources dans MongoDB Atlas ;
- comparer les résultats NLP et LLM.

---

## 2. Formats supportés

Le prototype accepte actuellement les formats suivants :

```text
PDF
DOCX
TXT
PPTX
```

Les formats multimédias comme images, vidéos et audios ne sont pas intégrés dans cette version. Ils sont considérés comme perspectives futures.

---

## 3. Pipeline général

```text
Ressources pédagogiques
        │
        ▼
Dossier data/
        │
        ▼
Extraction selon le format
(PDF, DOCX, TXT, PPTX)
        │
        ▼
Métadonnées + texte brut
        │
        ▼
Mapping vers DCAT
        │
        ▼
Enrichissement NLP
(mots-clés, description, concepts)
        │
        ▼
Catalogue JSON-LD
        │
        ▼
MongoDB Atlas
        │
        ▼
Enrichissement LLM
        │
        ▼
Comparaison NLP vs LLM
```

---

## 4. Structure du projet

```text
stage-fair-catalogue/
│
├── data/
│   ├── fichiers PDF
│   ├── fichiers DOCX
│   ├── fichiers TXT
│   └── fichiers PPTX
│
├── experiments/
│   ├── anciens tests et scripts d’apprentissage
│
├── 01_catalogue.py
├── 02_mongo_insert.py
├── 03_mongo_queries.py
├── 04_llm_enrichment.py
├── 05_evaluation_metadata.py
├── 06_comparaison_nlp_llm.py
│
├── catalogue.jsonld
├── llm_enrichment_groq.json
├── evaluation_metadata.xlsx
├── comparaison_nlp_llm.xlsx
│
├── requirements.txt
├── README.md
├── .gitignore
└── .env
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

Commande :

```powershell
python 01_catalogue.py
```

---

### `02_mongo_insert.py`

Insère les ressources du catalogue dans MongoDB Atlas.

Il lit :

```text
catalogue.jsonld
```

et insère chaque ressource dans :

```text
Database : fair_catalogue
Collection : resources
```

Commande :

```powershell
python 02_mongo_insert.py
```

---

### `03_mongo_queries.py`

Teste les requêtes MongoDB.

Il permet de rechercher les ressources :

- par auteur ;
- par format ;
- par mot-clé ;
- par concepts.

Commande :

```powershell
python 03_mongo_queries.py
```

---

### `04_llm_enrichment.py`

Utilise l’API Groq avec le modèle :

```text
llama-3.1-8b-instant
```

Il génère :

- une description LLM ;
- des mots-clés LLM ;
- des concepts LLM.

Sortie :

```text
llm_enrichment_groq.json
```

Commande :

```powershell
python 04_llm_enrichment.py
```

---

### `05_evaluation_metadata.py`

Génère un fichier Excel d’évaluation des métadonnées.

Sortie :

```text
evaluation_metadata.xlsx
```

Commande :

```powershell
python 05_evaluation_metadata.py
```

---

### `06_comparaison_nlp_llm.py`

Compare les résultats NLP classiques et LLM.

Il lit :

```text
catalogue.jsonld
llm_enrichment_groq.json
```

et produit :

```text
comparaison_nlp_llm.xlsx
```

Commande :

```powershell
python 06_comparaison_nlp_llm.py
```

---

## 6. Installation

### 6.1 Créer / activer l’environnement virtuel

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

## 7. Variables d’environnement

Le projet utilise un fichier `.env` pour stocker les informations sensibles.

Exemple :

```env
MONGO_URI=...
GROQ_API_KEY=...
```

Le fichier `.env` ne doit jamais être envoyé sur GitHub.

Il doit être présent dans `.gitignore` :

```text
.env
```

---

## 8. Ordre d’exécution

L’ordre recommandé est :

```powershell
python 01_catalogue.py
python 02_mongo_insert.py
python 03_mongo_queries.py
python 04_llm_enrichment.py
python 05_evaluation_metadata.py
python 06_comparaison_nlp_llm.py
```

Explication :

```text
01 génère le catalogue JSON-LD
02 insère les ressources dans MongoDB Atlas
03 teste les requêtes MongoDB
04 génère l’enrichissement LLM
05 génère l’évaluation des métadonnées
06 génère la comparaison NLP vs LLM
```

---

## 9. Fichiers générés

### `catalogue.jsonld`

Catalogue FAIR structuré selon DCAT / JSON-LD.

Contient :

- `dcat:Catalog`
- `dcat:Dataset`
- `dct:title`
- `dct:creator`
- `dct:format`
- `dct:description`
- `dcat:keyword`
- `concepts`

---

### `llm_enrichment_groq.json`

Résultats générés par le LLM Groq.

Contient :

- `llm_description`
- `llm_keywords`
- `llm_concepts`

---

### `evaluation_metadata.xlsx`

Fichier Excel d’évaluation de la complétude des métadonnées.

---

### `comparaison_nlp_llm.xlsx`

Fichier Excel comparant :

- les mots-clés NLP et LLM ;
- les descriptions NLP et LLM ;
- les concepts NLP et LLM.

---

## 10. Technologies utilisées

### Extraction

```text
pypdf
pdfplumber
python-docx
python-pptx
```

### NLP

```text
nltk
scikit-learn
TF-IDF
n-grams
```

### LLM

```text
Groq API
llama-3.1-8b-instant
```

### Base de données

```text
MongoDB Atlas
pymongo
```

### Évaluation Excel

```text
openpyxl
```

---

## 11. Fonctionnalités actuelles

Fonctionnalités déjà réalisées :

- extraction multi-format : PDF, DOCX, TXT, PPTX ;
- mapping vers DCAT ;
- génération d’un catalogue JSON-LD ;
- extraction de mots-clés avec TF-IDF ;
- extraction de concepts avec n-grams ;
- génération d’une description synthétique NLP ;
- stockage dans MongoDB Atlas ;
- enrichissement LLM via Groq ;
- comparaison NLP vs LLM ;
- évaluation des métadonnées.

---

## 12. Fonctionnalités restantes / perspectives

À compléter plus tard :

- ajout d’un deuxième modèle LLM local ;
- amélioration de l’évaluation qualitative ;
- classification automatique si le corpus contient plusieurs catégories ;
- rédaction finale du rapport technique.

---

## 13. Remarque sur la classification

La partie classification est optionnelle dans le sujet.

Elle pourra être réalisée si le corpus contient suffisamment de documents annotés avec plusieurs catégories différentes.

Approches possibles :

- TF-IDF + Naïve Bayes ;
- TF-IDF + SVM ;
- classification zero-shot avec LLM.

---

## 14. Auteur

Yosri Nawach  
Élève ingénieur en 1ère année — ENSI
