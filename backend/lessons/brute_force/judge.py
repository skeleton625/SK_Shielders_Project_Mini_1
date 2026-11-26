MIN_FAILURES = 3


def evaluate(succeeded, prior_failures):
    """서버에 기록된 실제 시도 이력으로 판정합니다.

    같은 계정으로 이미 여러 번 실패한 뒤에도 서버가 막지 않고 로그인에 성공시켰다면
    '시도 횟수 제한이 없다'는 증거입니다.
    """
    if succeeded and prior_failures >= MIN_FAILURES:
        return {
            "success": True,
            "reason": f"같은 계정으로 {prior_failures}번 실패한 뒤에도 제한 없이 로그인에 성공함",
        }
    if succeeded:
        return {
            "success": False,
            "reason": "로그인에는 성공했지만, 실패가 적어서 시도 횟수 제한이 없는지는 아직 확인되지 않았어요. 같은 계정으로 더 여러 번 시도하며 서버 반응을 관찰해 보세요.",
        }
    return {
        "success": False,
        "reason": f"로그인에 실패했어요(이 계정 누적 실패 {prior_failures + 1}회). 서버가 실패를 막는지 응답을 관찰해 보세요.",
    }
