
import torch
import json
import os
import re
import unicodedata
import torch.nn.functional as F

from fastapi import FastAPI
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForCausalLM
from sentence_transformers import SentenceTransformer

app = FastAPI(title="MedQuality AI API")

BASE = "/content/drive/MyDrive/MedQuality_AI"
DATA = BASE + "/03_Dataset_entrainement"
MODEL_PATH = "/content/Qwen2.5-1.5B-Instruct"

print("Chargement des données...")
embeddings = torch.load(
    DATA + "/embeddings_reglementaires.pt",
    map_location="cpu",
    weights_only=True
)
with open(DATA + "/index_reglementaire.json", encoding="utf-8") as f:
    passages = json.load(f)

# Texte réglementaire intégral pour l'article 10 §9
MDR_PATH = BASE + "/02_Donnees/MDR_2017_745_FR_2026-07-19.txt"

with open(MDR_PATH, encoding="utf-8") as f:
    mdr_text = f.read()

match_p9 = re.search(
    r"9\.\s*Les fabricants veillent à ce que des procédures existent.*?(?=\n\s*10\.\s)",
    mdr_text,
    flags=re.S
)

ARTICLE_10_P9 = match_p9.group(0).strip() if match_p9 else None

print("Article 10 §9 chargé :", len(ARTICLE_10_P9 or ""), "caractères")


embeddings = F.normalize(embeddings.float(), p=2, dim=1)

print("Chargement du modèle...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_PATH,
    dtype=torch.float16,
    device_map="auto"
)

embedder = SentenceTransformer(
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    device="cuda"
)

class Question(BaseModel):
    question: str

@app.get("/health")
def health():
    return {"status": "ok", "passages": len(passages)}


@app.post("/question")
def repondre(data: Question):
    question = data.question.strip()

    # Détection d'une question portant sur l'article 10 §9
    q_normalisee = unicodedata.normalize("NFD", question.lower())
    q_normalisee = "".join(
        c for c in q_normalisee
        if unicodedata.category(c) != "Mn"
    )

    cible_article_10_p9 = (
        re.search(r"\barticle\s*10\b", q_normalisee)
        and re.search(r"(?:§|paragraphe)\s*9\b", q_normalisee)
    )

    sources = []
    contexte = ""

    if cible_article_10_p9 and ARTICLE_10_P9:
        source = "Règlement (UE) 2017/745 — article 10, paragraphe 9"
        contexte = (
            f"[SOURCE OFFICIELLE]\n"
            f"{source}\n"
            f"{ARTICLE_10_P9}\n"
        )
        sources.append({
            "reference": source,
            "document": "Règlement (UE) 2017/745",
            "article": "Article 10",
            "paragraphe": "9",
            "type_source": "Texte réglementaire consolidé",
            "score": None
        })

    else:
        vecteur = embedder.encode(
            question,
            convert_to_tensor=True,
            normalize_embeddings=True
        ).cpu().float()

        scores = torch.matmul(embeddings, vecteur)
        valeurs, indices = torch.topk(scores, k=4)

        for n, (idx, score) in enumerate(
            zip(indices.tolist(), valeurs.tolist()), 1
        ):
            p = passages[idx]
            texte = p.get("passage", "")
            source = p.get("source", "MDR")

            sources.append({
                "reference": f"S{n} — {source}",
                "score": round(float(score), 3)
            })
            contexte += f"\n[S{n}] {source}\n{texte}\n"

    messages = [
        {
            "role": "system",
            "content": """Tu es MedQuality AI, assistant réglementaire spécialisé dans les dispositifs médicaux.

Tu réponds exclusivement à partir du texte réglementaire fourni.

Pour une question portant sur l'article 10, paragraphe 9 du MDR :

1. Présente d'abord les deux obligations introductives :
- Maintenir la conformité de la production en série aux exigences du règlement, en tenant compte en temps utile des modifications de conception, des caractéristiques des dispositifs, des normes harmonisées et des spécifications communes.
- Établir, documenter, appliquer, maintenir, mettre à jour et améliorer en permanence un système de gestion de la qualité garantissant la conformité au règlement, de manière proportionnée à la classe de risque et au type de dispositif.

2. Présente ensuite les treize domaines du système de gestion de la qualité, de a) à m), en respectant le contenu et l'ordre du texte source.

3. Ne supprime aucun domaine et ne fusionne pas plusieurs exigences.
4. N'ajoute aucune obligation provenant d'un autre article ou d'une annexe.
5. N'ajoute aucune interprétation, recommandation ou conclusion non demandée.
6. Si une information manque dans les sources, signale-le.
7. Ne prétends pas que le texte consolidé remplace les actes officiels publiés au Journal officiel de l'Union européenne.

Réponds en français, avec des titres et une présentation lisible.
Termine uniquement par : Validation humaine nécessaire."""
        },
        {
            "role": "user",
            "content": f"Question : {question}\n\nSources réglementaires :\n{contexte}"
        }
    ]

    prompt = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)

    with torch.no_grad():
        output = model.generate(
            **inputs,
            max_new_tokens=1600,
            do_sample=False,
            repetition_penalty=1.08,
            pad_token_id=tokenizer.eos_token_id
        )

    answer = tokenizer.decode(
        output[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True
    )

    return {"reponse": answer, "sources": sources}

