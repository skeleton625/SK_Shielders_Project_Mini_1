"""의도적으로 취약한 도서 검색 쿼리 (SQL Injection 실습 전용).

이 파일에는 '취약한 동작'만 둔다. 라우팅, 힌트, 성공 판정은 다른 파일에서 처리한다.
취약점: GET 파라미터로 받은 도서명을 SQL 문자열에 그대로 이어 붙인다.
"""
from sqlalchemy import text

from extensions import db


def build_sql(name):
    return f"SELECT id, title, author, price FROM books WHERE title = '{name}'"


def search_books(name):
    # [snippet-start]
    # 취약: 입력값을 SQL 문자열에 직접 이어 붙여, 따옴표와 SQL 구문이 그대로 실행된다.
    sql = f"SELECT id, title, author, price FROM books WHERE title = '{name}'"
    result = db.session.execute(text(sql))
    # [snippet-end]
    return list(result.keys()), [list(row) for row in result.fetchmany(50)]
