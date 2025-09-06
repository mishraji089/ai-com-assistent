from sqlalchemy import Column, Integer, String, Text, DateTime
from database import Base
import datetime

class Email(Base):
    __tablename__ = "emails"
    id = Column(Integer, primary_key=True, index=True)
    sender = Column(String, index=True)
    subject = Column(String)
    body = Column(Text)
    received_at = Column(DateTime, default=datetime.datetime.utcnow)
    sentiment = Column(String, nullable=True)
    sentiment_score = Column(String, nullable=True)
    priority = Column(String, default="Not Urgent")
    status = Column(String, default="pending")  # pending/resolved/sent
    draft_response = Column(Text, nullable=True)
    extracted = Column(Text, nullable=True)  # JSON string for phone, alt email, products
