<script setup>
import { computed, onMounted, ref } from 'vue'
import '../sqli/sqli.css'
import '../lab-common.css'
import './arp-spoofing.css'

const API = '/api/lessons/arp_spoofing'
const NL = String.fromCharCode(10)

const activeSection = ref('intro')
const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' },
]

// ── 가상 LAN 정보 (서버가 /state 로 돌려주는 값으로 채운다) ──────────────────
const hosts = ref(null)
const externalServer = ref(null)
const baseTables = ref(null)
const baseMessage = ref(null)
const tamperable = ref([])

// 공격자가 보낸 ARP 응답 목록 (누적)
const replies = ref([])
const forwarding = ref(true)

// ARP 응답 만들기 폼
const replyTarget = ref('victim')
const replyClaimIp = ref('')
const attackerMac = computed(() => hosts.value?.attacker.mac || '1a:2b:3c:66:66:66')
const replyClaimMac = ref('')

const targetOptions = computed(() => {
  if (!hosts.value) return []
  return [
    { id: 'victim', label: hosts.value.victim.label, hint: '피해자에게 "게이트웨이 IP는 공격자 MAC" 이라고 주장합니다.' },
    { id: 'gateway', label: hosts.value.gateway.label, hint: '게이트웨이에게 "피해자 IP는 공격자 MAC" 이라고 주장합니다.' },
  ]
})
// 대상에게 거짓으로 알려 줄 IP 후보: "상대 호스트의 IP" 를 공격자 MAC 으로 속이는 것이 핵심
const ipOptions = computed(() => {
  if (!hosts.value) return []
  return [
    { ip: hosts.value.gateway.ip, label: `${hosts.value.gateway.ip} (게이트웨이)` },
    { ip: hosts.value.victim.ip, label: `${hosts.value.victim.ip} (피해자)` },
    { ip: hosts.value.attacker.ip, label: `${hosts.value.attacker.ip} (공격자 자신)` },
  ]
})

function resetForm() {
  if (!hosts.value) return
  replyTarget.value = 'victim'
  replyClaimIp.value = hosts.value.gateway.ip
  replyClaimMac.value = hosts.value.attacker.mac
}

// ── 실행 상태 ────────────────────────────────────────────────────────────
const loading = ref(false)
const error = ref('')
const result = ref(null)
const secureResult = ref(null)
const view = ref('vulnerable')
const progress = ref(null)

// 트래픽 변조 입력
const tamper = ref({})

const liveTables = computed(() => result.value?.data.network.tables || baseTables.value)
const status = computed(() => result.value?.data.status || { victim_to_gateway: false, gateway_to_victim: false, full: false })
const shown = computed(() => (view.value === 'secure' && secureResult.value ? secureResult.value : result.value))
const traffic = computed(() => shown.value?.data.traffic || null)

async function readJson(response) {
  try { return await response.json() } catch { return null }
}

