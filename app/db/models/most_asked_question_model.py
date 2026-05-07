from sqlalchemy import (
    Column,
    Integer,
    Text,
    TIMESTAMP
)

from app.core.database import Base


class MostAskedQuestion(Base):
    __tablename__ = "most_asked_questions"

    id = Column(Integer, primary_key=True)

    question_text = Column(Text, nullable=False, unique=True)

    frequency = Column(Integer, default=1)

    last_asked = Column(TIMESTAMP)