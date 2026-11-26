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


# Brute Force / Mass Assignment 실습용 테이블. 새 DB 볼륨에서는 db/init/*.sql 이 만들어 주지만,
# 이미 mysql_data 볼륨이 있으면 init 스크립트가 다시 실행되지 않으므로 없을 때만 만든다.
LAB_TABLE_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS lab_progress (
      session_id     VARCHAR(64)  NOT NULL,
      slug           VARCHAR(40)  NOT NULL,
      page_id        VARCHAR(40)  NOT NULL,
      failures       INT          NOT NULL DEFAULT 0,
      hints_unlocked INT          NOT NULL DEFAULT 0,
      solved         TINYINT(1)   NOT NULL DEFAULT 0,
      updated_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
      PRIMARY KEY (session_id, slug, page_id),
      KEY idx_lab_progress_slug (slug)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS brute_force_users (
      id          INT          NOT NULL AUTO_INCREMENT,
      username    VARCHAR(40)  NOT NULL,
      password    VARCHAR(100) NOT NULL,
      email       VARCHAR(100) NOT NULL,
      description VARCHAR(200) NOT NULL,
      PRIMARY KEY (id),
      UNIQUE KEY uq_brute_force_users_username (username)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """,
    """
    INSERT IGNORE INTO brute_force_users (id, username, password, email, description) VALUES
      (1, 'abdul84',      '1234',      'abdul84@gmail.com',  'Abdul’s Account'),
      (2, 'crazyCyper05', 'q@p2fd5R',  'cc020623@naver.com', 'crazyCyper’s Account')
    """,
    """
    CREATE TABLE IF NOT EXISTS brute_force_attempts (
      id           BIGINT      NOT NULL AUTO_INCREMENT,
      session_id   VARCHAR(64) NOT NULL,
      username     VARCHAR(40) NOT NULL,
      succeeded    TINYINT(1)  NOT NULL DEFAULT 0,
      attempted_at TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY (id),
      KEY idx_brute_force_attempts_lookup (session_id, username, attempted_at)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS mass_assignment_users (
      id          INT          NOT NULL AUTO_INCREMENT,
      session_id  VARCHAR(64)  NOT NULL,
      practice    VARCHAR(20)  NOT NULL,
      username    VARCHAR(40)  NOT NULL,
      password    VARCHAR(100) NOT NULL,
      email       VARCHAR(100) NOT NULL,
      role        VARCHAR(20)  NOT NULL DEFAULT 'user',
      is_admin    TINYINT(1)   NOT NULL DEFAULT 0,
      created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY (id),
      UNIQUE KEY uq_mass_assignment_users (session_id, practice, username)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
    """,
]


def initialize_lab_tables():
    """Create the raw-SQL lesson tables (lab_progress, brute_force_*, mass_assignment_users) if they are missing."""
    from sqlalchemy import text

    for statement in LAB_TABLE_STATEMENTS:
        db.session.execute(text(statement))
    db.session.commit()
