"""성공 판정: 공격자가 피해자와 게이트웨이 사이의 양방향 중간자(MITM)가 되었는지로 판단한다.

입력한 ARP 응답의 모양이 아니라, 오염된 ARP 캐시가 실제로 양쪽 트래픽을 공격자에게
보내도록 바뀌었는지를 근거로 한다. 안전한 LAN(DAI)에서는 같은 응답도 폐기되어 성공하지 않는다.
"""


def evaluate(status, traffic):
    if status["full"]:
        reason = (
            "피해자의 ARP 캐시에는 '게이트웨이 IP → 공격자 MAC', 게이트웨이의 ARP 캐시에는 '피해자 IP → 공격자 MAC' 이 들어갔습니다. "
            "이제 피해자가 외부로 보내는 요청과 외부에서 돌아오는 응답이 모두 공격자를 거치므로, 공격자는 트래픽을 읽고 변조할 수 있습니다."
        )
        result = {"success": True, "status": status, "reason": reason}
        if traffic and traffic.get("tampered_keys"):
            result["reason"] += " 이번에는 가로챈 요청의 일부 필드까지 변조해 서버로 넘겼습니다."
        result["simulated_impact"] = (
            "ARP 스푸핑으로 게이트웨이와 피해자 사이에 끼어들면, 공격자는 피해자가 인터넷으로 주고받는 통신을 사실상 모두 장악합니다. "
            "HTTP·FTP·텔넷처럼 평문으로 오가는 로그인 정보와 세션 쿠키를 그대로 수집하고, "
            "이번 실습처럼 이체 요청의 수취 계좌와 금액을 바꿔치기하거나 응답을 조작할 수 있습니다. "
            "HTTPS 구간이라도 sslstrip으로 암호화를 벗기거나 DNS 응답을 위조해 가짜 사이트로 유도할 수 있고, "
            "수집한 자격 증명으로 내부망을 더 깊이 침투(lateral movement)하는 발판이 됩니다. "
            "통신을 끊지 않고 중계하므로 피해자는 이상을 느끼지 못한 채 공격이 지속됩니다."
        )
        return result

    if status["victim_to_gateway"] or status["gateway_to_victim"]:
        missing = "게이트웨이 → 피해자" if status["victim_to_gateway"] else "피해자 → 게이트웨이"
        return {
            "success": False,
            "status": status,
            "reason": f"한 방향만 오염되었습니다. 요청과 응답을 모두 가로채려면 {missing} 방향도 포이즈닝해야 합니다. 피해자와 게이트웨이의 ARP 캐시를 모두 공격자 MAC으로 바꿔 보세요.",
        }

    return {
        "success": False,
        "status": status,
        "reason": "아직 어떤 호스트의 ARP 캐시도 공격자 MAC을 가리키지 않습니다. 피해자에게는 '게이트웨이 IP가 공격자 MAC', 게이트웨이에게는 '피해자 IP가 공격자 MAC' 이라고 주장하는 가짜 ARP 응답을 보내 보세요.",
    }
