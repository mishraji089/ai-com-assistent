import imaplib
import email
from email.header import decode_header
from email.utils import parsedate_to_datetime
import os
from typing import List
from datetime import datetime

KEYWORDS = ["support", "query", "request", "help"]

def fetch_emails_imap(imap_host: str, username: str, password: str, mailbox="INBOX"):
    results = []
    mail = imaplib.IMAP4_SSL(imap_host)
    mail.login(username, password)
    mail.select(mailbox)
    status, data = mail.search(None, 'UNSEEN')
    if status != "OK":
        mail.logout()
        return results

    for num in data[0].split():
        res, msg_data = mail.fetch(num, '(RFC822)')
        if res != "OK":
            continue
        raw = msg_data[0][1]
        msg = email.message_from_bytes(raw)
        subj, enc = decode_header(msg.get("Subject", ""))[0]
        if isinstance(subj, bytes):
            subj = subj.decode(enc or "utf-8", errors="ignore")
        from_ = msg.get("From", "")
        date_str = msg.get("Date", "")
        try:
            dt = parsedate_to_datetime(date_str)
        except Exception:
            dt = datetime.utcnow()

        # extract plain text body
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                ctype = part.get_content_type()
                cdispo = str(part.get("Content-Disposition") or "")
                if ctype == "text/plain" and "attachment" not in cdispo:
                    charset = part.get_content_charset() or "utf-8"
                    body = part.get_payload(decode=True).decode(charset, errors="replace")
                    break
        else:
            charset = msg.get_content_charset() or "utf-8"
            body = msg.get_payload(decode=True).decode(charset, errors="replace")

        subj_lower = (subj or "").lower()
        if any(k in subj_lower for k in KEYWORDS):
            results.append({
                "sender": from_,
                "subject": subj,
                "body": body,
                "received_at": dt.isoformat()
            })

        # Optional: mark as seen or leave unread
        # mail.store(num, '+FLAGS', '\\Seen')

    mail.logout()
    return results


# For testing without real IMAP, you can create a simulate_fetch_emails() function returning sample dicts.
