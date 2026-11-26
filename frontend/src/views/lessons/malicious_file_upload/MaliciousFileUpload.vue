<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'

import '../sqli/sqli.css'
import '../lab-common.css'
import './malicious-file-upload.css'

const API = '/api/lessons/malicious_file_upload'

const selectedFile = ref(null)
const loading = ref(false)
const error = ref('')
const result = ref(null)
const progress = ref(null)
const view = ref('vulnerable')
const activeSection = ref('intro')

const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' },
]

const CHECKS = [
  { id: 'extension', label: '확장자 허용 목록', desc: 'png · jpg · jpeg · gif · webp 만 허용' },
  { id: 'content_type', label: 'Content-Type 일치', desc: '요청의 MIME 타입이 확장자와 같은 형식인지' },
  { id: 'signature', label: '파일 서명(매직 바이트)', desc: '파일 앞부분이 실제 이미지 형식인지' },
  { id: 'size', label: '크기 제한', desc: '1MB 이하인지' },
]

const preview = ref(null)
const PREVIEW_TEXT_CHARS = 8000
const PREVIEW_HEX_BYTES = 512

// 업로드 안내에 적힌 이미지 확장자. 웹 서버가 확장자로 응답 형식을 정하듯, 이 확장자는 이미지로 보여 준다.
const IMAGE_EXTENSIONS = { '.png': 'PNG', '.jpg': 'JPEG', '.jpeg': 'JPEG', '.gif': 'GIF', '.webp': 'WEBP' }
function imageTypeOf(filename) {
  const dot = (filename || '').lastIndexOf('.')
  return dot === -1 ? null : IMAGE_EXTENSIONS[filename.slice(dot).toLowerCase()] || null
}

// 이미지 확장자 파일을 화면에 띄우기 위한 주소(blob URL). 미리보기와 업로드 결과가 같은 주소를 쓸 수 있다.
const resultImage = ref(null) // { url, type, broken }
function releaseUrl(url) {
  if (url && url !== preview.value?.image?.url && url !== resultImage.value?.url) URL.revokeObjectURL(url)
}

// 선택한 파일을 브라우저에서 읽어 미리보기를 만든다. 이미지 확장자면 그림으로, 텍스트면 그대로, 바이너리면 헥사 덤프로 보여 준다.
// 이미지 확장자인데 내용이 이미지가 아니면 그림이 깨지므로, 그때는 텍스트/헥사 덤프를 대신 보여 준다.
async function buildPreview(file) {
  const fallback = await buildContentPreview(file)
  const type = imageTypeOf(file.name)
  if (!type) return fallback
  return { ...fallback, image: { url: URL.createObjectURL(file), type, broken: false } }
}

async function buildContentPreview(file) {
  const bytes = new Uint8Array(await file.arrayBuffer())
  if (!bytes.includes(0)) {
    try {
      const text = new TextDecoder('utf-8', { fatal: true }).decode(bytes)
      return { kind: 'text', text: text.slice(0, PREVIEW_TEXT_CHARS), truncated: text.length > PREVIEW_TEXT_CHARS }
    } catch {
      // UTF-8 텍스트가 아니면 헥사 덤프로 보여 준다.
    }
  }
  const head = bytes.slice(0, PREVIEW_HEX_BYTES)
  const lines = []
  for (let offset = 0; offset < head.length; offset += 16) {
    const chunk = Array.from(head.slice(offset, offset + 16))
    const hex = chunk.map((b) => b.toString(16).padStart(2, '0')).join(' ').padEnd(47)
    const ascii = chunk.map((b) => (b >= 32 && b < 127 ? String.fromCharCode(b) : '.')).join('')
    lines.push(`${offset.toString(16).padStart(8, '0')}  ${hex}  ${ascii}`)
  }
  return { kind: 'binary', text: lines.join('\n'), truncated: bytes.length > PREVIEW_HEX_BYTES }
}

