from nltk import word_tokenize
from nltk.corpus import stopwords
import re
from pathlib import Path
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer

stop=stopwords.words('french')+stopwords.words('english')

def lire_texte_pdf(fichier):
    pdf=PdfReader(fichier)
    texte=""
    for p in pdf.pages:
        texte+=p.extract_text() + "\n"
    return texte
def nettoyer_texte(texte):
    t1=texte.lower().strip()
    t2=re.sub(r"[^a-zA-Z0-9À-ÿ\s.,?!:;-]", " ", t1)
    t3=re.sub(r"\s+", " ", t2)
    return t3
def extraire_motscle(texte):
    liste=word_tokenize(texte)
    dict={}
    for w in liste:
        if w not in stop:
            if w not in dict:
                dict[w]=1
            else:
                dict[w]+=1
    tri=sorted(dict.items(), key=lambda x: x[1], reverse=True)
    return (tri[:6] if len(tri)>=6 else tri)

dossier=Path('data')
fichiers=[]
doc=[]
for f in dossier.iterdir():
    if f.is_file() and f.suffix==".pdf":
        fichiers.append(f.name)
        texte=lire_texte_pdf(f)
        texte_nettoyé=nettoyer_texte(texte)
        doc.append(texte_nettoyé)
print(f"Nombre de documents chargés : {len(doc)}")
print(f"Noms : {fichiers}")


print("\n------Comparaison TF vs TF-IDF-----------")
print(f"Fichier: {fichiers[0]}")
print("\n** Méthode TF: **")
mots=extraire_motscle(doc[0])
for m,s in mots:
    print(f"{m}: {s} ")

print("\n** Methodes TF-IDF **")
vec=TfidfVectorizer(stop_words=stop)
matrice=vec.fit_transform(doc)
noms=vec.get_feature_names_out()

ligne=matrice[0].toarray()[0]
score=zip(noms, ligne)
score_trié=sorted(score, key=lambda x: x[1], reverse=True)
for m, s in score_trié[:6]:
    if s>0:
        print(f"{m}: {s:.3f}")
        
