# DB 초기화 가이드

## 파일 구성 (`db/init/`)

| 파일 | 담당 | 테이블 |
|---|---|---|
| `00_core.sql` | 코어 | `lab_progress` (실패 횟수, 힌트 공개, 성공 여부) |
| `30_brute_force.sql` | 이진호 | `brute_force_users`, `brute_force_attempts` |
| `40_mass_assignment.sql` | 이진호 | `mass_assignment_users` (실습 중 가입한 가상 계정, 세션별) |

채우님 실습은 취약점이 정해지면 `50_<slug>.sql`로 추가하세요. 테이블 이름은 `<slug>_<name>` 규칙을 따릅니다.

## 처음 실행

```bash
cp .env.example .env
docker compose up --build -d
```

## 이미 DB 볼륨이 있는 경우

`db/init/*.sql`은 DB 볼륨이 비어 있을 때 한 번만 자동 실행됩니다. 기존 볼륨이 있다면 둘 중 하나를 쓰세요.

```bash
# 전체 초기화 (모든 실습 데이터 삭제)
docker compose down -v && docker compose up --build -d

# 내 실습만 초기화/적용 (다른 실습은 그대로)
python scripts/reset_lesson.py --list
python scripts/reset_lesson.py brute_force
```

`00_core.sql`을 기존 볼륨에 처음 적용할 때는 아래처럼 한 번 실행하세요.

```bash
docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' < db/init/00_core.sql
```

## 규칙

- 실습 SQL은 `DROP TABLE IF EXISTS`로 시작해서 다시 실행해도 같은 상태가 됩니다.
- 모든 데이터는 가상 데이터입니다. 이메일은 `example.com`만 씁니다.
- 가격은 정수(원)로 저장하고 쉼표는 화면에서 붙입니다.
