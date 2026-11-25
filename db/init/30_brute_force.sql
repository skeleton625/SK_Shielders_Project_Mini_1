-- 담당: 이진호 / Brute Force
-- 재실행 가능. 비밀번호는 실습을 위해 일부러 평문으로 저장합니다(가상 계정 전용).
-- 안전한 구현에서는 해시 저장 + 시도 횟수 제한을 쓰고, 그 기록을 brute_force_attempts에 남깁니다.
SET NAMES utf8mb4;

DROP TABLE IF EXISTS brute_force_attempts;
DROP TABLE IF EXISTS brute_force_users;

CREATE TABLE brute_force_users (
  id          INT          NOT NULL AUTO_INCREMENT,
  username    VARCHAR(40)  NOT NULL,
  password    VARCHAR(100) NOT NULL,
  email       VARCHAR(100) NOT NULL,
  description VARCHAR(200) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_brute_force_users_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

INSERT INTO brute_force_users (id, username, password, email, description) VALUES
  (1, 'abdul84',      '1234',      'abdul84@gmail.com',  'Abdul’s Account'),
  (2, 'crazyCyper05', 'q@p2fd5R',  'cc020623@naver.com', 'crazyCyper’s Account');

CREATE TABLE brute_force_attempts (
  id           BIGINT      NOT NULL AUTO_INCREMENT,
  session_id   VARCHAR(64) NOT NULL,
  username     VARCHAR(40) NOT NULL,
  succeeded    TINYINT(1)  NOT NULL DEFAULT 0,
  attempted_at TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_brute_force_attempts_lookup (session_id, username, attempted_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
