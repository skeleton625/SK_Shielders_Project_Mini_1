"""같은 기능의 안전한 구현: 파라미터 바인딩으로 입력값을 데이터로만 전달한다."""
from sqlalchemy import text

from extensions import db


def search_books(name):
    # [snippet-start]
    # 안전: SQL 구조는 고정하고, 입력값은 바인딩 파라미터(:name)로 따로 전달한다.
    sql = "SELECT id, title, author, price FROM books WHERE title = :name"
    result = db.session.execute(text(sql), {"name": name})
    # [snippet-end]
    return list(result.keys()), [list(row) for row in result.fetchmany(50)]
