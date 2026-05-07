from sqlalchemy import (
    Column,
    Integer,
    Float,
    String,
    Text,
    TIMESTAMP
)

from sqlalchemy.dialects.postgresql import ARRAY

from app.core.database import Base


class TestResult(Base):
    __tablename__ = "test_results"

    test_id = Column(Integer, primary_key=True)

    question = Column(Text, nullable=False)

    ground_truth = Column(Text)

    agent_answer = Column(Text)

    retrieved_contexts = Column(ARRAY(Text))

    faithfulness_score = Column(Float)

    answer_relevance_score = Column(Float)

    context_precision_score = Column(Float)

    answer_correctness_score = Column(Float)

    evaluator_model = Column(
        String(50),
        default="gemini-1.5-flash"
    )

    latency_ms = Column(Integer)

    evaluated_at = Column(TIMESTAMP)