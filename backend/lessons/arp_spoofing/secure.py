"""같은 기능의 안전한 구현: 스위치의 Dynamic ARP Inspection(DAI)으로 거짓 ARP 응답을 버린다.

DHCP 스누핑으로 만든 'IP-MAC-포트' 신뢰 바인딩 표와 어긋나는 ARP 응답은 스위치가 폐기한다.
"""
from lessons.arp_spoofing.network import true_mac


def apply_arp_reply(arp_tables, reply):
    # [snippet-start]
    # 안전: 신뢰 바인딩(DHCP 스누핑 표)과 ARP 응답의 IP-MAC이 일치할 때만 통과시킨다.
    # 공격자가 "서버 IP = 공격자 MAC" 이라고 주장해도 바인딩과 달라 스위치가 패킷을 버린다.
    bound_mac = true_mac(reply["claim_ip"])
    accepted = bound_mac is not None and reply["claim_mac"] == bound_mac
    if accepted:
        arp_tables[reply["target"]][reply["claim_ip"]] = reply["claim_mac"]
    # [snippet-end]
    reason = (
        "신뢰 바인딩과 일치해 정상 ARP 응답으로 통과시켰습니다."
        if accepted
        else "DHCP 스누핑 신뢰 바인딩과 IP-MAC이 달라 스위치가 ARP 응답을 폐기했습니다(DAI)."
    )
    return {"accepted": accepted, "reason": reason}
