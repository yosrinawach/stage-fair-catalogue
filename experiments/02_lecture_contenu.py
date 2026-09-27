import docx
from pypdf import PdfReader

def lire_texte_docx(fichier):
    doc=docx.Document(fichier)
    texte=''
    for p in doc.paragraphs:
        texte+= p.text + '\n'
    return texte

def lire_texte_pdf(fichier):
    pdf=PdfReader(fichier)
    texte=''
    for p in pdf.pages:
        texte+= p.extract_text() + '\n'
    return texte

text=lire_texte_docx("data/Module Handbook-BI-30H.docx")
text2=lire_texte_pdf("data/CV_Yosri_Nawach (1).pdf")

print(text)
print(text2)