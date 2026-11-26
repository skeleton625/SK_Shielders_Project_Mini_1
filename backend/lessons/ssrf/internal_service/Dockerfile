FROM python:3.12-slim

WORKDIR /opt/ssrf
COPY server.py ./

# 권한 없는 사용자로 실행한다 (표준 라이브러리만 사용, 추가 패키지 없음).
USER 65534:65534
EXPOSE 8080

CMD ["python", "/opt/ssrf/server.py"]
