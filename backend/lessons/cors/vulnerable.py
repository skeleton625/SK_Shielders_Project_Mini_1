"""의도적으로 취약한 CORS 정책 (CORS 오설정 실습 전용).

이 파일에는 '취약한 동작'만 둔다. 요청 처리, 브라우저 검사 흉내, 성공 판정은 다른 파일에서 처리한다.
취약점: 출처(Origin)를 정확히 비교하지 않고 문자열 포함 여부로 검사하며, null 출처까지 허용한 채
요청의 Origin을 그대로 Access-Control-Allow-Origin에 반사하고 자격 증명(쿠키)까지 허용한다.
"""


def cors_headers(origin):
    # [snippet-start]
    # 취약: 'vuln-bank.local' 이라는 글자가 들어 있기만 하면 허용하고, 로컬 테스트용으로 null 출처도 허용한다.
    headers = {}
    if origin and ("vuln-bank.local" in origin or origin == "null"):
        headers["Access-Control-Allow-Origin"] = origin  # 요청의 Origin을 그대로 반사
        headers["Access-Control-Allow-Credentials"] = "true"  # 쿠키가 담긴 응답도 읽게 허용
    # [snippet-end]
    return headers
