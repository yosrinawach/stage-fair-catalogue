from pathlib import Path
dossier=Path("data")
total=0
extension={}
for f in dossier.iterdir():
    if f.is_file():
        ext=f.suffix
        if ext in extension:
            extension[ext]+=1
        else:
            extension[ext]=1
        total+=1
print(f"total des fichier= {total}")
for key, val in extension.items():
    print(f"fichier {key}: {val} fichiers ")