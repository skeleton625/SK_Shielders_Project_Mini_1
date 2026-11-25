-- 공통: 실습 진행 상태 (코어 담당자 관리)
-- 실패 횟수, 힌트 공개, 성공 여부를 서버가 세션 식별자 기준으로 보관합니다.
SET NAMES utf8mb4;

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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
