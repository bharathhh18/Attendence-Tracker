from sqlalchemy import Column, Integer, String
from database import Base


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)

    estimated = Column(Integer, default=1, nullable=False)
    conducted = Column(Integer, default=0, nullable=False)
    attended = Column(Integer, default=0, nullable=False)

    created_at = Column(String, nullable=False)
    updated_at = Column(String, nullable=False)