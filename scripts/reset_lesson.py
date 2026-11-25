#!/usr/bin/env python3
"""선택한 실습의 DB 테이블만 초기 상태로 되돌립니다. 추가 패키지 없이 docker compose만 사용합니다.

사용법:
  python scripts/reset_lesson.py --list
  python scripts/reset_lesson.py brute_force
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INIT_DIR = ROOT / "db" / "init"
SLUG_RE = re.compile(r"^[a-z][a-z0-9_]*$")
MYSQL = 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"'


def lesson_files():
    found = {}
    for path in sorted(INIT_DIR.glob("[0-9][0-9]_*.sql")):
        slug = path.stem.split("_", 1)[1]
        if slug != "core":
            found[slug] = path
    return found


def run_sql(sql: str) -> None:
    result = subprocess.run(
        ["docker", "compose", "exec", "-T", "db", "sh", "-c", MYSQL],
        input=sql.encode("utf-8"),
        cwd=ROOT,
    )
    if result.returncode != 0:
        sys.exit("DB 실행에 실패했어요. `docker compose up -d`로 db 컨테이너가 떠 있는지 확인해 주세요.")


def main() -> None:
    lessons = lesson_files()
    if len(sys.argv) != 2 or sys.argv[1] in {"-h", "--help"}:
        sys.exit(__doc__)
    if sys.argv[1] == "--list":
        print("\n".join(lessons) or "(db/init 아래에 실습 SQL이 없어요)")
        return
    slug = sys.argv[1]
    if not SLUG_RE.match(slug) or slug not in lessons:
        sys.exit(f"'{slug}' 실습 SQL을 찾을 수 없어요. 가능한 값: {', '.join(lessons)}")
    sql = lessons[slug].read_text(encoding="utf-8")
    # 이 실습의 서버 측 진행 기록(실패 횟수, 힌트, 성공 여부)도 함께 지웁니다.
    sql += f"\nDELETE FROM lab_progress WHERE slug = '{slug}';\n"
    run_sql(sql)
    print(f"'{slug}' 실습 데이터를 초기화했어요.")


if __name__ == "__main__":
    main()
