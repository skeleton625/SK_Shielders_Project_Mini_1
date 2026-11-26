"""가상 LAN 위에서 ARP 포이즈닝과 트래픽 흐름을 계산한다 (실제 네트워크 없음).

프런트엔드가 보낸 '보낸 ARP 응답 목록'과 '피해자가 보내는 메시지'를 받아,
오염된 ARP 캐시에 따라 프레임이 어느 MAC으로 가는지 hop 단위로 계산하고,
공격자가 중간에서 프레임을 가로채거나 변조하는 과정을 재현한다.

그룹웨어 서버는 LAN 밖에 있으므로 피해자는 서버로 가는 패킷을 '게이트웨이 IP'의 MAC으로 보낸다.
게이트웨이도 서버의 응답을 피해자에게 돌려줄 때 '피해자 IP'의 MAC을 ARP 캐시에서 찾는다.
"""
from lessons.arp_spoofing import network as net

MAX_REPLIES = 12
MAX_FIELD_LENGTH = 80

# 피해자가 외부 그룹웨어 서버로 보내는 가상 요청 (전자결재 이체)
BASE_MESSAGE = {
    "method": "POST",
    "path": "/api/payment/transfer",
    "host": net.EXTERNAL_SERVER["host"],
    "cookie": "SESSION=9f14c0b2e7a84d13",
    "fields": {
        "from_account": "110-402-553101 (운영비 계정)",
        "to_account": "352-900-117742 (협력사 A)",
        "amount": "1,200,000",
        "memo": "11월 외주 대금",
    },
}
# 가로챈 요청에서 공격자가 바꿀 수 있는 값: 본문 필드 전체와 요청 줄·헤더
TAMPERABLE = ("from_account", "to_account", "amount", "memo")
TAMPERABLE_HEADERS = ("method", "path", "host", "cookie")
MAX_HEADER_LENGTH = 200


def poisoned_tables(replies, apply_arp_reply):
    """베이스라인 ARP 캐시에 보낸 ARP 응답들을 차례로 적용한 결과와, 각 응답의 처리 로그."""
    tables = net.baseline_tables()
    log = []
    for reply in replies:
        outcome = apply_arp_reply(tables, reply)
        log.append({**reply, **outcome})
    return tables, log


def mitm_status(tables):
    """공격자가 피해자와 게이트웨이 사이의 양방향 중간자(MITM)가 되었는지 확인한다."""
    attacker_mac = net.HOSTS[net.ATTACKER]["mac"]
    outbound = tables[net.VICTIM].get(net.HOSTS[net.GATEWAY]["ip"]) == attacker_mac
    inbound = tables[net.GATEWAY].get(net.HOSTS[net.VICTIM]["ip"]) == attacker_mac
    return {"victim_to_gateway": outbound, "gateway_to_victim": inbound, "full": outbound and inbound}


def _next_hop_is_attacker(tables, src, next_hop_ip):
    """src 호스트가 next_hop_ip 로 프레임을 보낼 때, ARP 캐시가 공격자 MAC을 가리키는지."""
    return tables[src].get(next_hop_ip) == net.HOSTS[net.ATTACKER]["mac"]


