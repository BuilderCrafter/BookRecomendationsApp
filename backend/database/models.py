from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import BigInteger, SmallInteger, Text, Integer, TIMESTAMP, ForeignKey, CheckConstraint

class Base(DeclarativeBase):
    pass

class Book(Base):
    __tablename__ = "books"
    book_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    isbn: Mapped[str] = mapped_column(Text, unique=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    author: Mapped[str | None] = mapped_column(Text)
    pub_year: Mapped[int | None] = mapped_column(Integer)
    publisher: Mapped[str | None] = mapped_column(Text)

class Rating(Base):
    __tablename__ = "ratings"
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    book_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("books.book_id", ondelete="CASCADE"), primary_key=True)
    rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    __table_args__ = (CheckConstraint("rating BETWEEN 1 AND 10", name="ck_rating_range"),)

class Image(Base):
    __tablename__ = "images"
    book_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("books.book_id", ondelete="CASCADE"), primary_key=True)
    key_s: Mapped[str | None] = mapped_column(Text)
    key_m: Mapped[str | None] = mapped_column(Text)
    key_l: Mapped[str | None] = mapped_column(Text)
