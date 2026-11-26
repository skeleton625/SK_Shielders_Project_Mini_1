"""의도적으로 취약한 ARP 처리 (ARP Spoofing 실습 전용).

이 파일에는 '취약한 동작'만 둔다. 요청 처리, 힌트, 성공 판정은 다른 파일에서 처리한다.
취약점: ARP에는 인증이 없어, 묻지도 않은 ARP 응답(gratuitous reply)이라도 받으면
호스트가 그대로 믿고 자기 ARP 캐시를 덮어쓴다.
"""


def apply_arp_reply(arp_tables, reply):
    # [snippet-start]
    # 취약: "이 IP는 이 MAC이다" 라는 ARP 응답을 출처 확인 없이 그대로 받아들여 캐시를 덮어쓴다.
    # 공격자가 보낸 가짜 응답이어도 동일하게 처리되므로, 피해자·서버의 캐시가 공격자 MAC으로 오염된다.
    target = reply["target"]
    arp_tables[target][reply["claim_ip"]] = reply["claim_mac"]
    accepted = True
    # [snippet-end]
    return {"accepted": accepted, "reason": "ARP 응답을 검증 없이 받아들여 캐시를 갱신했습니다."}
