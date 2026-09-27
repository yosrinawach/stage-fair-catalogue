from pypdf import PdfReader
from nltk import sent_tokenize
import re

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

texte = lire_texte_pdf("data/Module Handbook-BI-30H (1).pdf")
texte=nettoyer_texte(texte)
phrases=sent_tokenize(texte)

print(phrases[:3])