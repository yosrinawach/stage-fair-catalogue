import json
import re
from pathlib import Path

from pypdf import PdfReader
import pdfplumber
from docx import Document
from pptx import Presentation

from nltk.corpus import stopwords
from sklearn.feature_extraction.text import TfidfVectorizer


# Stopwords génériques : français + anglais
stop = stopwords.words("french") + stopwords.words("english")


# Mapping avec synonymes FR/EN
MAPPING_DCAT = {
    "dct:title": [
        "module designation",
        "title",
        "titre",
        "course name",
        "intitulé",
        "nom du module"
    ],

    "dct:creator": [
        "person responsible",
        "author",
        "auteur",
        "créateur",
        "coordinator",
        "enseignant",
        "responsible"
    ],

    "dct:description": [
        "objectives",
        "description",
        "abstract",
        "summary",
        "learning outcomes"
    ],

    "dct:language": [
        "language",
        "langue"
    ],
}


# Contexte JSON-LD global
CONTEXT = {
    "dct": "http://purl.org/dc/terms/",
    "dcat": "http://www.w3.org/ns/dcat#",
}


# --------------------------------------------------
# Identifiant unique
# --------------------------------------------------
def id_ressource(fichier):
    fichier = Path(fichier)
    return "urn:ressource:" + fichier.name.replace(" ", "_").replace(".", "_")


# --------------------------------------------------
# 1. PDF : métadonnées intégrées
# --------------------------------------------------
def meta_pdf(fichier):
    reader = PdfReader(fichier)
    meta = reader.metadata

    return {
        "dct:format": "application/pdf",
        "dct:title": (meta.title if meta else None) or "Vide",
        "dct:creator": (meta.author if meta else None) or "Vide",
        "dct:issued": str(meta.creation_date) if meta and meta.creation_date else "Vide",
        "dct:description": "Vide",
        "dct:language": "Vide",
        "dcat:keyword": "Vide",
        "resource_type": "Vide",
        "dcat:theme": "Vide",
        "dct:license": "Vide",
        "pages": len(reader.pages),
        "slides": "Vide",
    }


# --------------------------------------------------
# 2. PDF : tableaux + texte
# --------------------------------------------------
def extraire_pdf(fichier):
    champs = {}
    texte = ""

    with pdfplumber.open(fichier) as pdf:
        for page in pdf.pages:

            for tableau in page.extract_tables():
                for ligne in tableau:
                    if len(ligne) == 2:
                        cle = ligne[0]
                        valeur = ligne[1]

                        if cle:
                            cle = cle.replace("\n", " ").strip()

                            if valeur:
                                valeur = valeur.strip()

                            champs[cle] = valeur

            tp = page.extract_text()

            if tp:
                texte += tp + "\n"

    fiche = meta_pdf(fichier)

    return fiche, champs, texte


# --------------------------------------------------
# 3. DOCX : métadonnées + paragraphes + tableaux
# --------------------------------------------------
def extraire_docx(fichier):
    doc = Document(fichier)
    props = doc.core_properties

    fiche = {
        "dct:format": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "dct:title": props.title or "Vide",
        "dct:creator": props.author or "Vide",
        "dct:issued": str(props.created) if props.created else "Vide",
        "dct:description": "Vide",
        "dct:language": "Vide",
        "dcat:keyword": "Vide",
        "resource_type": "Vide",
        "dcat:theme": "Vide",
        "dct:license": "Vide",
        "pages": "Vide",
        "slides": "Vide"
    }

    champs = {}
    textes = []

    for p in doc.paragraphs:
        if p.text.strip():
            textes.append(p.text.strip())

    for table in doc.tables:
        for row in table.rows:
            cellules = []

            for cell in row.cells:
                texte_cellule = cell.text.strip()

                if texte_cellule:
                    cellules.append(texte_cellule)

            if len(cellules) == 2:
                cle = cellules[0].replace("\n", " ").strip()
                valeur = cellules[1].replace("\n", " ").strip()
                champs[cle] = valeur

            for cellule in cellules:
                textes.append(cellule)

    texte = "\n".join(textes)

    return fiche, champs, texte


