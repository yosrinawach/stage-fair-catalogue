import pdfplumber
from pathlib import Path

def extraire_tableau(fichier):
    champs = {}
    texte = ""
    with pdfplumber.open(fichier) as pdf:
        for page in pdf.pages:
            for tableau in page.extract_tables():
                for ligne in tableau:
                    if len(ligne) == 2:
                        cle = ligne[0]
                        if cle:
                            cle = cle.replace("\n", " ")
                            champs[cle] = ligne[1]
            texte_page = page.extract_text()
            if texte_page:
                texte += texte_page + "\n"
    return {"champs": champs, "texte": texte}

# Le mapping
MAPPING_DCAT = {
    "Module designation": "dct:title",
    "Person responsible for the module (coordinator)": "dct:creator",
    "Module objectives/intended learning outcomes": "dct:description",
    "Language": "dct:language",
}

# --- Construire la fiche DCAT ---
res = extraire_tableau("data/Module Handbook-BI-30H (1).pdf")
champs = res["champs"]

fiche_dcat = {}
for champ, valeur in champs.items():
    if champ in MAPPING_DCAT:
        nom_dcat = MAPPING_DCAT[champ]
        fiche_dcat[nom_dcat] = valeur     

print("=== FICHE DCAT ===")
for prop, val in fiche_dcat.items():
    print(f"{prop} : {val[:60]}")
    
from nltk import word_tokenize
from nltk.corpus import stopwords

stop = stopwords.words('french') + stopwords.words('english')

def extraire_motscle(texte):
    liste = word_tokenize(texte.lower())   
    d = {}
    for w in liste:
        if w not in stop and w.isalpha():   
            d[w] = d.get(w, 0) + 1
    tri = sorted(d.items(), key=lambda x: x[1], reverse=True)
    return tri[:5]


texte = res["texte"]
motscles = extraire_motscle(texte)
fiche_dcat["dcat:keyword"] = [mot for mot, freq in motscles]

# Réafficher la fiche complète
print("\n=== FICHE DCAT ENRICHIE ===")
for prop, val in fiche_dcat.items():
    print(f"{prop} : {val}")