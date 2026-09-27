import re
from pypdf import PdfReader

def nettoyer_texte(texte):
    t1=texte.lower().strip()
    t2=re.sub(r"[^a-zA-Z0-9À-ÿ\s]", " ", t1)
    t3=re.sub(r"\s+", " ", t2)
    return t3
def lire_texte_pdf(fichier):
    pdf=PdfReader(fichier)
    texte=""
    for p in pdf.pages:
        texte+=p.extract_text() + "\n"
    return texte

sale = lire_texte_pdf("data/CV_Yosri_Nawach (1).pdf")
print(nettoyer_texte(sale)[:300])

