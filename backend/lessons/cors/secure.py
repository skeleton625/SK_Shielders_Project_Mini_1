"""같은 기능의 안전한 CORS 정책: 정확히 일치하는 허용 목록으로만 출처를 허용한다."""

ALLOWED_ORIGINS = {"https://www.vuln-bank.local"}


def cors_headers(origin):
    # [snippet-start]
    # 안전: scheme·host·port까지 정확히 같은 출처만 허용하고, null 출처와 반사는 허용하지 않는다.
    headers = {"Vary": "Origin"}  # 출처마다 응답이 다르다는 것을 캐시에 알린다.
    if origin in ALLOWED_ORIGINS:
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
    # [snippet-end]
    return headers
