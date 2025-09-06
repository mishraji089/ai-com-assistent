from fastapi import FastAPI, BackgroundTasks
from database import init_db, SessionLocal
from models import Email as EmailModel
from email_fetcher import fetch_emails_imap
from processor import analyze_sentiment, detect_priority, extract_contacts_and_meta
from response_generator import generate_draft
from send_mail import send_reply
import os, json, heapq
from sqlalchemy.orm import Session
from datetime import datetime

app = FastAPI()

@app.on_event("startup")
def startup():
    init_db()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def save_email_to_db(db: Session, email_dict):
    e = EmailModel(
        sender=email_dict['sender'],
        subject=email_dict['subject'],
        body=email_dict['body'],
        received_at=datetime.fromisoformat(email_dict['received_at']),
    )
    db.add(e)
    db.commit()
    db.refresh(e)
    return e

@app.post("/process")
def process_new_emails(background: BackgroundTasks = None):
    # fetch from IMAP
    imap_host = os.getenv("IMAP_HOST")
    imap_user = os.getenv("IMAP_EMAIL")
    imap_pass = os.getenv("IMAP_PASSWORD")
    items = fetch_emails_imap(imap_host, imap_user, imap_pass)

    db = next(get_db())
    pq = []  # (priority_value, index, email_db_id)
    for i, item in enumerate(items):
        # persist first
        e = save_email_to_db(db, item)
        # analyze
        sentiment, score = analyze_sentiment(item['body'])
        priority = detect_priority(item['subject'] + " " + item['body'])
        extracted = extract_contacts_and_meta(item['body'])
        # generate draft (you might do this in background)
        draft, contexts = generate_draft(item, sentiment)
        # update DB record
        e.sentiment = sentiment
        e.sentiment_score = str(score)
        e.priority = priority
        e.extracted = extracted
        e.draft_response = draft
        db.add(e)
        db.commit()
        # priority queue: Urgent -> 0, Not Urgent -> 1
        pr_val = 0 if priority == "Urgent" else 1
        heapq.heappush(pq, (pr_val, i, e.id))

    # return results (front-end will fetch /emails)
    return {"processed": len(items)}

# endpoints for retrieving emails
from fastapi import Depends
from sqlalchemy.orm import Session as SASession

@app.get("/emails")
def list_emails(db: SASession = next(get_db())):
    items = db.query(EmailModel).order_by(EmailModel.priority.asc(), EmailModel.received_at.desc()).all()
    res = []
    for it in items:
        res.append({
            "id": it.id,
            "sender": it.sender,
            "subject": it.subject,
            "body": it.body,
            "received_at": it.received_at.isoformat(),
            "sentiment": it.sentiment,
            "priority": it.priority,
            "status": it.status,
            "draft_response": it.draft_response,
            "extracted": it.extracted
        })
    return res

@app.post("/send/{email_id}")
def send_email(email_id: int, db: SASession = next(get_db())):
    e = db.query(EmailModel).filter(EmailModel.id == email_id).first()
    if not e:
        return {"error": "not found"}
    # send
    # parse recipient from stored sender (may include name <mail@>)
    to = e.sender
    subj = f"Re: {e.subject}"
    body = e.draft_response or "Hello, thanks for contacting us."
    send_reply(to, subj, body)
    e.status = "sent"
    db.add(e); db.commit()
    return {"sent": True}
