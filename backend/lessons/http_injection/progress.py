"""HTML Injection - Reflected (URL) 실습의 진행 상태 저장소 (공통 LabProgress 사용)."""
from common.lab_support import FAILURES_PER_HINT, LabProgress

COOKIE_NAME = "http_injection_lab_id"

_tracker = LabProgress()
get_state = _tracker.get_state
record_attempt = _tracker.record_attempt

__all__ = ["COOKIE_NAME", "FAILURES_PER_HINT", "get_state", "record_attempt"]
