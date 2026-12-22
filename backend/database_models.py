from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    UniqueConstraint
)

from sqlalchemy.orm import relationship

from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=False)

    email = Column(String(255), unique=True, nullable=False)

    hashed_password = Column(String, nullable=False)

    subjects = relationship(
        "Subject",
        back_populates="owner",
        cascade="all, delete-orphan"
    )


class Subject(Base):
    __tablename__ = "subjects"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "name",
            name="uq_subject_user_name"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=False)

    estimated = Column(Integer, default=1, nullable=False)

    conducted = Column(Integer, default=0, nullable=False)

    attended = Column(Integer, default=0, nullable=False)

    created_at = Column(String, nullable=False)

    updated_at = Column(String, nullable=False)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    owner = relationship(
        "User",
        back_populates="subjects"
    )