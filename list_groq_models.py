import os
from dotenv import load_dotenv
from groq import Groq


load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY introuvable dans .env")

client = Groq(api_key=api_key)

models = client.models.list()

print("=== Modèles disponibles Groq ===")

for model in models.data:
    print(model.id)