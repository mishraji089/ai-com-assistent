import os
import openai
from sentence_transformers import SentenceTransformer, util
import json

# Load & cache model
RAG_MODEL = SentenceTransformer('all-MiniLM-L6-v2')  # small and fast

def load_knowledge_base(kb_dir="knowledge_base"):
    docs = []
    for fname in sorted(os.listdir(kb_dir)):
        path = os.path.join(kb_dir, fname)
        if not fname.lower().endswith(".md") and not fname.lower().endswith(".txt"):
            continue
        with open(path, "r", encoding="utf-8") as f:
            docs.append({"id": fname, "text": f.read()})
    # Precompute embeddings
    corpus_embeddings = RAG_MODEL.encode([d['text'] for d in docs], convert_to_tensor=True)
    return docs, corpus_embeddings

# Call once at startup
KB_DOCS, KB_EMBS = load_knowledge_base()

def retrieve_kb_context(email_body: str, top_k=3):
    query_emb = RAG_MODEL.encode(email_body, convert_to_tensor=True)
    hits = util.semantic_search(query_emb, KB_EMBS, top_k=top_k)[0]
    contexts = []
    for h in hits:
        idx = int(h['corpus_id'])
        score = float(h['score'])
        contexts.append({"text": KB_DOCS[idx]['text'], "score": score})
    return contexts

def compose_prompt(email, contexts, sentiment):
    # contexts is list of dicts {'text':..., 'score':...}
    ctx_text = "\n\n---\n\n".join([c['text'] for c in contexts]) if contexts else "No KB match."
    prompt = f"""
You are a professional, empathetic customer support assistant.

Knowledge base (relevant snippets):
{ctx_text}

Customer email:
{email['body']}

Detected customer sentiment: {sentiment}

Compose a concise, friendly, professional reply (<= 300 words), acknowledge frustration if sentiment is Negative, and include troubleshooting steps if applicable. Reference the product if present in the email. Use numbered steps for actions, and provide expected timelines when relevant.
"""
    return prompt

def generate_draft(email, sentiment, openai_model="gpt-4"):
    openai.api_key = os.getenv("OPENAI_API_KEY")
    contexts = retrieve_kb_context(email['body'], top_k=3)
    prompt = compose_prompt(email, contexts, sentiment)
    response = openai.ChatCompletion.create(
        model=openai_model,
        messages=[
            {"role":"system","content":"You are a helpful customer support assistant."},
            {"role":"user","content":prompt}
        ],
        max_tokens=500,
        temperature=0.2
    )
    draft = response['choices'][0]['message']['content'].strip()
    # Optionally include which KB snippets were used for traceability
    kb_ids = [c.get("score") for c in contexts]
    return draft, contexts
