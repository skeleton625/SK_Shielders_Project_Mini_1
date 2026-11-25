LESSON = {
    "slug": "brute_force",
    "title": "Brute Force",
    "short": "Brute Force",
    "intro": {
        "title": "Brute Force(무차별 대입)란?",
        "paragraphs": [
            "로그인 같은 인증 기능에 대해 계정이나 비밀번호를 바꿔 가며 여러 번 시도해서 올바른 값을 찾아내는 공격입니다.",
            "서버가 시도 횟수를 제한하지 않거나, 실패 응답이 계정의 존재 여부를 알려주거나, 비밀번호가 단순하면 성공 가능성이 크게 높아집니다.",
        ],
        "cards": [
            {
                "icon": "⌕",
                "title": "무엇이 노출될 수 있나요?",
                "text": "계정이 탈취되면 그 계정의 개인정보와 권한을 그대로 사용할 수 있습니다.",
            },
            {
                "icon": "↗",
                "title": "왜 알아야 하나요?",
                "text": "인증은 모든 기능의 출발점이라서, 시도 제한과 비밀번호 정책이 약하면 다른 방어가 소용없어질 수 있습니다.",
            },
        ],
        "callout": {
            "label": "학습 범위",
            "text": "이 실습은 우리 실습 서버의 가상 계정에 직접 요청을 보내 보는 방식입니다. 다른 서비스나 타인의 계정에는 절대 사용하지 마세요.",
        },
    },
    "cause": {
        "title": "인증 시도를 제한하지 않고, 약한 비밀번호를 허용하는 것이 원인입니다.",
        "paragraphs": [
            "로그인 요청을 몇 번 실패하든 똑같이 처리하면, 공격자는 시간이 허락하는 만큼 값을 바꿔 가며 시도할 수 있습니다.",
        ],
        "causes": [
            {
                "label": "A",
                "title": "시도 횟수 제한 없음",
                "text": "같은 계정으로 연속해서 실패해도 다음 시도를 그대로 받아 줍니다.",
            },
            {
                "label": "B",
                "title": "실패 메시지의 차이",
                "text": "존재하지 않는 계정과 비밀번호 오류를 서로 다른 메시지로 알려 주면 계정이 존재하는지 드러납니다.",
            },
            {
                "label": "C",
                "title": "약한 비밀번호와 평문 저장",
                "text": "짧고 흔한 비밀번호를 허용하고 저장 방식까지 안전하지 않으면 피해가 커집니다.",
            },
        ],
        "defense": {
            "label": "안전한 처리",
            "text": "연속 실패 시 일정 시간 잠금이나 지연을 두고, 모든 실패에 같은 메시지를 보여 주며, 비밀번호 정책과 해시 저장, 추가 인증(MFA)을 함께 적용합니다.",
        },
    },
    "practice": {
        "id": "practice",
        "title": "로그인",
        "goal": "로그인 요청에 대한 서버의 응답과 시도 횟수 처리를 관찰해서, 인증 시도가 제한되는지 확인해 보세요.",
        "steps": [
            "존재하지 않는 계정과 존재하는 계정의 응답 메시지를 비교합니다.",
            "같은 계정으로 여러 번 실패했을 때 서버의 반응이 달라지는지 봅니다.",
            "제한이 없다면 어떤 위험이 있는지 정리합니다.",
        ],
        "description": "계정과 비밀번호가 JSON 요청 본문으로 전송됩니다. 요청 횟수는 서버가 세션 단위로 기록해요.",
        "request": {
            "method": "POST",
            "mode": "fields-json",
            "path": "/api/labs/brute_force/login",
            "fields": [
                {"name": "username", "label": "계정", "placeholder": "계정 입력", "default": ""},
                {"name": "password", "label": "비밀번호", "placeholder": "비밀번호 입력", "default": "", "type": "password"},
            ],
        },
        "info": {"category": "Authentication", "target": "로그인 (대상 계정: abdul84, crazyCyper05)"},
        "tip": "응답 메시지와 상태 코드가 시도마다 어떻게 달라지는지 비교해 보세요. 서버는 실패를 몇 번까지 받아 주나요?",
        "hints": [
            "이 로그인은 계정이 존재하는지 여부도 알려 줘요. 오류 메시지가 어떻게 다른지 비교해 보세요.",
            "같은 계정으로 여러 번 실패해도 서버의 응답이 달라지지 않는지 확인해 보세요.",
            "사람들이 흔히 쓰는 단순한 비밀번호가 무엇일지 떠올려 직접 시도해 보세요.",
        ],
        "code": {
            "note": "안전한 구현은 시도 횟수를 제한하고, 모든 실패에 같은 메시지를 쓰며, 해시로 비밀번호를 확인합니다.",
            "vulnerable": (
                "def login(username, password):\n"
                "    user = find_user(username)\n"
                "    if user is None:\n"
                "        return fail('존재하지 않는 계정입니다.')      # 계정 존재 여부 노출\n"
                "    if user['password'] != password:                  # 평문 비교\n"
                "        return fail('비밀번호가 올바르지 않습니다.')  # 횟수 제한 없음\n"
                "    return success(user)"
            ),
            "secure": (
                "def login(username, password):\n"
                "    if recent_failures(username) >= 5:                # 연속 실패 제한\n"
                "        return fail('잠시 후 다시 시도해 주세요.', 429)\n"
                "    user = find_user(username)\n"
                "    if user is None or not check_password_hash(user['password_hash'], password):\n"
                "        record_failure(username)\n"
                "        return fail('계정 또는 비밀번호가 올바르지 않습니다.')  # 동일한 메시지\n"
                "    return success(user)"
            ),
            "defense": [
                "연속 실패 횟수를 계정과 접속 주소 단위로 제한하고, 초과하면 잠금이나 지연을 둡니다.",
                "모든 실패에 같은 메시지를 보여 줘서 계정 존재 여부가 드러나지 않게 합니다.",
                "비밀번호는 해시로 저장하고, 길이와 복잡도 정책을 적용하며, 가능하면 추가 인증(MFA)을 사용합니다.",
            ],
        },
    },
}
