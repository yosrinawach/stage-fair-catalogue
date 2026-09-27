import json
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
# 4. Lire le catalogue JSON-LD
# --------------------------------------------------
with open("catalogue.jsonld", "r", encoding="utf-8") as fichier:
    catalogue = json.load(fichier)


# --------------------------------------------------
# 5. Récupérer les ressources
# --------------------------------------------------
ressources = catalogue["dcat:dataset"]


# --------------------------------------------------
# 6. Insérer ou mettre à jour chaque ressource
# --------------------------------------------------
for ressource in ressources:
    # On utilise @id comme _id MongoDB pour éviter les doublons
    ressource["_id"] = ressource["@id"]

    collection.replace_one(
        {"_id": ressource["_id"]},
        ressource,
        upsert=True
    )


print(f"{len(ressources)} ressource(s) insérée(s) ou mise(s) à jour dans MongoDB Atlas.")