async function selectFile(event) {
  const file = event.target.files?.[0] || null
  const previousUrl = preview.value?.image?.url
  selectedFile.value = file
  preview.value = null
  releaseUrl(previousUrl)
  if (!file) return
  try {
    const built = await buildPreview(file)
    if (selectedFile.value === file) preview.value = built
    else releaseUrl(built.image?.url)
  } catch {
    preview.value = { kind: 'text', text: '파일 내용을 읽지 못했습니다.', truncated: false }
  }
}

async function readJson(response) {
  try { return await response.json() } catch { return null }
}

async function sendRequest() {
  if (!selectedFile.value) {
    error.value = '업로드할 파일을 선택해 주세요.'
    return
  }
  loading.value = true
  error.value = ''
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    const sentImage = preview.value?.image ? { ...preview.value.image } : null
    const response = await fetch(`${API}/upload`, { method: 'POST', body: formData })
    const body = await readJson(response)
    if (!body) throw new Error('서버 응답을 해석하지 못했습니다.')
    if (body.progress) progress.value = body.progress
    if (!body.ok) throw new Error(body.error?.message || '업로드 요청을 처리하지 못했습니다.')
    result.value = body
    const previousUrl = resultImage.value?.url
    resultImage.value = sentImage
    releaseUrl(previousUrl)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

const vuln = computed(() => result.value?.data.vulnerable)
const safe = computed(() => result.value?.data.secure)
const executed = computed(() => vuln.value?.execution_result.mode === 'execute')
// 실행되지 않은 이미지 확장자 파일은 웹 서버가 이미지로 응답하므로 그림으로 보여 준다.
const showsImage = computed(() => !executed.value && !!resultImage.value)

const vulnerableExplain = computed(() => {
  if (!vuln.value) return ''
  const ext = vuln.value.upload_result.extension
  if (executed.value) {
    return `취약한 서버는 확장자·형식·내용을 전혀 확인하지 않고 ${ext} 파일을 받아들였습니다. 업로드 폴더가 웹 루트 안에 있어 서버는 이 파일을 요청받는 순간 프로그램으로 실행했고, 실행 결과가 그대로 응답에 담겼습니다. 공격자가 웹 셸을 올리면 이 과정을 통해 서버 명령을 원하는 대로 실행할 수 있습니다.`
  }
  if (showsImage.value) {
    if (resultImage.value.broken) {
      return `취약한 서버는 ${ext} 파일을 아무 검사 없이 받아들였고, 웹 서버는 확장자를 보고 이미지로 응답했습니다. 하지만 파일 내용이 실제 이미지 형식이 아니라 브라우저가 그림을 그리지 못했습니다. 서버가 확장자만 믿고 내용을 확인하지 않는다는 뜻입니다.`
    }
    return `취약한 서버는 ${ext} 파일을 아무 검사 없이 받아들여 /uploads/ 주소에서 이미지로 보여 줍니다. 정상적인 프로필 사진이라 문제가 없어 보이지만, 같은 업로드 기능은 .php 나 .sh 같은 스크립트 파일도 똑같이 통과시킵니다.`
  }
  return `취약한 서버는 ${ext} 파일도 아무 검사 없이 받아들였습니다. 스크립트 확장자가 아니어서 실행되지 않고 내용만 표시되었지만, 같은 업로드 기능은 .php 나 .sh 같은 스크립트 파일도 똑같이 통과시킵니다.`
})

const secureExplain = computed(() => {
  if (!safe.value) return ''
  if (safe.value.accepted) {
    return `안전한 서버도 이 파일은 허용했습니다. 허용 목록의 확장자이고, Content-Type과 실제 파일 서명이 모두 이미지와 일치하기 때문입니다. 다만 원래 파일명 대신 무작위 이름(${safe.value.stored_name})으로 바꿔 웹 루트 밖, 실행 권한이 없는 저장소에 보관하므로 내용과 관계없이 서버에서 실행되지 않습니다.`
  }
  return `안전한 서버는 같은 파일을 받았지만 ${safe.value.reason} 확장자 하나만 보지 않고 여러 조건을 모두 통과해야 저장하므로, 확장자 변경·Content-Type 조작·이미지로 위장한 스크립트도 걸러집니다.`
})

async function loadProgress() {
  try {
    const body = await readJson(await fetch(`${API}/progress`))
    if (body?.ok) progress.value = body.data.progress
  } catch {
    // 진행 상태는 첫 업로드 때 다시 받아온다.
  }
}

onMounted(loadProgress)
onUnmounted(() => {
  for (const url of new Set([preview.value?.image?.url, resultImage.value?.url])) if (url) URL.revokeObjectURL(url)
})
</script>

<template>
  <div class="content lab-content lab-page file-upload-page">
    <div class="lab-heading">
      <div>
        <div class="eyebrow">
          <span class="eyebrow-dot"></span>
          HANDS-ON LAB
          <span class="slash">/</span>
          FILE UPLOAD
        </div>
        <h1>악성 파일 업로드</h1>
        <p>업로드된 스크립트가 일회용 격리 컨테이너에서 실행되는 과정을 확인합니다.</p>
      </div>
    </div>

    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button
        v-for="section in sections"
        :key="section.id"
        class="lesson-tab"
        :class="{ selected: activeSection === section.id }"
        @click="activeSection = section.id"
      >
        <span>{{ section.number }}</span>
        {{ section.label }}
      </button>
    </nav>

    <!-- ── 01 취약점 소개 ─────────────────────────────────────────────── -->
    <section v-if="activeSection === 'intro'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">01 · OVERVIEW</div>
        <h2>악성 파일 업로드 취약점이란?</h2>
        <p>
          파일 업로드 기능이 확장자, 실제 파일 형식, 크기와 저장 위치를 충분히 검증하지 않으면
          허용하지 않은 파일이 시스템에 들어올 수 있습니다.
        </p>
        <p>
          프로필 사진, 게시판 첨부 파일, 이력서 제출처럼 파일을 받는 기능은 거의 모든 서비스에 있습니다.
          이런 기능이 "이미지만 올라올 것"이라고 가정하고 서버 측 검증을 생략하면, 공격자는 이미지 대신 서버에서 실행되는 스크립트 파일을 올립니다.
        </p>
        <p>
          가장 위험한 형태는 <b>웹 셸(Web Shell)</b> 업로드입니다. 웹 셸은 <code>&lt;?php system($_GET['cmd']); ?&gt;</code> 처럼 URL로 전달한 명령을 서버에서 실행해 결과를 돌려주는 짧은 스크립트입니다.
          업로드된 파일이 웹 루트 안에 저장되고 서버가 그 확장자를 실행한다면, 공격자는 브라우저 주소창만으로 서버를 원격 조종할 수 있게 됩니다.
        </p>
        <p>
          웹 셸 외에도 업로드 기능은 다양한 공격 통로가 됩니다.
          HTML·SVG 파일로 스크립트를 심는 <b>Stored XSS</b>, 파일명에 <code>../</code>를 넣어 다른 위치의 파일을 덮어쓰는 <b>경로 조작</b>,
          아주 큰 파일이나 압축 폭탄(zip bomb)으로 디스크와 CPU를 고갈시키는 <b>서비스 거부</b>, 악성코드를 정상 파일처럼 올려 다른 사용자에게 퍼뜨리는 <b>악성코드 유포</b>가 대표적입니다.
        </p>
        <p>
          이 실습은 검증되지 않은 파일이 받아들여지는 상황을 재현합니다. <code>.php</code> 파일은 PHP로, <code>.sh</code> 파일은 Bash로 일회용 컨테이너에서 실행하고,
          같은 파일을 안전한 서버가 어떻게 처리하는지 함께 비교합니다.
        </p>
      </article>

      <div class="reading-cards">
        <article class="panel reading-card">
          <span class="reading-card-icon">⚠</span>
          <h3>왜 위험한가요?</h3>
          <p>
            <b>원격 코드 실행:</b> 웹 셸 하나로 서버에서 임의의 명령을 실행할 수 있어, 사실상 서버 전체의 통제권이 넘어갑니다.<br />
            <b>정보 탈취:</b> 소스코드, 설정 파일의 DB 비밀번호·API 키를 읽고 데이터베이스의 회원 정보를 통째로 빼냅니다.<br />
            <b>내부망 침투:</b> 장악한 웹 서버를 발판으로 외부에서 닿지 않던 내부 서버와 업무 시스템으로 이동합니다.<br />
            <b>사이트 변조·악성코드 유포:</b> 메인 페이지를 바꾸거나, 방문자에게 악성코드를 내려받게 하는 경유지로 악용합니다.<br />
            <b>장기 잠복:</b> 웹 셸은 정상 파일 사이에 숨어 있어 발견이 늦고, 패치 이후에도 공격자가 다시 들어오는 백도어로 남습니다.
          </p>
        </article>
        <article class="panel reading-card">
          <span class="reading-card-icon">⌕</span>
          <h3>실제 사례</h3>
          <p>
            <b>Equifax (2017, CVE-2017-5638):</b> Apache Struts의 파일 업로드 처리 모듈(Jakarta Multipart) 취약점으로 서버 명령이 실행되었고, 약 1억 4,700만 명의 개인정보가 유출되었습니다.<br />
            <b>WordPress File Manager (2020, CVE-2020-25213):</b> 70만 개 이상 사이트가 쓰던 플러그인에서 인증 없이 PHP 파일을 업로드할 수 있어, 공개 직후 수십만 사이트가 웹 셸 업로드 공격을 받았습니다.<br />
            <b>Microsoft Exchange ProxyLogon (2021):</b> 임의 파일 쓰기 취약점(CVE-2021-27065)을 이용해 전 세계 수만 대의 메일 서버에 웹 셸이 심어졌습니다.<br />
            <b>Telerik UI (CVE-2019-18935):</b> 파일 업로드 컴포넌트(RadAsyncUpload) 취약점이 2023년 미국 연방 기관 웹 서버 침해에 악용되었다고 CISA가 발표했습니다.
          </p>
        </article>
      </div>
    </section>

    <!-- ── 02 발생 원인 ──────────────────────────────────────────────── -->
    <section v-else-if="activeSection === 'cause'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">02 · ROOT CAUSE</div>
        <h2>파일 이름이나 브라우저가 보낸 형식 정보만 신뢰하는 것이 원인입니다.</h2>
        <p>
          업로드 파일의 확장자나 Content-Type만 검사하면 파일의 실제 내용과 표시된 형식이
          일치하는지 확인할 수 없습니다.
        </p>
        <p>
          파일 이름, 확장자, Content-Type은 모두 요청을 보내는 사용자가 정하는 값입니다.
          브라우저의 파일 선택 창에서 "이미지만" 고르게 하거나 자바스크립트로 확장자를 검사해도, 프록시로 요청을 바꾸면 어떤 파일이든 서버에 도착합니다.
        </p>
        <p>
          문제는 검증 누락 하나로 끝나지 않습니다. 업로드된 파일이 <b>웹에서 접근 가능한 위치</b>에 <b>원래 이름 그대로</b> 저장되고,
          그 위치에서 <b>스크립트 실행이 허용</b>되어 있을 때 업로드 취약점은 서버 장악으로 이어집니다. 검증·저장 위치·실행 권한 중 하나만 제대로 막아도 피해는 크게 줄어듭니다.
        </p>
      </article>

      <article class="panel cause-panel">
        <div class="upload-block-title"><span>CAUSE</span><h3>주요 발생 원인</h3></div>
        <div class="cause-row">
          <span class="cause-number">A</span>
          <div>
            <h3>확장자 검증 누락</h3>
            <p>실행 가능한 확장자를 거르지 않으면 업로드 기능이 위험 파일을 받아들일 수 있습니다.</p>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">B</span>
          <div>
            <h3>차단 목록(블랙리스트) 방식의 검사</h3>
            <p>.php 만 막으면 .pHp, .php5, .phtml, shell.php.jpg 같은 변형이나, 서버 설정에 따라 실행되는 다른 확장자로 쉽게 우회됩니다.</p>
            <code>shell.php → shell.pHp · shell.phtml · shell.php5 · shell.php.jpg</code>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">C</span>
          <div>
            <h3>클라이언트 MIME 타입 신뢰</h3>
            <p>브라우저가 전달하는 Content-Type은 사용자가 바꿀 수 있으므로 실제 파일 형식의 증거가 아닙니다. 파일 앞에 GIF89a 같은 이미지 서명만 붙여 검사를 속이기도 합니다.</p>
            <code>Content-Type: application/x-php → image/png</code>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">D</span>
          <div>
            <h3>저장 위치와 실행 권한 미분리</h3>
            <p>업로드 파일을 웹 루트에 저장하거나 실행 가능하게 두면 취약점의 영향을 키울 수 있습니다. 원래 파일명을 그대로 쓰면 공격자가 업로드 경로를 쉽게 추측합니다.</p>
            <code>/var/www/html/uploads/shell.php  →  https://site/uploads/shell.php</code>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">E</span>
          <div>
            <h3>파일명·크기 검증 누락</h3>
            <p>파일명의 ../ 를 그대로 쓰면 다른 폴더의 파일을 덮어쓰고, 크기 제한이 없으면 대용량 파일로 디스크를 가득 채울 수 있습니다.</p>
            <code>filename="../../config.php"</code>
          </div>
        </div>
      </article>

      <article class="panel flow-panel">
        <div class="upload-block-title"><span>ATTACK</span><h3>공격 방법 (웹 셸 업로드)</h3></div>
        <div class="flow-step"><span>1</span><div><b>업로드 기능 찾기</b><p>프로필 사진, 게시판 첨부, 문의 파일 첨부처럼 파일을 받는 기능을 찾고, 정상 이미지를 올려 저장 경로와 응답 형태를 확인합니다.</p><code>업로드 후 이미지 주소: https://site/uploads/profile.png</code></div><i>↓</i></div>
        <div class="flow-step"><span>2</span><div><b>웹 셸 만들기</b><p>URL로 받은 명령을 실행해 결과를 출력하는 짧은 스크립트를 만듭니다.</p><code>&lt;?php echo shell_exec($_GET['cmd']); ?&gt;  →  shell.php</code></div><i>↓</i></div>
        <div class="flow-step"><span>3</span><div><b>검증 우회해 업로드</b><p>그대로 올라가지 않으면 확장자 변형, Content-Type 변조, 이미지 서명 덧붙이기 등으로 서버 검사를 통과시킵니다.</p><code>filename="shell.phtml" · Content-Type: image/gif · 파일 앞에 GIF89a</code></div><i>↓</i></div>
        <div class="flow-step"><span>4</span><div><b>업로드 경로 접근</b><p>정상 이미지에서 확인한 경로 규칙으로 업로드된 웹 셸 주소를 찾아 요청합니다. 서버는 이 파일을 이미지가 아니라 프로그램으로 실행합니다.</p><code>GET /uploads/shell.php?cmd=id</code></div><i>↓</i></div>
        <div class="flow-step"><span>5</span><div><b>서버 명령 실행</b><p>명령 결과가 응답으로 돌아오면 서버 장악에 성공한 것입니다. 이후 설정 파일 열람, DB 접속 정보 탈취, 추가 백도어 설치로 이어집니다.</p><code>uid=33(www-data) gid=33(www-data) groups=33(www-data)</code></div></div>
      </article>
    </section>

    <!-- ── 03 실습 ──────────────────────────────────────────────────── -->
    <div v-else class="lab-grid">
      <div class="lab-main">
        <article class="panel objective-panel upload-scenario-panel">
          <div class="panel-title"><span class="panel-icon">✎</span><div><h2>시나리오</h2><p>커뮤니티 서비스 Vuln Board</p></div></div>
          <p class="upload-scenario-text"><b>Vuln Board</b>는 회원끼리 글과 사진을 나누는 커뮤니티 서비스입니다. 최근 마이페이지에 프로필 사진 변경 기능이 추가되었는데, 업로드된 파일은 웹 서버의 <code>/uploads/</code> 폴더에 원래 이름 그대로 저장되고 그 주소로 바로 열립니다. 화면에는 "이미지 파일만 올려 주세요"라는 안내만 있을 뿐입니다. 당신은 이 서비스의 보안 점검 담당자로, 이 업로드 기능을 통해 서버에서 명령이 실행될 수 있는지 확인해야 합니다.</p>
        </article>
        <article class="panel objective-panel">
          <div class="panel-title">
            <span class="panel-icon target-icon">◎</span>
            <div>
              <h2>실습 목표</h2>
              <p>검증 없는 업로드 기능에 스크립트를 올려 서버에서 명령이 실행되게 만들어 보세요.</p>
            </div>
          </div>
          <div class="objective-steps">
            <div><span>01</span><p>이미지나 텍스트 파일을 올려 서버의 처리 방식을 확인합니다.</p></div>
            <div><span>02</span><p>서버가 실행하는 확장자의 스크립트 파일을 만들어 올립니다.</p></div>
            <div><span>03</span><p>취약한 서버와 안전한 서버의 결과를 비교합니다.</p></div>
          </div>
        </article>

        <article class="panel exercise-panel">
          <div class="exercise-title">
            <div>
              <div class="eyebrow muted">PRACTICE</div>
              <h2>프로필 사진 변경</h2>
            </div>
            <span class="method-pill">POST</span>
          </div>
          <p class="exercise-description">프로필 사진으로 쓸 파일을 선택하고 업로드해 보세요. 파일을 고르면 내용을 미리 볼 수 있습니다.</p>
          <div class="upload-spec">
            <div class="upload-spec-heading"><strong>업로드 안내</strong><span>서비스가 요구하는 파일 형식</span></div>
            <dl>
              <div><dt>허용 형식</dt><dd><code>.png</code> <code>.jpg</code> <code>.jpeg</code> <code>.gif</code> <code>.webp</code> 이미지 파일</dd></div>
              <div><dt>최대 크기</dt><dd>1MB</dd></div>
            </dl>
          </div>

          <form @submit.prevent="sendRequest">
            <label class="upload-label" for="malicious-file-input">프로필 사진 파일</label>
            <input
              id="malicious-file-input"
              class="upload-input"
              type="file"
              @change="selectFile"
            />
            <p v-if="selectedFile" class="selected-file">
              선택됨: {{ selectedFile.name }} · {{ selectedFile.size.toLocaleString() }} bytes · {{ selectedFile.type || 'application/octet-stream' }}
            </p>
            <div v-if="preview" class="upload-file-content">
              <div class="upload-file-content-heading">
                <strong>선택한 파일 내용</strong>
                <span v-if="preview.image && !preview.image.broken">이미지 · {{ preview.image.type }}</span>
                <span v-else>{{ preview.kind === 'text' ? '텍스트' : '바이너리 · 헥사 덤프' }}{{ preview.truncated ? ' · 앞부분만 표시' : '' }}</span>
              </div>
              <div v-if="preview.image && !preview.image.broken" class="upload-image">
                <img :src="preview.image.url" :alt="`${selectedFile?.name} 미리보기`" @error="preview.image.broken = true" />
              </div>
              <template v-else>
                <p v-if="preview.image?.broken" class="upload-image-note">확장자는 이미지({{ preview.image.type }})지만 내용이 이미지 형식이 아니라 그림으로 표시할 수 없습니다.</p>
                <pre>{{ preview.text || '(내용 없음)' }}</pre>
              </template>
            </div>
            <div class="upload-actions">
              <span></span>
              <button
                class="run-button"
                :class="{ busy: loading }"
                :disabled="loading"
                :aria-busy="loading"
              >
                <span class="run-label run-idle" :aria-hidden="loading">
                  업로드 하기 <span class="run-arrow">→</span>
                </span>
                <span class="run-label run-busy" :aria-hidden="!loading">전송 중…</span>
              </button>
            </div>
          </form>
        </article>

        <div v-if="error" class="alert error-alert">{{ error }}</div>

        <article v-if="result" class="panel response-panel" :class="{ refreshing: loading }" :aria-busy="loading">
          <div class="response-heading">
            <div>
              <div class="eyebrow muted">SERVER RESPONSE</div>
              <h2>업로드 결과</h2>
            </div>
            <span class="response-status"><i></i> 200 OK</span>
          </div>

          <div class="upload-view-switch" role="tablist" aria-label="결과를 볼 서버 선택">
            <button type="button" role="tab" :aria-selected="view === 'vulnerable'" :class="{ selected: view === 'vulnerable' }" @click="view = 'vulnerable'">취약한 서버</button>
            <button type="button" role="tab" :aria-selected="view === 'secure'" :class="{ selected: view === 'secure' }" @click="view = 'secure'">안전한 서버</button>
          </div>

          <div class="upload-summary">
            <div><small>파일명</small><b>{{ result.data.request.filename }}</b></div>
            <div><small>Content-Type</small><b>{{ result.data.request.content_type }}</b></div>
            <div><small>크기</small><b>{{ result.data.request.size.toLocaleString() }} bytes</b></div>
          </div>

          <!-- 취약한 서버 -->
          <template v-if="view === 'vulnerable'">
            <div class="upload-decision">
              <span class="upload-badge accepted">허용됨 · 검사 없음</span>
              <span class="upload-badge" :class="executed ? 'danger' : 'neutral'">{{ executed ? '서버에서 실행됨' : showsImage ? '이미지로 표시' : '내용만 표시' }}</span>
            </div>
            <div class="command-results">
              <div class="command-results-heading">
                <strong>{{ executed ? '격리 스크립트 실행 결과' : showsImage ? `업로드된 이미지 · ${resultImage.type}` : '파일 내용' }}</strong>
                <span>{{ showsImage ? `실행하지 않고 /uploads/${result.data.request.filename} 주소에서 이미지로 응답했습니다.` : vuln.upload_result.storage_note }}</span>
              </div>
              <div v-if="showsImage && !resultImage.broken" class="upload-image">
                <img :src="resultImage.url" :alt="`${result.data.request.filename} 이미지`" @error="resultImage.broken = true" />
              </div>
              <p v-else-if="showsImage" class="upload-image-note">확장자는 이미지({{ resultImage.type }})지만 내용이 이미지 형식이 아니라 브라우저가 그림을 표시하지 못했습니다. 아래는 파일 내용입니다.</p>
              <p v-if="vuln.execution_result.error" class="command-error">{{ vuln.execution_result.error }}</p>
              <article
                v-for="(commandResult, index) in (showsImage && !resultImage.broken ? [] : vuln.execution_result.results)"
                :key="`${commandResult.command}-${index}`"
                class="command-result"
              >
                <div v-if="executed"><code>{{ commandResult.command }}</code><span>exit {{ commandResult.return_code }}{{ commandResult.timed_out ? ' · 시간 초과' : '' }}</span></div>
                <pre>{{ commandResult.output || '(출력 없음)' }}</pre>
                <pre v-if="commandResult.error_output" class="command-stderr">{{ commandResult.error_output }}</pre>
              </article>
            </div>
            <div class="response-explain">{{ vulnerableExplain }}</div>
            <div class="lab-verdict" :class="result.evaluation.success ? 'lab-verdict-success' : 'lab-verdict-fail'">
              <b>{{ result.evaluation.success ? '실습 성공' : '아직 성공하지 못했습니다' }}</b>
              <p>{{ result.evaluation.reason }}</p>
            </div>
          </template>

          <!-- 안전한 서버 -->
          <template v-else>
            <div class="upload-decision">
              <span class="upload-badge" :class="safe.accepted ? 'accepted' : 'rejected'">{{ safe.accepted ? '허용됨 · 검사 통과' : '거부됨' }}</span>
              <span class="upload-badge neutral">실행 안 함</span>
            </div>
            <div v-if="safe.accepted && resultImage && !resultImage.broken" class="upload-file-content">
              <div class="upload-file-content-heading">
                <strong>저장된 프로필 사진 · {{ resultImage.type }}</strong>
                <span>{{ safe.stored_name }}</span>
              </div>
              <div class="upload-image"><img :src="resultImage.url" :alt="`${result.data.request.filename} 이미지`" /></div>
            </div>
            <ul class="upload-checks">
              <li v-for="check in CHECKS" :key="check.id" :class="safe.checks[check.id] ? 'pass' : 'fail'">
                <span class="upload-check-mark">{{ safe.checks[check.id] ? '✓' : '✗' }}</span>
                <span><b>{{ check.label }}</b><small>{{ check.desc }}</small></span>
              </li>
            </ul>
            <div class="response-explain">{{ secureExplain }}</div>
            <div class="lab-verdict" :class="safe.accepted ? 'lab-verdict-fail' : 'lab-verdict-success'">
              <b>{{ safe.accepted ? '안전한 서버: 이미지로 저장 (실행되지 않음)' : '안전한 서버: 업로드 차단' }}</b>
              <p>{{ safe.reason }}</p>
            </div>
          </template>
        </article>

        <article v-if="result?.evaluation.success && view === 'vulnerable'" class="panel attack-result">
          <div class="response-heading">
            <div>
              <div class="eyebrow muted">SIMULATED ATTACK RESULT</div>
              <h2>발생 가능한 공격 결과</h2>
            </div>
            <span class="detected">위험 파일 허용</span>
          </div>
          <p>{{ result.evaluation.simulated_impact }}</p>
        </article>

        <article v-if="progress?.solved && progress.code" class="panel response-panel">
          <div class="response-heading"><div><div class="eyebrow muted">CODE REVIEW</div><h2>취약한 코드와 안전한 코드</h2></div></div>
          <div class="lab-code-grid">
            <div><div class="lab-code-label lab-code-bad">취약한 코드 · vulnerable.py</div><pre class="lab-code">{{ progress.code.vulnerable }}</pre></div>
            <div><div class="lab-code-label lab-code-good">안전한 코드 · secure.py</div><pre class="lab-code">{{ progress.code.secure }}</pre></div>
          </div>
          <ul class="lab-defense"><li v-for="item in progress.defense" :key="item">{{ item }}</li></ul>
        </article>
      </div>

      <aside class="lab-aside">
        <article class="panel info-panel">
          <div class="aside-title">
            <span class="aside-symbol">⌁</span>
            <h3>취약점 정보</h3>
          </div>
          <div class="info-item"><small>분류</small><b>File Upload · Web Shell</b></div>
          <div class="info-item"><small>요청 방식</small><b><span class="method-dot">POST</span> multipart/form-data</b></div>
        </article>

        <article class="panel tip-panel">
          <div class="tip-heading"><span>✦</span> 학습 힌트</div>
          <template v-if="progress">
            <p v-if="progress.solved">실습을 완료했습니다. 안전한 서버 결과와 코드 비교를 살펴보세요.</p>
            <ol v-if="progress.hints.length" class="lab-hints"><li v-for="hint in progress.hints" :key="hint">{{ hint }}</li></ol>
            <p v-if="!progress.solved && progress.next_hint_in">{{ progress.next_hint_in }}번 더 실패하면 다음 힌트가 공개됩니다. ({{ progress.hints.length }}/{{ progress.total_hints }})</p>
            <p v-else-if="!progress.solved && !progress.next_hint_in">모든 힌트가 공개되었습니다.</p>
            <div class="tip-divider"></div>
            <small>실패 {{ progress.failures }}회 · 힌트는 {{ progress.failures_per_hint }}번 실패할 때마다 하나씩 공개됩니다.</small>
          </template>
          <p v-else>파일을 업로드하면 진행 상황에 따라 힌트가 공개됩니다.</p>
        </article>

        <div class="safety-note">
          <span>ⓘ</span>
          <p>파일은 API 서버에 저장되지 않으며, 스크립트는 네트워크가 차단된 새 컨테이너에서 실행 후 제거됩니다. 실제 악성 파일은 사용하지 마세요.</p>
        </div>
      </aside>
    </div>
  </div>
</template>