async function post(path, payload, trackProgress = true) {
  const response = await fetch(`${API}/${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  const body = await readJson(response)
  if (!body) throw new Error('서버 응답을 해석하지 못했습니다.')
  if (trackProgress && body.progress) progress.value = body.progress
  if (!body.ok) throw new Error(body.error?.message || '요청을 처리하지 못했습니다.')
  return body
}

async function run(payload) {
  loading.value = true
  error.value = ''
  try {
    const vulnerable = await post('attack', payload)
    const secure = await post('secure/attack', payload, false)
    result.value = vulnerable
    secureResult.value = secure
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function sendReply() {
  const reply = { target: replyTarget.value, claim_ip: replyClaimIp.value, claim_mac: replyClaimMac.value }
  replies.value = [...replies.value, reply]
  run({ replies: replies.value, forwarding: forwarding.value })
}

function removeReply(index) {
  replies.value = replies.value.filter((_, i) => i !== index)
  if (replies.value.length) run({ replies: replies.value, forwarding: forwarding.value })
  else { result.value = null; secureResult.value = null }
}

function resetAttack() {
  replies.value = []
  result.value = null
  secureResult.value = null
  tamper.value = {}
  error.value = ''
}

function sendTraffic() {
  run({ replies: replies.value, forwarding: forwarding.value, send_traffic: true, tamper: tamper.value })
}

function hostLabel(name) { return hosts.value ? hosts.value[name].label : name }
function macOf(name) { return hosts.value ? hosts.value[name].mac : '' }
function isAttackerMac(mac) { return mac === attackerMac.value }
function fieldLabel(key) {
  return { from_account: '출금 계좌', to_account: '수취 계좌', amount: '이체 금액', memo: '메모' }[key] || key
}

async function loadState() {
  try {
    const body = await readJson(await fetch(`${API}/state`))
    if (body?.ok) {
      hosts.value = body.data.network.hosts
      baseTables.value = body.data.network.tables
      externalServer.value = body.data.external_server
      baseMessage.value = body.data.base_message
      tamperable.value = body.data.tamperable
      if (body.progress) progress.value = body.progress
      resetForm()
    }
  } catch {
    error.value = '가상 LAN 정보를 불러오지 못했습니다. 백엔드 연결을 확인해 주세요.'
  }
}

onMounted(loadState)
</script>

<template>
  <div class="content lab-content lab-page arp-page">
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> ARP SPOOFING</div><h1>ARP Spoofing</h1><p>같은 LAN에서 ARP의 인증 부재를 악용해 피해자와 게이트웨이 사이의 중간자가 되어 트래픽을 가로채는 과정을 확인합니다.</p></div></div>
    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button v-for="item in sections" :key="item.id" class="lesson-tab" :class="{ selected: activeSection === item.id }" @click="activeSection = item.id">
        <span>{{ item.number }}</span>{{ item.label }}
      </button>
    </nav>

    <!-- ── 01 취약점 소개 ─────────────────────────────────────────────── -->
    <section v-if="activeSection === 'intro'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">01 · OVERVIEW</div>
        <h2>ARP Spoofing이란?</h2>
        <p>ARP Spoofing(ARP 캐시 포이즈닝)은 같은 LAN에 있는 공격자가 거짓 ARP 응답을 보내 다른 호스트의 ARP 캐시를 오염시키고, 피해자와 게이트웨이 사이의 트래픽을 자신에게 끌어와 가로채는 중간자(MITM) 공격입니다.</p>
        <p>
          같은 네트워크에서 두 장치가 통신하려면 IP 주소뿐 아니라 실제 하드웨어 주소인 <b>MAC 주소</b>가 필요합니다.
          이때 "이 IP를 쓰는 장치의 MAC이 무엇인지" 묻고 답하는 프로토콜이 <code>ARP</code>입니다.
          누군가 <code>ARP 요청</code>을 브로드캐스트하면 해당 IP의 주인이 <code>ARP 응답</code>으로 자신의 MAC을 알려 주고, 각 호스트는 그 결과를 <b>ARP 캐시</b>에 저장해 재사용합니다.
        </p>
        <p>
          문제는 ARP에 <b>응답의 출처를 확인하는 수단이 전혀 없다</b>는 점입니다.
          호스트는 자신이 묻지 않았더라도 도착한 ARP 응답(gratuitous ARP)을 그대로 믿고 캐시를 덮어씁니다.
          그래서 공격자가 피해자에게 "<code>게이트웨이 IP는 내 MAC이다</code>", 게이트웨이에게 "<code>피해자 IP는 내 MAC이다</code>"라고 거짓 응답을 보내면,
          두 호스트는 서로에게 보낼 프레임을 모두 공격자에게 보냅니다. 공격자가 받은 프레임을 조용히 되전달하면 통신은 끊기지 않고, 피해자는 이상을 느끼지 못한 채 모든 트래픽이 공격자를 거칩니다.
        </p>
        <p>
          이때 공격자는 <b>자기 MAC 주소를 바꾸지 않습니다</b>. 바뀌는 것은 피해자 캐시에 적힌 "<code>게이트웨이 IP → MAC</code>" 짝입니다.
          LAN 밖의 서버로 가는 패킷은 언제나 게이트웨이를 거치므로, 게이트웨이 항목 하나만 속여도 피해자의 인터넷 통신 전체가 공격자에게 옵니다.
          참고로 공격자가 자기 MAC 자체를 게이트웨이와 똑같이 바꾸는 것은 MAC Spoofing이라는 다른 기법으로, 같은 MAC이 두 포트에 나타나 스위치가 혼란을 일으키므로 안정적인 중간자 공격이 되지 않습니다.
        </p>
        <p>
          이 위치를 차지하면 공격자는 단순히 엿보는 것을 넘어, 평문 트래픽을 <b>읽고(스니핑) 바꿀(변조)</b> 수 있습니다.
          세션 쿠키·로그인 정보 수집, 요청·응답 조작, DNS 응답 위조, HTTPS 다운그레이드(sslstrip) 같은 후속 공격의 발판이 됩니다.
          ARP는 L2(링크 계층) 프로토콜이라 라우터를 넘지 못하므로, 공격자가 <b>피해자와 같은 브로드캐스트 도메인(같은 LAN/VLAN)</b>에 있어야 한다는 전제가 있지만, 공용 와이파이·사내망·데이터센터 내부처럼 그 전제가 성립하는 환경은 흔합니다.
        </p>
      </article>

      <div class="reading-cards">
        <article class="panel reading-card">
          <span class="reading-card-icon">⚠</span>
          <h3>왜 위험한가요?</h3>
          <p>
            <b>트래픽 도청(스니핑):</b> HTTP·FTP·텔넷·SMTP 등 평문 프로토콜의 로그인 정보, 세션 쿠키, 내부 문서가 공격자에게 그대로 수집됩니다.<br />
            <b>실시간 변조:</b> 중간에서 요청·응답을 바꿀 수 있어, 이체 금액·수취 계좌 교체, 다운로드 파일에 악성코드 삽입, 응답 페이지 변조가 가능합니다.<br />
            <b>세션 탈취·우회:</b> 가로챈 세션 토큰으로 피해자 계정에 접근하고, CSRF 토큰까지 읽어 보호 장치를 우회합니다.<br />
            <b>HTTPS 무력화로 확장:</b> sslstrip으로 암호화를 벗기거나 가짜 인증서·DNS 스푸핑과 결합해 암호화 구간까지 노린 피싱으로 이어집니다.<br />
            <b>서비스 거부·내부 침투:</b> 프레임을 전달하지 않으면 통신이 끊기고(DoS), 수집한 자격 증명은 내부망을 더 깊이 침투(lateral movement)하는 발판이 됩니다.<br />
            <b>은밀함:</b> 통신을 정상적으로 중계하므로 사용자는 눈치채기 어렵고, 평범한 ARP 트래픽에 섞여 탐지가 까다롭습니다.
          </p>
        </article>
        <article class="panel reading-card">
          <span class="reading-card-icon">⌕</span>
          <h3>실제 사례</h3>
          <p>
            <b>Ettercap · Cain &amp; Abel · bettercap:</b> ARP 포이즈닝 기반 MITM을 손쉽게 수행하는 대표 도구들로, 네트워크 보안 교육과 모의해킹에서 오랫동안 표준처럼 쓰여 왔습니다.<br />
            <b>sslstrip (2009):</b> Moxie Marlinspike가 Black Hat에서 공개한 기법으로, MITM 위치에서 HTTPS를 HTTP로 다운그레이드해 암호화 구간의 자격 증명을 탈취할 수 있음을 보였습니다.<br />
            <b>공용 와이파이 중간자:</b> 카페·공항 등 공유 네트워크에서 ARP 스푸핑으로 같은 망 사용자의 평문 트래픽과 세션을 가로채는 공격이 꾸준히 보고됩니다.<br />
            <b>내부망 측면 이동:</b> 침해된 사내 단말이 ARP 스푸핑으로 관리자·서버 트래픽을 가로채 자격 증명을 모으고 권한을 확대하는 방식은 APT 공격의 흔한 중간 단계입니다.<br />
            <b>표준의 한계:</b> ARP(RFC 826)는 인증을 전제하지 않도록 설계되어, 이 약점은 스위치의 DAI·정적 ARP·암호화 같은 추가 방어로만 보완할 수 있습니다.
          </p>
        </article>
      </div>
    </section>

    <!-- ── 02 발생 원인 ──────────────────────────────────────────────── -->
    <section v-else-if="activeSection === 'cause'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">02 · ROOT CAUSE</div>
        <h2>ARP 응답의 진위를 검증하지 않고 그대로 믿는 것이 원인입니다.</h2>
        <p>ARP는 신뢰할 수 있는 폐쇄 네트워크를 가정하고 1982년에 설계되어, 응답에 누가 보냈는지 증명하는 정보가 없습니다. 호스트는 도착한 ARP 응답을 검증 없이 받아들여 캐시를 갱신합니다.</p>
        <p>
          특히 호스트는 자신이 ARP 요청을 보낸 적이 없어도 날아온 ARP 응답(gratuitous ARP)을 수용합니다.
          그래서 공격자는 피해자의 질문을 기다릴 필요 없이, 원하는 때에 거짓 "IP→MAC" 매핑을 밀어 넣어 캐시를 덮어쓸 수 있습니다.
          캐시에는 타임아웃이 있지만, 공격자가 주기적으로 거짓 응답을 반복해 보내면 오염 상태가 계속 유지됩니다.
        </p>
        <p>
          여기에 스위치가 ARP를 검사하지 않고(동적 ARP 검사 DAI 미적용), 민감한 통신이 평문으로 오가며, 중요한 세그먼트가 분리되어 있지 않으면 피해가 커집니다.
          한 대의 감염 단말만으로 같은 LAN 전체의 통신을 좌우할 수 있게 됩니다.
        </p>
      </article>

      <article class="panel cause-panel">
        <div class="arp-block-title"><span>CAUSE</span><h3>주요 발생 원인</h3></div>
        <div class="cause-row"><span class="cause-number">A</span><div><h3>인증 없는 ARP</h3><p>ARP 응답에는 서명·출처 확인 수단이 없어, 누가 보냈는지와 무관하게 "이 IP는 이 MAC" 이라는 주장을 그대로 신뢰합니다.</p><code>who-has 192.168.10.1 → is-at 1a:2b:3c:66:66:66 (검증 없이 수용)</code></div></div>
        <div class="cause-row"><span class="cause-number">B</span><div><h3>묻지 않은 응답(gratuitous ARP) 수용</h3><p>호스트는 요청하지 않은 ARP 응답도 받아들여 캐시를 갱신합니다. 공격자는 아무 때나 거짓 매핑을 밀어 넣을 수 있습니다.</p><code>arp -s 없이도 캐시가 공격자 MAC으로 덮어써짐</code></div></div>
        <div class="cause-row"><span class="cause-number">C</span><div><h3>스위치의 ARP 미검사 (DAI 미적용)</h3><p>스위치가 DHCP 스누핑·동적 ARP 검사(DAI)를 적용하지 않으면, 바인딩과 어긋나는 거짓 ARP도 그대로 포워딩됩니다.</p><code>no ip arp inspection · 포트 보안 미설정</code></div></div>
        <div class="cause-row"><span class="cause-number">D</span><div><h3>평문 통신과 평면 네트워크</h3><p>트래픽이 암호화·무결성 보호 없이 오가고 중요한 호스트가 같은 브로드캐스트 도메인에 섞여 있으면, 중간자 위치 하나로 전체가 노출됩니다.</p></div></div>
      </article>

      <article class="panel flow-panel">
        <div class="arp-block-title"><span>ATTACK</span><h3>공격 방법 (양방향 ARP 포이즈닝 MITM)</h3></div>
        <div class="flow-step"><span>1</span><div><b>같은 LAN에 자리 잡기</b><p>공격자는 피해자와 같은 브로드캐스트 도메인(같은 스위치/VLAN, 공용 와이파이 등)에 접속하고, ARP 스캔으로 피해자와 게이트웨이의 IP·MAC을 파악합니다.</p><code>arp-scan --localnet</code></div><i>↓</i></div>
        <div class="flow-step"><span>2</span><div><b>피해자 캐시 오염</b><p>피해자에게 "게이트웨이 IP는 공격자 MAC 이다" 라는 거짓 ARP 응답을 보내, 피해자가 외부로 보내는 프레임이 게이트웨이 대신 공격자에게 오도록 만듭니다.</p><code>to 피해자: 192.168.10.1 is-at (공격자 MAC)</code></div><i>↓</i></div>
        <div class="flow-step"><span>3</span><div><b>게이트웨이 캐시 오염 (양방향)</b><p>게이트웨이에게도 "피해자 IP는 공격자 MAC 이다" 라고 보냅니다. 두 방향을 모두 오염시켜야 외부로 나가는 요청과 돌아오는 응답을 함께 가로챌 수 있습니다.</p><code>to 게이트웨이: 192.168.10.23 is-at (공격자 MAC)</code></div><i>↓</i></div>
        <div class="flow-step"><span>4</span><div><b>포워딩으로 은폐</b><p>공격자가 받은 프레임을 진짜 게이트웨이·피해자로 되전달(IP 포워딩)하면 통신이 끊기지 않아 피해자가 눈치채지 못합니다. 전달하지 않으면 통신이 끊겨 서비스 거부가 됩니다.</p><code>echo 1 &gt; /proc/sys/net/ipv4/ip_forward</code></div><i>↓</i></div>
        <div class="flow-step"><span>5</span><div><b>도청·변조 및 확장</b><p>가로챈 평문에서 자격 증명·세션을 수집하고, 요청·응답을 변조하거나 sslstrip·DNS 스푸핑과 결합해 암호화 구간까지 노립니다.</p><code>이체 금액·수취 계좌 교체 · 세션 쿠키 수집 · 응답 변조</code></div></div>
      </article>
    </section>

    <!-- ── 03 실습 ──────────────────────────────────────────────────── -->
    <div v-else class="lab-grid">
      <div class="lab-main">
        <article class="panel objective-panel arp-scenario-panel">
          <div class="panel-title"><span class="panel-icon">✎</span><div><h2>시나리오</h2><p>사내 LAN · 전자결재 가로채기</p></div></div>
          <p class="arp-scenario-text">
            당신은 모의해킹 담당자로, 사내 네트워크 점검 중 직원 대기실의 네트워크 포트에 노트북을 연결해 <b>피해자 PC</b>, 사내 <b>게이트웨이</b>와 같은 LAN에 자리 잡았습니다.
            피해자는 곧 외부 클라우드 그룹웨어(<code>groupware.example.com</code>)에 협력사 대금 <b>이체 결재</b>를 올릴 예정이고, 이 요청은 게이트웨이를 거쳐 평문으로 나갑니다.
            스위치에는 ARP 검사가 꺼져 있습니다. 거짓 ARP 응답으로 피해자와 게이트웨이 사이의 중간자가 되어, 이체 요청을 가로채고 수취 계좌를 바꿔치기할 수 있는지 확인해야 합니다.
          </p>
        </article>
        <article class="panel objective-panel"><div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>양방향 ARP 포이즈닝으로 중간자가 되어 이체 트래픽을 가로채고 변조하세요.</p></div></div><div class="objective-steps"><div><span>01</span><p>LAN 구성과 피해자·게이트웨이의 ARP 캐시를 확인합니다.</p></div><div><span>02</span><p>거짓 ARP 응답을 보내 양쪽 캐시를 공격자 MAC으로 오염시킵니다.</p></div><div><span>03</span><p>피해자의 이체 요청을 가로채 수취 계좌·금액을 바꿔 전달합니다.</p></div></div></article>

        <!-- LAN 구성 -->
        <article v-if="hosts" class="panel exercise-panel">
          <div class="exercise-title"><div><div class="eyebrow muted">LAN · 192.168.10.0/24</div><h2>네트워크 구성</h2></div><span class="method-pill">L2</span></div>
          <p class="exercise-description">같은 스위치에 연결된 세 호스트입니다. 피해자와 게이트웨이는 서로의 MAC을 ARP 캐시에 가지고 있고, 그룹웨어 서버는 게이트웨이 너머 LAN 밖에 있습니다. ARP 응답을 보내면 아래 캐시가 실시간으로 바뀝니다.</p>
          <div class="arp-hosts">
            <div v-for="name in ['victim','gateway','attacker']" :key="name" class="arp-host" :class="name">
              <div class="arp-host-head"><b>{{ hosts[name].label }}</b><span>{{ hosts[name].role }}</span></div>
              <div class="arp-host-addr"><code>IP {{ hosts[name].ip }}</code><code>MAC {{ hosts[name].mac }}</code></div>
              <div v-if="name !== 'attacker'" class="arp-cache">
                <small>ARP 캐시</small>
                <ul>
                  <li v-for="(mac, ip) in (liveTables ? liveTables[name] : {})" :key="ip" :class="{ poisoned: isAttackerMac(mac) }">
                    <span>{{ ip }}</span><span>→</span><code>{{ mac }}</code><em v-if="isAttackerMac(mac)">공격자!</em>
                  </li>
                </ul>
              </div>
              <div v-else class="arp-host-you">← 이 자리에서 공격합니다</div>
            </div>
          </div>
          <div v-if="externalServer" class="arp-external">
            <span class="arp-external-line">게이트웨이 → 인터넷</span>
            <div class="arp-external-box">
              <b>{{ externalServer.label }}</b>
              <code>{{ externalServer.host }} · {{ externalServer.ip }}</code>
              <small>LAN 밖에 있어 ARP 대상이 아닙니다. 피해자의 요청은 항상 게이트웨이를 거쳐 이 서버로 갑니다.</small>
            </div>
          </div>
          <div class="arp-status-row">
            <span class="arp-status-chip" :class="{ on: status.victim_to_gateway }">피해자 → 게이트웨이 {{ status.victim_to_gateway ? '가로챔' : '정상' }}</span>
            <span class="arp-status-chip" :class="{ on: status.gateway_to_victim }">게이트웨이 → 피해자 {{ status.gateway_to_victim ? '가로챔' : '정상' }}</span>
            <span class="arp-status-chip mitm" :class="{ on: status.full }">{{ status.full ? '양방향 MITM 성립' : 'MITM 미성립' }}</span>
          </div>
        </article>

        <!-- ARP 응답 보내기 -->
        <article v-if="hosts" class="panel exercise-panel">
          <div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>가짜 ARP 응답 보내기</h2></div><span class="method-pill">ARP</span></div>
          <p class="exercise-description">누구의 캐시를, 어떤 IP가 어떤 MAC이라고 속일지 정해 ARP 응답을 보냅니다. 대상은 응답을 검증 없이 받아들여 캐시를 덮어씁니다.</p>

          <details class="arp-builder">
            <summary class="arp-builder-head"><b>입력 도우미</b><small>중간자가 되려면 양쪽을 모두 오염시켜야 합니다</small><span class="arp-builder-toggle" aria-hidden="true"></span></summary>
            <ul class="arp-pieces">
              <li><b>피해자</b>에게 → <code>게이트웨이 IP({{ hosts.gateway.ip }})</code> 는 <code>공격자 MAC({{ hosts.attacker.mac }})</code> 이라고 보냅니다. 피해자가 외부로 보내는 요청이 공격자에게 옵니다.</li>
              <li><b>게이트웨이</b>에게 → <code>피해자 IP({{ hosts.victim.ip }})</code> 는 <code>공격자 MAC({{ hosts.attacker.mac }})</code> 이라고 보냅니다. 외부에서 돌아오는 응답이 공격자에게 옵니다.</li>
              <li>공격자는 자기 MAC을 바꾸지 않습니다. 상대의 캐시에 적힌 "IP → MAC" 짝을 내 MAC으로 바꾸는 것입니다.</li>
              <li>한 방향만 보내면 반대쪽 트래픽은 여전히 공격자를 거치지 않습니다.</li>
            </ul>
          </details>

          <form class="arp-form" @submit.prevent="sendReply">
            <div class="arp-field"><span class="arp-field-label">① 대상 (캐시를 속일 호스트)</span>
              <div class="arp-chips" role="radiogroup">
                <button v-for="opt in targetOptions" :key="opt.id" type="button" role="radio" :aria-checked="replyTarget === opt.id" class="arp-chip" :class="{ selected: replyTarget === opt.id }" @click="replyTarget = opt.id">{{ opt.label }}</button>
              </div>
            </div>
            <div class="arp-field"><span class="arp-field-label">② 주장할 IP</span>
              <div class="arp-chips" role="radiogroup">
                <button v-for="opt in ipOptions" :key="opt.ip" type="button" role="radio" :aria-checked="replyClaimIp === opt.ip" class="arp-chip" :class="{ selected: replyClaimIp === opt.ip }" @click="replyClaimIp = opt.ip">{{ opt.label }}</button>
              </div>
            </div>
            <div class="arp-field"><label class="arp-field-label" for="arp-mac">③ 이 IP의 MAC이라고 주장할 값</label>
              <div class="arp-mac-row">
                <input id="arp-mac" v-model="replyClaimMac" class="arp-input" autocomplete="off" spellcheck="false" maxlength="17" />
                <button type="button" class="arp-mini" @click="replyClaimMac = attackerMac">공격자 MAC 넣기</button>
              </div>
            </div>
            <div class="arp-sentence">보낼 ARP 응답: <b>{{ hostLabel(replyTarget) }}</b> 에게 <code>{{ replyClaimIp || '?' }}</code> 는 <code>{{ replyClaimMac || '?' }}</code> 이다
              <span v-if="isAttackerMac(replyClaimMac)" class="arp-sentence-tag">공격자 MAC</span></div>
            <div class="arp-actions">
              <button type="button" class="arp-ghost" @click="resetAttack">전체 초기화</button>
              <button class="run-button" :class="{ busy: loading }" :disabled="loading" :aria-busy="loading">
                <span class="run-label run-idle" :aria-hidden="loading">ARP 응답 보내기 <span class="run-arrow">→</span></span>
                <span class="run-label run-busy" :aria-hidden="!loading">전송 중…</span>
              </button>
            </div>
          </form>

          <div v-if="replies.length" class="arp-sent-list">
            <div class="arp-sent-head"><b>보낸 ARP 응답</b><small>누적 {{ replies.length }}개</small></div>
            <ul>
              <li v-for="(r, i) in replies" :key="i">
                <span>{{ hostLabel(r.target) }} 에게</span><code>{{ r.claim_ip }} → {{ r.claim_mac }}</code>
                <button type="button" class="arp-remove" @click="removeReply(i)" aria-label="이 응답 취소">✕</button>
              </li>
            </ul>
          </div>
        </article>

        <div v-if="error" class="alert error-alert">{{ error }}</div>

        <!-- 결과 / 트래픽 -->
        <article v-if="result" class="panel response-panel" :class="{ refreshing: loading }" :aria-busy="loading">
          <div class="response-heading"><div><div class="eyebrow muted">ARP CACHE</div><h2>포이즈닝 결과</h2></div>
            <span class="response-status" :class="{ 'lab-status-error': !status.full }"><i></i> {{ status.full ? 'MITM 성립' : (status.victim_to_gateway || status.gateway_to_victim ? '부분 오염' : '정상') }}</span>
          </div>

          <div class="arp-view-switch" role="tablist" aria-label="결과를 볼 네트워크 선택">
            <button type="button" role="tab" :aria-selected="view === 'vulnerable'" :class="{ selected: view === 'vulnerable' }" @click="view = 'vulnerable'">취약한 LAN</button>
            <button type="button" role="tab" :aria-selected="view === 'secure'" :class="{ selected: view === 'secure' }" @click="view = 'secure'">DAI 적용 LAN</button>
          </div>

          <div class="arp-block-label">보낸 ARP 응답 처리 결과</div>
          <ul class="arp-reply-log">
            <li v-for="(r, i) in shown.data.network.reply_log" :key="i" :class="r.accepted ? 'ok' : 'blocked'">
              <span class="arp-log-mark">{{ r.accepted ? '✓' : '✗' }}</span>
              <span><b>{{ hostLabel(r.target) }}</b> 에게 <code>{{ r.claim_ip }} → {{ r.claim_mac }}</code><small>{{ r.reason }}</small></span>
            </li>
          </ul>

          <div class="lab-verdict" :class="shown.evaluation.success ? 'lab-verdict-success' : 'lab-verdict-fail'">
            <template v-if="view === 'secure'">
              <b>{{ shown.data.status.full ? 'DAI 적용 LAN에서도 성립' : 'DAI 적용 LAN: 포이즈닝 차단' }}</b>
              <p>스위치의 동적 ARP 검사(DAI)가 신뢰 바인딩과 어긋나는 거짓 ARP 응답을 폐기해, 공격자 MAC으로의 오염이 일어나지 않습니다.</p>
            </template>
            <template v-else>
              <b>{{ shown.evaluation.success ? '중간자(MITM) 성립' : '아직 중간자가 되지 못했습니다' }}</b>
              <p>{{ shown.evaluation.reason }}</p>
            </template>
          </div>

          <!-- 트래픽 가로채기 -->
          <template v-if="view === 'vulnerable' && status.full">
            <div class="arp-traffic-box">
              <div class="arp-block-label">트래픽 가로채기 · 변조</div>
              <p class="arp-traffic-desc">피해자가 외부 그룹웨어 서버로 보내는 이체 결재 요청입니다. 포워딩을 켜면 공격자가 가로챈 뒤 되전달해 통신이 끊기지 않습니다. 가로챈 평문에서 수취 계좌·금액을 바꿔 서버로 보낼 수 있습니다.</p>
              <label class="arp-forward"><input type="checkbox" v-model="forwarding" /> IP 포워딩 (끄면 통신 차단 = 서비스 거부)</label>
              <div v-if="baseMessage" class="arp-tamper">
                <div v-for="key in tamperable" :key="key" class="arp-tamper-field">
                  <label :for="`tamper-${key}`">{{ fieldLabel(key) }} 변조</label>
                  <input :id="`tamper-${key}`" v-model="tamper[key]" class="arp-input" :placeholder="baseMessage.fields[key]" autocomplete="off" />
                </div>
              </div>
              <div class="arp-actions">
                <button type="button" class="run-button" :class="{ busy: loading }" :disabled="loading" @click="sendTraffic">
                  <span class="run-label run-idle" :aria-hidden="loading">피해자가 이체 요청 전송 <span class="run-arrow">→</span></span>
                  <span class="run-label run-busy" :aria-hidden="!loading">전송 중…</span>
                </button>
              </div>
            </div>

            <template v-if="traffic">
              <div class="arp-block-label">① 피해자가 보낸 원본 요청</div>
              <pre class="arp-packet">{{ traffic.original.method }} {{ traffic.original.path }} HTTP/1.1{{ NL }}Host: {{ traffic.original.host }}{{ NL }}Cookie: {{ traffic.original.cookie }}{{ NL }}{{ NL }}{{ Object.entries(traffic.original.fields).map(([k,v]) => k + '=' + v).join(NL) }}</pre>

              <div class="arp-block-label">② 프레임 전달 경로</div>
              <ol class="arp-hop-list">
                <li v-for="(hop, i) in traffic.request_hops" :key="`req${i}`" :class="{ intercepted: hop.intercepted }">
                  <span class="arp-hop-path"><b>{{ hop.from }}</b> → <b>{{ hop.to }}</b></span>
                  <small>{{ hop.note }}</small>
                </li>
              </ol>

              <template v-if="traffic.captured">
                <div class="arp-block-label">③ 공격자가 가로챈 평문 <span v-if="traffic.tampered_keys.length" class="detected">변조됨</span></div>
                <div class="arp-intercept">
                  <table>
                    <thead><tr><th>필드</th><th>피해자가 보낸 값</th><th>서버가 받은 값</th></tr></thead>
                    <tbody>
                      <tr v-for="(v, k) in traffic.original.fields" :key="k" :class="{ changed: traffic.tampered_keys.includes(k) }">
                        <td>{{ fieldLabel(k) }}</td><td>{{ v }}</td>
                        <td>{{ traffic.server_received ? traffic.server_received.fields[k] : '(전달 안 됨)' }}<em v-if="traffic.tampered_keys.includes(k)">← 변조</em></td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </template>

              <template v-if="traffic.server_received">
                <div class="arp-block-label">④ 서버 응답</div>
                <div class="arp-response"><b>{{ traffic.server_response.status }}</b><p>{{ traffic.server_response.body }}</p></div>
                <div v-if="traffic.response_hops.length" class="arp-block-label">응답 전달 경로</div>
                <ol v-if="traffic.response_hops.length" class="arp-hop-list">
                  <li v-for="(hop, i) in traffic.response_hops" :key="`resp${i}`" :class="{ intercepted: hop.intercepted }">
                    <span class="arp-hop-path"><b>{{ hop.from }}</b> → <b>{{ hop.to }}</b></span>
                    <small>{{ hop.note }}</small>
                  </li>
                </ol>
              </template>
              <div v-else class="arp-response blocked"><b>통신 차단</b><p>공격자가 프레임을 전달하지 않아 피해자의 이체 요청이 게이트웨이와 서버에 닿지 못했습니다(서비스 거부). 포워딩을 켜면 은밀한 가로채기가 됩니다.</p></div>
            </template>
          </template>
        </article>

        <article v-if="result?.evaluation.success && view === 'vulnerable'" class="panel arp-attack-result">
          <div class="response-heading"><div><div class="eyebrow muted">SIMULATED ATTACK RESULT</div><h2>발생 가능한 공격 결과</h2></div><span class="detected">중간자 장악</span></div>
          <p>{{ result.evaluation.simulated_impact }}</p>
        </article>

        <article v-if="progress?.solved && progress.code" class="panel response-panel">
          <div class="response-heading"><div><div class="eyebrow muted">CODE REVIEW</div><h2>취약한 처리와 안전한 처리</h2></div></div>
          <div class="lab-code-grid">
            <div><div class="lab-code-label lab-code-bad">취약한 처리 · vulnerable.py</div><pre class="lab-code">{{ progress.code.vulnerable }}</pre></div>
            <div><div class="lab-code-label lab-code-good">안전한 처리 · secure.py</div><pre class="lab-code">{{ progress.code.secure }}</pre></div>
          </div>
          <ul class="lab-defense"><li v-for="item in progress.defense" :key="item">{{ item }}</li></ul>
        </article>
      </div>

      <aside class="lab-aside">
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>Network · MITM · L2</b></div><div class="info-item"><small>계층</small><b>ARP (링크 계층, 같은 LAN)</b></div><div class="info-item"><small>전제</small><b>피해자와 같은 브로드캐스트 도메인</b></div><div class="info-item"><small>목표</small><b>양방향 캐시 오염 → 트래픽 가로채기·변조</b></div></article>
        <article class="panel tip-panel">
          <div class="tip-heading"><span>✦</span> 학습 힌트</div>
          <template v-if="progress">
            <p v-if="progress.solved">실습을 완료했습니다. DAI 적용 LAN 비교와 코드 리뷰를 살펴보세요.</p>
            <ol v-if="progress.hints.length" class="lab-hints"><li v-for="hint in progress.hints" :key="hint">{{ hint }}</li></ol>
            <p v-if="!progress.solved && progress.next_hint_in">{{ progress.next_hint_in }}번 더 실패하면 다음 힌트가 공개됩니다. ({{ progress.hints.length }}/{{ progress.total_hints }})</p>
            <p v-else-if="!progress.solved && !progress.next_hint_in">모든 힌트가 공개되었습니다.</p>
            <div class="tip-divider"></div><small>실패 {{ progress.failures }}회 · 힌트는 {{ progress.failures_per_hint }}번 실패할 때마다 하나씩 공개됩니다.</small>
          </template>
          <p v-else>ARP 응답을 보내면 진행 상황에 따라 힌트가 공개됩니다.</p>
        </article>
        <div class="safety-note"><span>ⓘ</span><p>이 실습은 실제 네트워크·ARP 패킷 없이 가상 LAN과 가상 트래픽으로 ARP 포이즈닝 과정을 재현합니다.</p></div>
      </aside>
    </div>
  </div>
</template>