# --------------------------------------------------
# 4. TXT : texte brut
# --------------------------------------------------
def extraire_txt(fichier):
    fiche = {
        "dct:format": "text/plain",
        "dct:title": "Vide",
        "dct:creator": "Vide",
        "dct:issued": "Vide",
        "dct:description": "Vide",
        "dct:language": "Vide",
        "dcat:keyword": "Vide",
        "resource_type": "Vide",
        "dcat:theme": "Vide",
        "dct:license": "Vide",
        "pages": "Vide",
        "slides": "Vide"
    }

    try:
        texte = Path(fichier).read_text(encoding="utf-8")
    except UnicodeDecodeError:
        texte = Path(fichier).read_text(encoding="latin-1")

    champs = {}

    return fiche, champs, texte


# --------------------------------------------------
# 5. PPTX : métadonnées + texte des slides
# --------------------------------------------------
def extraire_pptx(fichier):
    presentation = Presentation(fichier)
    props = presentation.core_properties

    fiche = {
        "dct:format": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "dct:title": props.title or "Vide",
        "dct:creator": props.author or "Vide",
        "dct:issued": str(props.created) if props.created else "Vide",
        "dct:description": "Vide",
        "dct:language": "Vide",
        "dcat:keyword": "Vide",
        "slides": len(presentation.slides),
        "resource_type": "Vide",
        "dcat:theme": "Vide",
        "dct:license": "Vide",
        "pages": "Vide",
    }

    champs = {}
    textes = []

    for slide in presentation.slides:
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                if shape.text.strip():
                    textes.append(shape.text.strip())

    texte = "\n".join(textes)

    return fiche, champs, texte


# --------------------------------------------------
# 6. Mapping DCAT
# --------------------------------------------------
def appliquer_mapping_dcat(fiche, champs):
    for champ, valeur in champs.items():
        champ_min = champ.lower()

        for prop, syns in MAPPING_DCAT.items():
            for syn in syns:
                if syn in champ_min:
                    if valeur:
                        fiche[prop] = valeur
                    break

    return fiche


# --------------------------------------------------
# 7. Construire fiche sans enrichissement NLP
# --------------------------------------------------
def construire_fiche_sans_enrichissement(fichier):
    fichier = Path(fichier)
    suffix = fichier.suffix.lower()

    if suffix == ".pdf":
        fiche, champs, texte = extraire_pdf(fichier)

    elif suffix == ".docx":
        fiche, champs, texte = extraire_docx(fichier)

    elif suffix == ".txt":
        fiche, champs, texte = extraire_txt(fichier)

    elif suffix == ".pptx":
        fiche, champs, texte = extraire_pptx(fichier)

    else:
        return None, ""

    fiche = appliquer_mapping_dcat(fiche, champs)

    fiche_jsonld = {
        "@type": "dcat:Dataset",
        "@id": id_ressource(fichier),
    }

    fiche_jsonld.update(fiche)

    return fiche_jsonld, texte


# --------------------------------------------------
# 8. Mots-clés NLP : TF-IDF unigram + bigram
# --------------------------------------------------
def calculer_motscles_tfidf(textes, n=5):
    if not textes:
        return []

    vectorizer = TfidfVectorizer(
        stop_words=stop,
        ngram_range=(1, 2)
    )

    matrice = vectorizer.fit_transform(textes)
    noms = vectorizer.get_feature_names_out()

    resultats = []

    for i in range(len(textes)):
        ligne = matrice[i].toarray()[0]
        scores = zip(noms, ligne)
        scores_tries = sorted(scores, key=lambda x: x[1], reverse=True)

        motscles = []

        for mot, score in scores_tries[:n]:
            if score > 0:
                motscles.append(mot)

        resultats.append(motscles)

    return resultats


