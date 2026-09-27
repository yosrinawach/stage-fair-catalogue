import pdfplumber
from pathlib import Path

def extraire_tableau(fichier):
    champs = {}          # 📊 métadonnées structurées (pour DCAT)
    texte = ""           # 📄 texte complet (pour NLP)

    with pdfplumber.open(fichier) as pdf:
        for page in pdf.pages:
            # Les tableaux → champs structurés
            for tableau in page.extract_tables():
                for ligne in tableau:
                    if len(ligne) == 2:
                        cle = ligne[0]
                        valeur = ligne[1]
                        if cle:                          
                            cle = cle.replace("\n", " ") 
                            champs[cle] = valeur
            # Le texte complet
            texte_page = page.extract_text()
            if texte_page:
                texte += texte_page + "\n"

    return {"champs": champs, "texte": texte}


path = Path('data')
for file in path.iterdir():
    if file.is_file() and file.suffix == ".pdf":
        res = extraire_tableau(file)
        print(f"\n {file.name}")
        print(f"   Champs extraits : {len(res['champs'])}")
        print(f"   Texte : {len(res['texte'])} caractères")
        
    # Afficher les champs du PREMIER document en détail
res = extraire_tableau("data/Module Handbook-BI-30H (1).pdf")

print("=== LES 15 CHAMPS EXTRAITS ===")
for cle, valeur in res["champs"].items():
    print(f"\n🔑 {cle}")
    print(f"   → {valeur[:60]}...")