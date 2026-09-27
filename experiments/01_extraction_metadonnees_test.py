from pathlib import Path
import docx
from pypdf import PdfReader
def extract_docx(fichier):
    doc=docx.Document(fichier)
    prop=doc.core_properties
    info={"Titre":prop.title or "Vide", "Auteur":prop.author or "Vide" , "Date":prop.created or "Vide" , "NbrParg": len(doc.paragraphs) }
    return info

def extract_pdf(fichier):
    pdf=PdfReader(fichier)
    meta=pdf.metadata
    info={"Titre":meta.title or "Vide", "Auteur":meta.author or "Vide" , "Date":meta.creation_date or "Vide" , "NbrPage": len(pdf.pages) }
    return info
    
    
dossier=Path("data")
for f in dossier.iterdir():
    print(f.name, f.suffix)
    if f.is_file():
        if f.suffix==".docx" :
            meta=extract_docx(f)
            print(meta)
        elif f.suffix == ".pdf":
            meta=extract_pdf(f)
            print(meta)
    