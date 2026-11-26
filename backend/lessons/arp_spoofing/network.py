"""가상 LAN의 구성과 ARP 캐시 모델 (ARP Spoofing 실습 전용).

실제 네트워크 인터페이스나 ARP 패킷을 다루지 않는다. 같은 LAN에 있는 세 호스트(피해자, 게이트웨이, 공격자)와
그들의 ARP 캐시를 파이썬 자료구조로만 표현하고, 문자열로 들어온 '가짜 ARP 응답'을
규칙대로 적용해 캐시가 어떻게 오염되는지 계산한다.
그룹웨어 서버는 LAN 밖(인터넷)에 있어, 피해자의 요청은 항상 게이트웨이를 거쳐 나간다.
"""

# 같은 스위치에 연결된 가상 LAN (192.168.10.0/24)
HOSTS = {
    "victim": {"label": "피해자 PC (김대리)", "ip": "192.168.10.23", "mac": "1a:2b:3c:00:00:23", "role": "사내 직원 노트북"},
    "gateway": {"label": "게이트웨이 (라우터)", "ip": "192.168.10.1", "mac": "1a:2b:3c:00:00:01", "role": "LAN 밖으로 나가는 모든 트래픽이 지나는 기본 게이트웨이"},
    "attacker": {"label": "공격자 (나)", "ip": "192.168.10.66", "mac": "1a:2b:3c:66:66:66", "role": "같은 LAN에 침투한 공격자 PC"},
}

# LAN 밖의 외부 서버. ARP 대상이 아니며, 게이트웨이를 통해서만 닿는다.
EXTERNAL_SERVER = {"label": "그룹웨어 서버 (외부)", "host": "groupware.example.com", "ip": "203.0.113.10"}

VICTIM = "victim"
GATEWAY = "gateway"
ATTACKER = "attacker"


def ip_to_name(ip):
    for name, data in HOSTS.items():
        if data["ip"] == ip:
            return name
    return None


def true_mac(ip):
    name = ip_to_name(ip)
    return HOSTS[name]["mac"] if name else None


def baseline_tables():
    """포이즈닝 전, 정상적으로 학습된 ARP 캐시. 피해자와 게이트웨이는 서로의 MAC을 안다."""
    return {
        VICTIM: {HOSTS[GATEWAY]["ip"]: HOSTS[GATEWAY]["mac"]},
        GATEWAY: {HOSTS[VICTIM]["ip"]: HOSTS[VICTIM]["mac"]},
        ATTACKER: {HOSTS[VICTIM]["ip"]: HOSTS[VICTIM]["mac"], HOSTS[GATEWAY]["ip"]: HOSTS[GATEWAY]["mac"]},
    }
