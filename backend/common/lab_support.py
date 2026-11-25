"""여러 실습이 함께 쓰는 진행 상태 관리와 코드 조각 추출.

- 브라우저에는 서버가 발급한 무작위 실습 식별자(HttpOnly 쿠키)만 저장한다.
- 실패 횟수와 성공 여부는 서버 메모리에만 있으므로 브라우저에서 조작할 수 없다.
- 공개된 힌트 수는 줄어들지 않는다. 백엔드 재시작 시 진행 상태는 초기화된다.
이 모듈은 취약점과 무관한 공통 코드이므로 안전하게 작성한다.
"""
import inspect
import secrets
import textwrap
import threading
from collections import OrderedDict

FAILURES_PER_HINT = 2


def _new_state():
    return {"failures": 0, "revealed": 0, "solved": False}


def _valid_id(lab_id):
    return isinstance(lab_id, str) and len(lab_id) == 43 and lab_id.replace("-", "").replace("_", "").isalnum()


class LabProgress:
    """실습 하나의 진행 상태 저장소. 실습마다 인스턴스를 따로 만든다."""

    def __init__(self, max_entries=5000):
        self._lock = threading.Lock()
        self._store = OrderedDict()
        self._max_entries = max_entries

    def get_state(self, lab_id):
        """식별자에 해당하는 상태를 돌려준다. 알 수 없는 식별자면 새로 발급한다."""
        with self._lock:
            if not _valid_id(lab_id) or lab_id not in self._store:
                lab_id = secrets.token_urlsafe(32)
                self._store[lab_id] = _new_state()
                while len(self._store) > self._max_entries:
                    self._store.popitem(last=False)
            self._store.move_to_end(lab_id)
            return lab_id, dict(self._store[lab_id])

    def record_attempt(self, lab_id, success, hint_count):
        with self._lock:
            state = self._store[lab_id]
            if success:
                state["solved"] = True
            elif not state["solved"]:
                state["failures"] += 1
                state["revealed"] = max(state["revealed"], min(state["failures"] // FAILURES_PER_HINT, hint_count))
            return dict(state)


def extract_snippet(func):
    """함수 소스에서 [snippet-start]~[snippet-end] 구간(여러 개 가능)의 핵심 코드만 이어 붙여 돌려준다."""
    picked, inside = [], False
    for line in inspect.getsource(func).splitlines():
        if "[snippet-start]" in line:
            inside = True
        elif "[snippet-end]" in line:
            inside = False
        elif inside:
            picked.append(line)
    return textwrap.dedent("\n".join(picked))
