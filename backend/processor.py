from transformers import pipeline
import re
import json

# sentiment model (small, fast)
sentiment_pipeline = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")

URGENT_KEYWORDS = [
    "immediately","urgent","critical","cannot access","can't access","down",
    "not working","asap","as soon as possible","failed","unable to","error"
]

PHONE_RX = re.compile(r'(\+?\d{1,3}[-.\s]?)?(\d{6,15})')  # permissive
EMAIL_RX = re.compile(r'[\w\.-]+@[\w\.-]+\.\w+')

def analyze_sentiment(text: str):
    txt = (text or "").strip()
    if not txt:
        return "Neutral", 0.0
    # limit text length for model
    res = sentiment_pipeline(txt[:512])[0]
    label = res.get("label")  # POSITIVE or NEGATIVE
    score = float(res.get("score", 0.0))
    if score < 0.6:
        return "Neutral", score
    return ("Positive" if label == "POSITIVE" else "Negative"), score

def detect_priority(text: str):
    t = (text or "").lower()
    for k in URGENT_KEYWORDS:
        if k in t:
            return "Urgent"
    return "Not Urgent"

def extract_contacts_and_meta(text: str):
    phones = []
    for m in PHONE_RX.findall(text or ""):
        # m is tuple from groups; join and strip
        num = "".join(m).strip()
        # simple normalization: remove spaces/dashes
        num = re.sub(r'[\s\-.()]','', num)
        if len(num) >= 6:
            phones.append(num)
    emails = EMAIL_RX.findall(text or "")
    # try to pick product mentions (look for 'product', 'order', 'plan', SKU-like tokens)
    products = []
    lines = (text or "").splitlines()
    for ln in lines:
        if "product" in ln.lower() or "order" in ln.lower() or "sku" in ln.lower():
            products.append(ln.strip())
    meta = {"phones": list(dict.fromkeys(phones)), "emails": list(dict.fromkeys(emails)), "products": products}
    return json.dumps(meta)
