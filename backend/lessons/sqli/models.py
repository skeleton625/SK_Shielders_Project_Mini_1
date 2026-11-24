from extensions import db


class LabProduct(db.Model):
    __tablename__ = "lab_products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    category = db.Column(db.String(60), nullable=False)
    price = db.Column(db.Integer, nullable=False)
