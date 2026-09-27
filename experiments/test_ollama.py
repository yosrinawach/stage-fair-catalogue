import requests


url = "http://localhost:11434/api/generate"

payload = {
    "model": "qwen2.5:1.5b",
    "prompt": "Explique en une phrase ce qu'est le standard DCAT.",
    "stream": False
}

response = requests.post(url, json=payload)

data = response.json()

print(data["response"])