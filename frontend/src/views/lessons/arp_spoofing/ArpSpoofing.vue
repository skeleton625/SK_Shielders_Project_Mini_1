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

const liveTables = computed(() => result.value?.data.network.tables || baseTables.value)
const status = computed(() => result.value?.data.status || { victim_to_gateway: false, gateway_to_victim: false, full: false })
const shown = computed(() => (view.value === 'secure' && secureResult.value ? secureResult.value : result.value))
// 트래픽 가로채기·변조 결과 (포이즈닝 결과와 별도로 실행·보관)
const traffic = ref(null)
// 피해자가 보내는 요청을 가로채기 전에는 Intercept 창을 보여 주지 않는다.
const captured = ref(false)
function captureTraffic() {
  restoreTamper()
  captured.value = true
}
const trafficLoading = ref(false)
const trafficError = ref('')
// 실습 완료 후 보여 주는 방지 방법: 같은 공격에서 방어가 없을 때와 있을 때의 상태 비교
const DEFENSES = [
  {
    title: '스위치의 동적 ARP 검사 (DAI)',
    how: 'DHCP 스누핑으로 만든 IP-MAC-포트 바인딩과 ARP 응답을 대조합니다.',
    bad: '스위치가 ARP를 검사하지 않아 "게이트웨이 IP = 공격자 MAC" 같은 거짓 응답도 그대로 피해자에게 전달됩니다.',
    good: '바인딩과 IP-MAC이 다른 ARP 응답을 스위치가 폐기합니다. 이번 실습의 DAI 적용 LAN처럼 캐시가 오염되지 않습니다.',
  },
  {
    title: '중요 장치의 정적 ARP 항목',
    how: '단말에 게이트웨이 IP와 MAC을 고정 항목으로 등록합니다.',
    bad: '게이트웨이 항목이 동적이라, 묻지 않은 ARP 응답(gratuitous ARP) 하나로 언제든 덮어써집니다.',
    good: '고정된 게이트웨이 항목은 ARP 응답으로 바뀌지 않아, 피해자의 외부 트래픽이 공격자에게 가지 않습니다.',
  },
  {
    title: '종단 간 암호화 (HTTPS·TLS, HSTS)',
    how: '중간자 위치를 차지해도 내용을 읽거나 바꾸지 못하게 합니다.',
    bad: '이체 요청이 평문으로 오가 공격자가 수취 계좌와 금액을 그대로 읽고 바꿔치기합니다.',
    good: '트래픽이 암호화되고 무결성이 검증되어, 가로채더라도 내용을 볼 수 없고 변조하면 연결이 실패합니다. HSTS로 HTTP 강등(sslstrip)도 막습니다.',
  },
  {
    title: '포트 보안과 네트워크 분리',
    how: '포트당 허용 MAC 수를 제한하고 중요 구간을 VLAN으로 나눕니다.',
    bad: '아무 포트에나 노트북을 꽂으면 직원·서버와 같은 브로드캐스트 도메인에 들어가 공격을 시작할 수 있습니다.',
    good: '허용되지 않은 장치는 포트에서 차단되고, 다른 VLAN의 장치에는 ARP가 닿지 않아 공격 범위가 좁아집니다.',
  },
  {
    title: 'ARP 이상 탐지와 모니터링',
    how: 'arpwatch·IDS·스위치 로그로 IP-MAC 변경을 감시합니다.',
    bad: '같은 IP의 MAC이 공격자 것으로 바뀌어도 알아차리지 못해, 중간자 상태가 계속 유지됩니다.',
    good: '게이트웨이 MAC 변경과 반복되는 gratuitous ARP를 즉시 경보로 알려, 공격 단말을 찾아 격리할 수 있습니다.',
  },
]
const replyLog = computed(() => result.value?.data.network.reply_log || [])
const figStatus = computed(() => shown.value?.data.status || { victim_to_gateway: false, gateway_to_victim: false, full: false })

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
  traffic.value = null
  captured.value = false
  run({ replies: replies.value, forwarding: forwarding.value })
}

