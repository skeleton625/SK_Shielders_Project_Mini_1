from extensions import db
from common.models import Book, User


BOOKS = [
    {"id": 1, "title": "듄 신장판 전집 세트", "author": "프랭크 허버트", "price": 117000},
    {"id": 2, "title": "싯다르타", "author": "헤르만 헤세", "price": 8000},
    {"id": 3, "title": "이방인", "author": "알베르 카뮈", "price": 10000},
    {"id": 4, "title": "AI 시대 기업 보안 가이드", "author": "김유경", "price": 32000},
    {"id": 5, "title": "가호", "author": "무라카미 하루키", "price": 18500},
]

USERS = [
    {
        "id": 1,
        "account": "abdul84",
        "password": "1234",
        "email": "abdul84@gmail.com",
        "description": "Abdul’s Account",
    },
    {
        "id": 2,
        "account": "crazyCyper05",
        "password": "q@p2fd5R",
        "email": "cc020623@naver.com",
        "description": "crazyCyper’s Account",
    },
]


def initialize_common_tables():
    """Create shared tables and insert the sample training rows if absent."""
    db.create_all()
    if db.session.query(Book.id).first() is None:
        db.session.add_all(Book(**book) for book in BOOKS)
    if db.session.query(User.id).first() is None:
        db.session.add_all(User(**user) for user in USERS)
    db.session.commit()
