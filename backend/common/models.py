from extensions import db


class Book(db.Model):
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Integer, nullable=False)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    account = db.Column(db.String(80), nullable=False, unique=True)
    # Plaintext is intentional for the isolated SQLi training dataset.
    password = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    description = db.Column(db.String(200), nullable=False)