def simulate_traffic(tables, message, tamper, forwarding):
    """피해자 → 외부 서버 요청과 응답을, 오염된 ARP 캐시에 따라 hop 단위로 재현한다."""
    victim, gateway, attacker = net.HOSTS[net.VICTIM], net.HOSTS[net.GATEWAY], net.HOSTS[net.ATTACKER]
    server = net.EXTERNAL_SERVER
    hops = []

    # 1) 피해자는 서버 IP가 LAN 밖이므로, 게이트웨이 IP의 MAC(ARP 캐시)으로 프레임을 보낸다.
    intercepted_req = _next_hop_is_attacker(tables, net.VICTIM, gateway["ip"])
    delivered_fields = dict(message["fields"])
    delivered_headers = {key: message[key] for key in TAMPERABLE_HEADERS}
    tampered_keys = []

    if intercepted_req:
        hops.append({"from": victim["label"], "to": f"공격자 ({attacker['mac']})", "note": "피해자는 게이트웨이로 보낸다고 믿지만, 오염된 ARP 캐시 때문에 프레임이 공격자 MAC으로 전달됩니다.", "intercepted": True})
        if tamper:
            for key in TAMPERABLE_HEADERS:
                value = tamper.get(key)
                if isinstance(value, str) and value.strip() and value.strip() != delivered_headers[key]:
                    delivered_headers[key] = value.strip()[:MAX_HEADER_LENGTH]
                    tampered_keys.append(key)
            for key in TAMPERABLE:
                value = tamper.get(key)
                if isinstance(value, str) and value.strip() and value.strip() != delivered_fields.get(key):
                    delivered_fields[key] = value.strip()[:MAX_FIELD_LENGTH]
                    tampered_keys.append(key)
        if forwarding:
            hops.append({"from": attacker["label"], "to": f"게이트웨이 ({gateway['mac']})", "note": "공격자가 (필요하면 변조한 뒤) 진짜 게이트웨이로 프레임을 넘깁니다. 통신이 끊기지 않아 피해자는 눈치채지 못합니다.", "intercepted": False})
            reached_gateway = True
        else:
            hops.append({"from": attacker["label"], "to": "(차단)", "note": "공격자가 프레임을 넘기지 않아 피해자의 통신이 끊깁니다(서비스 거부). 포워딩을 켜면 은밀한 중간자 가로채기가 됩니다.", "intercepted": False})
            reached_gateway = False
    else:
        hops.append({"from": victim["label"], "to": f"게이트웨이 ({gateway['mac']})", "note": "ARP 캐시가 진짜 게이트웨이 MAC을 가리켜 프레임이 게이트웨이로 바로 전달됩니다.", "intercepted": False})
        reached_gateway = True

    if reached_gateway:
        hops.append({"from": gateway["label"], "to": f"{server['label']} ({server['ip']})", "note": "게이트웨이가 패킷을 LAN 밖의 그룹웨어 서버로 라우팅합니다.", "intercepted": False})

    server_received = {**message, **delivered_headers, "fields": delivered_fields} if reached_gateway else None
    server_response = None
    response_hops = []
    if reached_gateway:
        amount = delivered_fields.get("amount", "?")
        to_account = delivered_fields.get("to_account", "?")
        server_response = {"status": "200 OK", "body": f"이체 완료: {amount}원을 {to_account}(으)로 송금했습니다."}

        # 2) 서버 응답은 게이트웨이로 돌아오고, 게이트웨이는 피해자 IP의 MAC(ARP 캐시)으로 프레임을 보낸다.
        response_hops.append({"from": server["label"], "to": f"게이트웨이 ({gateway['mac']})", "note": "서버의 응답이 인터넷을 거쳐 사내 게이트웨이로 돌아옵니다.", "intercepted": False})
        if _next_hop_is_attacker(tables, net.GATEWAY, victim["ip"]):
            response_hops.append({"from": gateway["label"], "to": f"공격자 ({attacker['mac']})", "note": "게이트웨이의 ARP 캐시도 오염되어 있어, 피해자에게 갈 응답이 공격자 MAC으로 먼저 전달됩니다.", "intercepted": True})
            if forwarding:
                response_hops.append({"from": attacker["label"], "to": f"피해자 ({victim['mac']})", "note": "공격자가 응답을 읽은 뒤 피해자에게 넘깁니다. 공격자는 요청과 응답을 모두 들여다봅니다.", "intercepted": False})
        else:
            response_hops.append({"from": gateway["label"], "to": f"피해자 ({victim['mac']})", "note": "게이트웨이의 ARP 캐시는 정상이라 응답은 피해자에게 바로 전달됩니다. 공격자는 응답을 보지 못합니다.", "intercepted": False})

    return {
        "original": message,
        "request_hops": hops,
        "server_received": server_received,
        "server_response": server_response,
        "response_hops": response_hops,
        "tampered_keys": tampered_keys,
        "captured": intercepted_req,
    }
