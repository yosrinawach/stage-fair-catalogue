import os

from pymongo import MongoClient
from dotenv import load_dotenv


# --------------------------------------------------
# 1. Charger les variables du fichier .env
# --------------------------------------------------
load_dotenv()

mongo_uri = os.getenv("MONGO_URI")

if not mongo_uri:
    raise ValueError("MONGO_URI introuvable. Vérifie ton fichier .env")


# --------------------------------------------------
# 2. Connexion à MongoDB Atlas
# --------------------------------------------------
client = MongoClient(mongo_uri)


# --------------------------------------------------
# 3. Base et collection
# --------------------------------------------------
base = client["fair_catalogue"]
collection = base["resources"]


# --------------------------------------------------
# 4. Afficher toutes les ressources
# --------------------------------------------------
print("=== Toutes les ressources ===")

for doc in collection.find():
    titre = doc.get("dct:title", "Vide")
    format_doc = doc.get("dct:format", "Vide")

    print(titre, "-", format_doc)


# --------------------------------------------------
# 5. Requête par auteur
# --------------------------------------------------
print("\n=== Ressources de Manel BenSassi ===")

for doc in collection.find({"dct:creator": "Manel BenSassi"}):
    print(doc.get("dct:title", "Vide"))


# --------------------------------------------------
# 6. Requête par mot-clé
# --------------------------------------------------
print("\n=== Ressources avec mot-clé 'nosql' ===")

for doc in collection.find({"dcat:keyword": "nosql"}):
    print(doc.get("dct:title", "Vide"))


# --------------------------------------------------
# 7. Requête par format PDF
# --------------------------------------------------
print("\n=== Ressources PDF ===")

for doc in collection.find({"dct:format": "application/pdf"}):
    print(doc.get("dct:title", "Vide"))


# --------------------------------------------------
# 8. Requête par format DOCX
# --------------------------------------------------
print("\n=== Ressources DOCX ===")

for doc in collection.find({
    "dct:format": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
}):
    print(doc.get("dct:title", "Vide"))


# --------------------------------------------------
# 9. Requête par format PPTX
# --------------------------------------------------
print("\n=== Ressources PPTX ===")

for doc in collection.find({
    "dct:format": "application/vnd.openxmlformats-officedocument.presentationml.presentation"
}):
    print(doc.get("dct:title", "Vide"))


# --------------------------------------------------
# 10. Requête : ressources avec concepts
# --------------------------------------------------
print("\n=== Ressources avec concepts extraits ===")

for doc in collection.find({"concepts": {"$exists": True}}):
    print(doc.get("dct:title", "Vide"), "=>", doc.get("concepts", []))