# --------------------------------------------------
# 9. Concepts NLP : TF-IDF bigram
# --------------------------------------------------
def calculer_concepts_tfidf(textes, n=5):
    if not textes:
        return []

    vectorizer = TfidfVectorizer(
        stop_words=stop,
        ngram_range=(2, 2)
    )

    matrice = vectorizer.fit_transform(textes)
    noms = vectorizer.get_feature_names_out()

    resultats = []

    for i in range(len(textes)):
        ligne = matrice[i].toarray()[0]
        scores = zip(noms, ligne)
        scores_tries = sorted(scores, key=lambda x: x[1], reverse=True)

        concepts = []

        for concept, score in scores_tries[:n]:
            if score > 0:
                concepts.append(concept)

        resultats.append(concepts)

    return resultats


# --------------------------------------------------
# 10. Description synthétique NLP
# --------------------------------------------------
def generer_description_nlp(texte, nb_phrases=2, max_chars=600):
    if not texte or not texte.strip():
        return "Vide"

    phrases = re.split(r"(?<=[.!?])\s+|\n+", texte)
    phrases = [p.strip() for p in phrases if len(p.strip()) > 30]

    if not phrases:
        texte_court = re.sub(r"\s+", " ", texte).strip()
        return texte_court[:max_chars] if texte_court else "Vide"

    mots = re.findall(r"[a-zA-ZÀ-ÿ]+", texte.lower())

    frequences = {}

    for mot in mots:
        if mot not in stop and len(mot) > 2:
            frequences[mot] = frequences.get(mot, 0) + 1

    if not frequences:
        return phrases[0][:max_chars]

    scores = []

    for index, phrase in enumerate(phrases):
        mots_phrase = re.findall(r"[a-zA-ZÀ-ÿ]+", phrase.lower())

        mots_utiles = []

        for mot in mots_phrase:
            if mot not in stop and len(mot) > 2:
                mots_utiles.append(mot)

        if not mots_utiles:
            score = 0
        else:
            score = sum(frequences.get(mot, 0) for mot in mots_utiles) / len(mots_utiles)

        scores.append((index, phrase, score))

    meilleures = sorted(scores, key=lambda x: x[2], reverse=True)[:nb_phrases]
    meilleures = sorted(meilleures, key=lambda x: x[0])

    description = " ".join(phrase for index, phrase, score in meilleures)
    description = re.sub(r"\s+", " ", description).strip()

    if description:
        return description[:max_chars]

    return "Vide"


# --------------------------------------------------
# 11. Construire catalogue complet
# --------------------------------------------------
def construire_catalogue(dossier="data"):
    fiches = []
    textes = []

    formats_acceptes = [
        ".pdf",
        ".docx",
        ".txt",
        ".pptx"
    ]

    for fichier in Path(dossier).iterdir():
        if fichier.is_file() and fichier.suffix.lower() in formats_acceptes:
            fiche, texte = construire_fiche_sans_enrichissement(fichier)

            if fiche is not None:
                fiches.append(fiche)
                textes.append(texte)

    motscles_tfidf = calculer_motscles_tfidf(textes, n=5)
    concepts_tfidf = calculer_concepts_tfidf(textes, n=5)

    for i in range(len(fiches)):
        fiches[i]["dcat:keyword"] = motscles_tfidf[i]
        fiches[i]["concepts"] = concepts_tfidf[i]

        if fiches[i].get("dct:description") == "Vide":
            fiches[i]["dct:description"] = generer_description_nlp(textes[i])

    catalogue = {
        "@context": CONTEXT,
        "@type": "dcat:Catalog",
        "@id": "urn:catalogue:ressources-pedagogiques",
        "dct:title": "Catalogue FAIR de ressources pédagogiques",
        "dct:description": "Catalogue généré automatiquement à partir de ressources pédagogiques.",
        "dcat:dataset": fiches,
    }

    return catalogue


# --------------------------------------------------
# Programme principal
# --------------------------------------------------
catalogue = construire_catalogue("data")

print(f"Catalogue généré : {len(catalogue['dcat:dataset'])} ressource(s)")

with open("catalogue.jsonld", "w", encoding="utf-8") as f:
    json.dump(catalogue, f, ensure_ascii=False, indent=2)

print("Fichier 'catalogue.jsonld' créé.")