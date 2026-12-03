from sqlalchemy import Column, Integer, String, Boolean, DateTime, func
from datetime import datetime
from app.config.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(150), nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True )
    password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    verified_at = Column(DateTime(timezone=True), nullable=True, default=None)
    updated_at = Column(DateTime(timezone=True), nullable=True, default=None, onupdate=datetime.now)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    