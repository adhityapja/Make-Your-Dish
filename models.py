# models.py
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
import datetime
import json

Base = declarative_base()
engine = create_engine("sqlite:///cookmate.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)

class Recipe(Base):
    __tablename__ = "recipes"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200))
    json_data = Column(Text)  # store recipe JSON
    tags = Column(String(200), default="")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    def as_dict(self):
        data = {
            "id": self.id,
            "title": self.title,
            "data": json.loads(self.json_data),
            "tags": self.tags,
            "created_at": self.created_at.isoformat()
        }
        return data

def init_db():
    Base.metadata.create_all(bind=engine)
