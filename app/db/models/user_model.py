from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    TIMESTAMP,
    Text
)

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)

    email = Column(String(255), unique=True, nullable=False)
    username = Column(String(100), unique=True)

    password = Column(String(255))

    name = Column(String(150))

    avatar_url = Column(Text)

    role = Column(Integer, default=2)

    status = Column(Integer, default=1)

    email_verified = Column(Boolean, default=False)

    last_login = Column(TIMESTAMP)

    created_at = Column(TIMESTAMP)

    updated_at = Column(TIMESTAMP)

    deleted_at = Column(TIMESTAMP)