-- Mass Assignment 실습: 회원가입으로 만든 가상 계정을 실습 세션별로 저장합니다.
-- 재실행 가능. 기존 가상 계정(brute_force_users)은 건드리지 않고, 같은 이름으로는 가입하지 못하게 막는 데만 읽습니다.
SET NAMES utf8mb4;

DROP TABLE IF EXISTS mass_assignment_users;

CREATE TABLE mass_assignment_users (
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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