function removeReply(index) {
  replies.value = replies.value.filter((_, i) => i !== index)
  traffic.value = null
  captured.value = false
  if (replies.value.length) run({ replies: replies.value, forwarding: forwarding.value })
  else { result.value = null; secureResult.value = null }
}

function resetAttack() {
  replies.value = []
  result.value = null
  secureResult.value = null
  restoreTamper()
  traffic.value = null
  captured.value = false
  trafficError.value = ''
  error.value = ''
}

// 현재 오염된 ARP 캐시 상태에서 피해자의 이체 요청을 흘려보낸다. 포이즈닝 결과 패널은 바꾸지 않는다.
async function sendTraffic() {
  trafficLoading.value = true
  trafficError.value = ''
  try {
    const body = await post('attack', { replies: replies.value, forwarding: forwarding.value, send_traffic: true, tamper: tamper.value })
    traffic.value = body.data.traffic
  } catch (err) {
    trafficError.value = err.message
  } finally {
    trafficLoading.value = false
  }
}

function hostLabel(name) { return hosts.value ? hosts.value[name].label : name }
function macOf(name) { return hosts.value ? hosts.value[name].mac : '' }
function isAttackerMac(mac) { return mac === attackerMac.value }
// 가로챈 요청 전체(요청 줄·헤더·본문)를 텍스트로 편집한다.
const HEADER_KEYS = ['method', 'path', 'host', 'cookie']
const rawPacket = ref('')
function packetText(message) {
  return `${message.method} ${message.path} HTTP/1.1${NL}Host: ${message.host}${NL}Cookie: ${message.cookie}${NL}${NL}` +
    orderedKeys(message.fields).map(k => `${k}=${message.fields[k]}`).join(NL)
}
function restoreTamper() {
  if (baseMessage.value) rawPacket.value = packetText(baseMessage.value)
}
// 편집한 텍스트를 요청 줄·헤더·본문으로 나눈다. 형식이 깨지면 error 를 돌려준다.
const parsedPacket = computed(() => {
  const lines = rawPacket.value.replace(/\r/g, '').split(NL)
  const first = (lines[0] || '').trim().split(/\s+/)
  if (first.length < 2 || !first[0] || !first[1].startsWith('/')) return { error: '첫 줄은 "메서드 경로 HTTP/1.1" 형식이어야 합니다.' }
  const result = { method: first[0], path: first[1], host: '', cookie: '', fields: {} }
  let i = 1
  for (; i < lines.length && lines[i].trim() !== ''; i++) {
    const colon = lines[i].indexOf(':')
    if (colon < 0) return { error: `헤더 형식이 올바르지 않습니다: ${lines[i]}` }
    const name = lines[i].slice(0, colon).trim().toLowerCase()
    if (name === 'host' || name === 'cookie') result[name] = lines[i].slice(colon + 1).trim()
  }
  for (const line of lines.slice(i + 1)) {
    if (!line.trim()) continue
    const eq = line.indexOf('=')
    if (eq < 0) return { error: `본문은 "이름=값" 형식이어야 합니다: ${line}` }
    result.fields[line.slice(0, eq).trim()] = line.slice(eq + 1).trim()
  }
  return result
})
const packetError = computed(() => parsedPacket.value.error || '')
// 서버로 넘길 변조 내용 (바뀌지 않은 값은 서버가 무시한다)
const tamper = computed(() => {
  const p = parsedPacket.value
  if (p.error) return {}
  const out = {}
  for (const k of HEADER_KEYS) if (p[k]) out[k] = p[k]
  for (const k of tamperable.value) if (p.fields[k]) out[k] = p.fields[k]
  return out
})
const editedKeys = computed(() => {
  const base = baseMessage.value
  if (!base) return []
  const t = tamper.value
  return [...HEADER_KEYS.filter(k => t[k] && t[k] !== base[k]), ...tamperable.value.filter(k => t[k] && t[k] !== base.fields[k])]
})
const packetRows = computed(() => Math.max(9, rawPacket.value.split(NL).length + 1))
// 서버 JSON은 키가 알파벳순으로 오므로, 실제 요청 본문 순서로 다시 정렬한다.
const FIELD_ORDER = ['from_account', 'to_account', 'amount', 'memo']
function orderedKeys(fields) {
  const keys = Object.keys(fields || {})
  return [...FIELD_ORDER.filter(k => keys.includes(k)), ...keys.filter(k => !FIELD_ORDER.includes(k))]
}
function fieldLabel(key) {
  return { from_account: '출금 계좌', to_account: '수취 계좌', amount: '이체 금액', memo: '메모', method: '요청 메서드', path: '요청 경로', host: 'Host 헤더', cookie: 'Cookie 헤더' }[key] || key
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
      restoreTamper()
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
        <p>ARP Spoofing(ARP 캐시 포이즈닝)은 같은 LAN에 있는 공격자가 거짓 ARP 응답을 보내 다른 호스트의 ARP 캐시를 오염시키고, 피해자와 게이트웨이 사이의 트래픽을 자신에게 끌어와 가로채는 중간자(MITM) 공격입니다. 
        </p>
        <p>
          공격자가 피해자에게 "<code>게이트웨이 IP는 내 MAC이다</code>", 게이트웨이에게 "<code>피해자 IP는 내 MAC이다</code>"라고 거짓 응답을 보내면,
          피해자와 피해자가 통신하는 서버는 서로에게 보낼 프레임을 모두 공격자에게 보내게되고 통신이 끊기지 않으면서 모든 트래픽을 공격자가 확인할 수 있게 됩니다.
          다만 이러한 ARP Spoofing을 수행하기 위해선 피해자와 공격자가 같은 네트워크에 속해 있어야 합니다.
        </p>
        <p>
        실습에서는 공격자가 되어 피해자와 게이트 웨이 사이에서 중간자 공격을 시도해 전달되는 데이터를 확인하고 변조하는 과정을 수행합니다.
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
        <div class="cause-row"><span class="cause-number">A</span><div><h3>인증 없는 ARP</h3><p>ARP 응답에는 서명·출처 확인 수단이 없어, 누가 보냈는지와 무관하게 "이 IP는 이 MAC" 이라는 주장을 그대로 신뢰합니다.</p><code>IP 192.168.10.1 (게이트웨이) → MAC 1a:2b:3c:66:66:66 (공격자 MAC)</code></div></div>
        <div class="cause-row"><span class="cause-number">B</span><div><h3>묻지 않은 응답(gratuitous ARP) 수용</h3><p>호스트는 요청하지 않은 ARP 응답도 받아들여 캐시를 갱신합니다. 공격자는 아무 때나 거짓 매핑을 밀어 넣을 수 있습니다.</p><code>arp -s 없이도 캐시가 공격자 MAC으로 덮어써짐</code></div></div>
        <div class="cause-row"><span class="cause-number">C</span><div><h3>스위치의 ARP 미검사 (DAI 미적용)</h3><p>스위치가 DHCP 스누핑·동적 ARP 검사(DAI)를 적용하지 않으면, 바인딩과 어긋나는 거짓 ARP도 그대로 포워딩됩니다.</p></div></div>
        <div class="cause-row"><span class="cause-number">D</span><div><h3>평문 통신과 평면 네트워크</h3><p>트래픽이 암호화·무결성 보호 없이 오가고 중요한 호스트가 같은 브로드캐스트 도메인에 섞여 있으면, 중간자 위치 하나로 전체가 노출됩니다.</p></div></div>
      </article>

      <article class="panel flow-panel">
        <div class="arp-block-title"><span>ATTACK</span><h3>공격 방법 (양방향 ARP 포이즈닝 MITM)</h3></div>
        <div class="flow-step"><span>1</span><div><b>같은 LAN에 자리 잡기</b><p>공격자는 피해자와 같은 브로드캐스트 도메인(같은 스위치/VLAN, 공용 와이파이 등)에 접속하고, ARP 스캔으로 피해자와 게이트웨이의 IP·MAC을 파악합니다.</p><code>arp-scan --localnet</code></div><i>↓</i></div>
        <div class="flow-step"><span>2</span><div><b>피해자 캐시 오염</b><p>피해자에게 "게이트웨이 IP는 공격자 MAC 이다" 라는 거짓 ARP 응답을 보내, 피해자가 외부로 보내는 프레임이 게이트웨이 대신 공격자에게 오도록 만듭니다.</p><code>피해자에게 전송: IP 192.168.10.1 (게이트웨이) → MAC 1a:2b:3c:66:66:66 (공격자 MAC)</code></div><i>↓</i></div>
        <div class="flow-step"><span>3</span><div><b>게이트웨이 캐시 오염 (양방향)</b><p>게이트웨이에게도 "피해자 IP는 공격자 MAC 이다" 라고 보냅니다. 두 방향을 모두 오염시켜야 외부로 나가는 요청과 돌아오는 응답을 함께 가로챌 수 있습니다.</p><code>게이트웨이에게 전송: IP 192.168.10.23 (피해자) → MAC 1a:2b:3c:66:66:66 (공격자 MAC)</code></div><i>↓</i></div>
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
          <p class="exercise-description">같은 스위치에 연결된 세 호스트입니다. 피해자와 게이트웨이는 서로의 MAC을 ARP 캐시에 가지고 있습니다.</p>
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
        </article>

        <!-- ARP 응답 보내기 -->
        <article v-if="hosts" class="panel exercise-panel">
          <div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>가짜 ARP 응답 보내기</h2></div><span class="method-pill">ARP</span></div>
          <p class="exercise-description">누구의 캐시를, 어떤 IP가 어떤 MAC이라고 속일지 정해 ARP 응답을 보냅니다.</p>

          <form class="arp-form" @submit.prevent="sendReply">
            <div class="arp-field"><span class="arp-field-label">① 대상 (캐시를 속일 대상)</span>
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
            <div class="arp-status-row">
              <span class="arp-status-chip" :class="{ on: status.victim_to_gateway }">피해자 → 게이트웨이 {{ status.victim_to_gateway ? '가로챔' : '정상' }}</span>
              <span class="arp-status-chip" :class="{ on: status.gateway_to_victim }">게이트웨이 → 피해자 {{ status.gateway_to_victim ? '가로챔' : '정상' }}</span>
              <span class="arp-status-chip mitm" :class="{ on: status.full }">{{ status.full ? '양방향 MITM 성립' : 'MITM 미성립' }}</span>
            </div>
            <div class="arp-actions">
              <button type="button" class="arp-ghost" @click="resetAttack">전체 초기화</button>
              <button class="run-button" :class="{ busy: loading }" :disabled="loading" :aria-busy="loading">
                <span class="run-label run-idle" :aria-hidden="loading">ARP 응답 보내기 <span class="run-arrow">→</span></span>
                <span class="run-label run-busy" :aria-hidden="!loading">전송 중…</span>
              </button>
            </div>
          </form>

          <div v-if="replies.length" class="arp-sent-list">
            <div class="arp-sent-head"><b>보낸 ARP 응답 처리 결과</b><small>누적 {{ replies.length }}개</small></div>
            <ul class="arp-reply-log">
              <li v-for="(r, i) in replies" :key="i" :class="replyLog[i] ? (replyLog[i].accepted ? 'ok' : 'blocked') : ''">
                <span class="arp-log-mark">{{ replyLog[i] ? (replyLog[i].accepted ? '✓' : '✗') : '…' }}</span>
                <span class="arp-log-body">
                  <span class="arp-log-line"><b>{{ hostLabel(r.target) }}</b> 에게 <code>{{ r.claim_ip }} → {{ r.claim_mac }}</code></span>
                  <small v-if="replyLog[i]">{{ replyLog[i].reason }}</small>
                </span>
                <button type="button" class="arp-remove" @click="removeReply(i)" aria-label="이 응답 취소">✕</button>
              </li>
            </ul>
          </div>
          <div v-if="result && !status.full" class="lab-verdict lab-verdict-fail arp-partial">
            <b>아직 중간자가 되지 못했습니다</b>
            <p>{{ result.evaluation.reason }}</p>
          </div>
        </article>

        <div v-if="error" class="alert error-alert">{{ error }}</div>

        <!-- 결과 / 트래픽 -->
        <article v-if="result && status.full" class="panel response-panel" :class="{ refreshing: loading }" :aria-busy="loading">
          <div class="response-heading"><div><div class="eyebrow muted">ARP CACHE</div><h2>포이즈닝 결과</h2></div>
            <span class="response-status" :class="{ 'lab-status-error': !status.full }"><i></i> {{ status.full ? 'MITM 성립' : (status.victim_to_gateway || status.gateway_to_victim ? '부분 오염' : '정상') }}</span>
          </div>

          <div class="arp-view-switch" role="tablist" aria-label="결과를 볼 네트워크 선택">
            <button type="button" role="tab" :aria-selected="view === 'vulnerable'" :class="{ selected: view === 'vulnerable' }" @click="view = 'vulnerable'">취약한 LAN</button>
            <button type="button" role="tab" :aria-selected="view === 'secure'" :class="{ selected: view === 'secure' }" @click="view = 'secure'">DAI 적용 LAN</button>
          </div>

          <div class="arp-block-label">현재 트래픽 경로</div>
          <figure class="arp-topology in-result" aria-label="피해자, 스위치, 게이트웨이, 인터넷, 그룹웨어 서버의 연결 관계와 현재 트래픽 경로">
            <svg viewBox="0 0 780 250" role="img">
              <defs>
                <marker id="arp-arrow-out" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#176b55" /></marker>
                <marker id="arp-arrow-in" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#5b8fa8" /></marker>
                <marker id="arp-arrow-bad" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#b0574a" /></marker>
              </defs>

              <!-- LAN 경계 -->
              <rect x="8" y="26" width="590" height="214" rx="12" class="arp-topo-lan" />
              <text x="22" y="46" class="arp-topo-caption">LAN 192.168.10.0/24 · 같은 스위치</text>

              <!-- 물리 연결 -->
              <line x1="150" y1="90" x2="250" y2="90" class="arp-topo-link" />
              <line x1="350" y1="90" x2="450" y2="90" class="arp-topo-link" />
              <line x1="300" y1="112" x2="300" y2="168" class="arp-topo-link" />
              <line x1="580" y1="90" x2="630" y2="90" class="arp-topo-link wan" />
              <text x="605" y="122" text-anchor="middle" class="arp-topo-caption">인터넷</text>

              <!-- 요청 경로 (피해자 → 서버) -->
              <template v-if="figStatus.victim_to_gateway">
                <path d="M150,80 C205,80 215,170 236,180" class="arp-topo-flow bad" marker-end="url(#arp-arrow-bad)" />
                <path d="M364,180 C385,170 395,80 450,80" class="arp-topo-flow bad" marker-end="url(#arp-arrow-bad)" />
              </template>
              <path v-else d="M150,80 L450,80" class="arp-topo-flow out" marker-end="url(#arp-arrow-out)" />
              <path d="M580,80 L630,80" class="arp-topo-flow out" marker-end="url(#arp-arrow-out)" />

              <!-- 응답 경로 (서버 → 피해자) -->
              <path d="M630,100 L580,100" class="arp-topo-flow in" marker-end="url(#arp-arrow-in)" />
              <template v-if="figStatus.gateway_to_victim">
                <path d="M450,100 C405,100 392,190 364,200" class="arp-topo-flow bad" marker-end="url(#arp-arrow-bad)" />
                <path d="M236,200 C208,190 195,100 150,100" class="arp-topo-flow bad" marker-end="url(#arp-arrow-bad)" />
              </template>
              <path v-else d="M450,100 L150,100" class="arp-topo-flow in" marker-end="url(#arp-arrow-in)" />

              <!-- 장치 -->
              <g class="arp-topo-node">
                <rect x="20" y="62" width="130" height="56" rx="9" />
                <text x="85" y="86" text-anchor="middle" class="name">피해자 PC</text>
                <text x="85" y="107" text-anchor="middle" class="addr">{{ hosts.victim.ip }}</text>
              </g>
              <g class="arp-topo-node switch">
                <rect x="250" y="68" width="100" height="44" rx="8" />
                <text x="300" y="96" text-anchor="middle" class="name">스위치</text>
              </g>
              <g class="arp-topo-node">
                <rect x="450" y="62" width="130" height="56" rx="9" />
                <text x="515" y="86" text-anchor="middle" class="name">게이트웨이</text>
                <text x="515" y="107" text-anchor="middle" class="addr">{{ hosts.gateway.ip }}</text>
              </g>
              <g class="arp-topo-node attacker">
                <rect x="236" y="168" width="128" height="52" rx="9" />
                <text x="300" y="190" text-anchor="middle" class="name">공격자 (나)</text>
                <text x="300" y="211" text-anchor="middle" class="addr">{{ hosts.attacker.ip }}</text>
              </g>
              <g class="arp-topo-node external">
                <rect x="630" y="62" width="142" height="56" rx="9" />
                <text x="701" y="86" text-anchor="middle" class="name">그룹웨어 서버</text>
                <text x="701" y="107" text-anchor="middle" class="addr">{{ externalServer ? externalServer.ip : '' }}</text>
              </g>
            </svg>
            <figcaption class="arp-topo-legend">
              <span><i class="out"></i>요청 (피해자 → 서버)</span>
              <span><i class="in"></i>응답 (서버 → 피해자)</span>
              <span><i class="bad"></i>오염된 ARP 캐시 때문에 공격자를 거치는 경로</span>
            </figcaption>
          </figure>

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

        </article>

        <!-- 트래픽 가로채기 · 변조 (양방향 포이즈닝 성공 후 별도로 수행) -->
        <article v-if="status.full" class="panel exercise-panel" :class="{ refreshing: trafficLoading }" :aria-busy="trafficLoading">
          <div class="exercise-title"><div><div class="eyebrow muted">MITM</div><h2>트래픽 가로채기 · 변조</h2></div><span class="method-pill">POST</span></div>
          <div class="arp-traffic-box">
            <template v-if="!captured">
              <p class="arp-traffic-desc">피해자가 곧 외부 그룹웨어 서버로 이체 결재 요청을 보냅니다. 양방향 포이즈닝으로 피해자와 게이트웨이 사이의 프레임이 모두 공격자를 거치게 되었으니, 전송되는 데이터를 가로채 보세요.</p>
              <div class="arp-actions">
                <button type="button" class="run-button arp-capture-button" :disabled="!baseMessage" @click="captureTraffic">
                  <span class="run-label run-idle">전송되는 데이터 가로채기 <span class="run-arrow">→</span></span>
                </button>
              </div>
            </template>
            <p v-else class="arp-traffic-desc">오염된 ARP 캐시 때문에 피해자가 외부 그룹웨어 서버로 보내는 이체 결재 요청이 공격자에게 먼저 도착했습니다. 아래 가로챈 원본 요청에서 <b>수취 계좌 · 금액 · 메모</b> 값을 비롯해 요청 전체를 직접 고친 뒤 게이트웨이로 넘겨 보세요.</p>
            <div v-if="baseMessage && captured" class="arp-intercept-window">
              <div class="arp-intercept-bar">
                <span class="arp-intercept-dot"></span><b>Intercept</b>
                <span class="arp-intercept-route">{{ hosts ? hosts.victim.ip : '' }} → {{ baseMessage.host }}</span>
                <span v-if="editedKeys.length" class="arp-intercept-badge">{{ editedKeys.length }}개 필드 변조됨</span>
              </div>
              <textarea v-model="rawPacket" class="arp-packet arp-packet-edit" :rows="packetRows" spellcheck="false" autocomplete="off" aria-label="가로챈 요청 편집"></textarea>
              <div v-if="packetError" class="arp-packet-error">{{ packetError }}</div>
              <div v-else-if="editedKeys.length" class="arp-packet-changes">변조한 값: <b v-for="k in editedKeys" :key="k">{{ fieldLabel(k) }}</b></div>
              <div class="arp-intercept-foot">
                <label class="arp-forward"><input type="checkbox" v-model="forwarding" /> IP 포워딩 (끄면 요청을 버려 통신 차단 = 서비스 거부)</label>
                <div class="arp-actions">
                  <button type="button" class="arp-ghost" :disabled="!editedKeys.length || trafficLoading" @click="restoreTamper">원래 값으로</button>
                  <button type="button" class="run-button" :class="{ busy: trafficLoading }" :disabled="trafficLoading || !!packetError" :aria-busy="trafficLoading" @click="sendTraffic">
                    <span class="run-label run-idle" :aria-hidden="trafficLoading">{{ forwarding ? (editedKeys.length ? '변조한 요청 전달' : '요청 그대로 전달') : '요청 버리기' }} <span class="run-arrow">→</span></span>
                    <span class="run-label run-busy" :aria-hidden="!trafficLoading">전송 중…</span>
                  </button>
                </div>
              </div>
            </div>
          </div>

          <template v-if="traffic">
            <div class="arp-block-label">① 피해자가 보낸 원본 요청</div>
            <pre class="arp-packet">{{ traffic.original.method }} {{ traffic.original.path }} HTTP/1.1{{ NL }}Host: {{ traffic.original.host }}{{ NL }}Cookie: {{ traffic.original.cookie }}{{ NL }}{{ NL }}{{ orderedKeys(traffic.original.fields).map(k => k + '=' + traffic.original.fields[k]).join(NL) }}</pre>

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
                    <tr v-for="k in HEADER_KEYS.filter(h => traffic.tampered_keys.includes(h))" :key="k" class="changed">
                      <td>{{ fieldLabel(k) }}</td><td>{{ traffic.original[k] }}</td>
                      <td>{{ traffic.server_received ? traffic.server_received[k] : '(전달 안 됨)' }}<em>← 변조</em></td>
                    </tr>
                    <tr v-for="k in orderedKeys(traffic.original.fields)" :key="k" :class="{ changed: traffic.tampered_keys.includes(k) }">
                      <td>{{ fieldLabel(k) }}</td><td>{{ traffic.original.fields[k] }}</td>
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
          <div v-if="trafficError" class="alert error-alert">{{ trafficError }}</div>
        </article>

        <article v-if="result?.evaluation.success && view === 'vulnerable'" class="panel arp-attack-result">
          <div class="response-heading"><div><div class="eyebrow muted">SIMULATED ATTACK RESULT</div><h2>발생 가능한 공격 결과</h2></div><span class="detected">중간자 장악</span></div>
          <p>{{ result.evaluation.simulated_impact }}</p>
        </article>

        <article v-if="progress?.solved" class="panel response-panel">
          <div class="response-heading"><div><div class="eyebrow muted">DEFENSE</div><h2>ARP Spoofing 방지 방법</h2></div></div>
          <p class="arp-defense-intro">같은 공격을 받았을 때 방어가 없는 LAN과 방어를 적용한 LAN이 각각 어떤 상태가 되는지 비교합니다.</p>
          <div class="arp-defense-head"><span></span><div class="lab-code-label lab-code-bad">취약한 처리 (방어 없음)</div><div class="lab-code-label lab-code-good">안전한 처리 (방어 적용)</div></div>
          <div v-for="item in DEFENSES" :key="item.title" class="arp-defense-row">
            <div class="arp-defense-title"><b>{{ item.title }}</b><small>{{ item.how }}</small></div>
            <div class="arp-defense-cell bad">{{ item.bad }}</div>
            <div class="arp-defense-cell good">{{ item.good }}</div>
          </div>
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
