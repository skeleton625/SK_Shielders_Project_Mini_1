"""성공 판정: 응답에 실제 users 테이블의 계정·비밀번호 값이 포함되었는지로 판단한다.

입력 문자열에 UNION 같은 단어가 있는지가 아니라, 서버가 실제로 조회해 돌려준 값을 DB의 users 데이터와 비교한다.
"""


def _cells(rows):
    return {str(cell) for row in rows for cell in row if cell is not None}


def evaluate(rows, db_error, users, books, name):
    if db_error:
        return {
            "success": False,
            "reason": "입력값 때문에 SQL 문법이 깨져 데이터베이스 오류가 발생했습니다. 입력이 SQL 코드로 해석되고 있다는 신호입니다. 오류 메시지로 쿼리 구조를 추측해 보세요.",
        }

    cells = _cells(rows)
    leaked = [u for u in users if u["password"] in cells]
    if leaked:
        accounts = ", ".join(u["account"] for u in leaked)
        return {
            "success": True,
            "leaked": [u["account"] for u in leaked],
            "reason": f"도서 검색 결과에 users 테이블의 계정과 비밀번호({accounts})가 섞여 나왔습니다. 입력값이 SQL 구문으로 실행되어 다른 테이블까지 조회되었습니다.",
            "simulated_impact": (
                "실제 서비스였다면 공격자는 검색창 하나로 회원 테이블 전체의 아이디·비밀번호·이메일을 가져갈 수 있습니다. "
                "비밀번호가 평문으로 저장되어 있으므로 곧바로 해당 계정과 관리자 계정으로 로그인할 수 있고, "
                "같은 비밀번호를 쓰는 다른 사이트까지 크리덴셜 스터핑으로 피해가 번집니다. "
                "같은 방식으로 주문·결제·개인정보 테이블도 조회할 수 있으며, DB 계정 권한이 넓다면 데이터 변조·삭제나 파일 읽기·쓰기로 서버 장악까지 이어질 수 있습니다. "
            ),
        }
    if any(u["account"] in cells for u in users):
        return {"success": False, "reason": "users 테이블의 계정명이 노출되었습니다. 같은 행의 password 컬럼도 함께 가져와 보세요."}

    book_rows = {tuple(str(v) for v in (b["id"], b["title"], b["author"], b["price"])) for b in books}
    foreign = [row for row in rows if tuple(str(v) for v in row) not in book_rows]
    if foreign:
        return {"success": False, "reason": "books 테이블에 없는 데이터가 결과에 섞여 나왔습니다. UNION이 동작하고 있습니다. 이제 users 테이블의 계정과 비밀번호를 가져와 보세요."}
    titles = {b["title"] for b in books}
    if len(rows) > 1 and name not in titles:
        return {"success": False, "reason": "WHERE 조건이 우회되어 모든 도서가 조회되었습니다. 하지만 아직 books 테이블 안의 데이터뿐입니다. 다른 테이블(users)의 데이터를 가져올 방법을 찾아보세요."}
    if rows:
        return {"success": False, "reason": "도서명과 정확히 일치하는 도서가 조회되었습니다. 정상 검색입니다."}
    return {"success": False, "reason": "일치하는 도서가 없습니다. 입력값이 SQL 문장 안에서 어떻게 들어가는지 '실행된 SQL'을 확인해 보세요."}
