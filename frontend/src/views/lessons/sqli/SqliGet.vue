<script setup>
import { computed, onMounted, ref } from 'vue'
import './sqli.css'
import '../lab-common.css'
import './sqli-lab.css'

const API = '/api/labs/sqli'

const activeSection = ref('intro')
const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' },
]

// ── 입력 도우미: 시작 → 붙일 구문 → 주석 조각을 골라 검색어를 조립한다 ──────────────
// users 테이블을 직접 조회하는 마지막 구문은 학습자가 완성하도록 도우미에 넣지 않는다.
const STARTS = [
  { id: 'title', label: '도서명', value: '싯다르타', desc: '판매 중인 도서명을 그대로 넣습니다. 정상 검색이 어떻게 동작하는지 먼저 확인할 때 씁니다.' },
  { id: 'quote', label: "' (따옴표)", value: "'", desc: "작은따옴표(')는 SQL 문자열 title = '…' 를 중간에 닫습니다. 그 뒤에 오는 글자는 데이터가 아니라 SQL 코드로 해석됩니다." },
]
const CLAUSES = [
  { id: 'none', label: '없음', value: '', desc: '아무 구문도 붙이지 않습니다. 따옴표만 보내면 문자열이 짝이 맞지 않아 SQL 문법 오류가 납니다.' },
  { id: 'or', label: "OR '1'='1'", value: " OR '1'='1'", desc: "OR '1'='1' 은 항상 참인 조건입니다. WHERE 조건이 무력화되어 도서명과 관계없이 모든 행이 조회됩니다." },
  { id: 'union', label: 'UNION SELECT 1,2,3,4', value: ' UNION SELECT 1,2,3,4', desc: 'UNION SELECT는 다른 SELECT 결과를 아래에 이어 붙입니다. 앞 쿼리와 컬럼 수가 같아야 하므로 숫자 개수를 바꿔 가며 컬럼 수를 알아냅니다.' },
  { id: 'tables', label: 'UNION … information_schema', value: ' UNION SELECT 1, table_name, table_rows, 4 FROM information_schema.tables WHERE table_schema = database()', desc: 'information_schema.tables에는 데이터베이스의 테이블 목록이 들어 있습니다. 어떤 테이블에 계정 정보가 있을지 찾을 때 씁니다.' },
]
const COMMENTS = [
  { id: 'none', label: '없음', value: '', desc: '주석을 붙이지 않습니다. 원래 쿼리의 마지막 따옴표(\')가 남아 문법 오류가 날 수 있습니다.' },
  { id: 'dash', label: '-- (주석)', value: ' -- ', desc: "-- 뒤는 주석으로 무시됩니다. 원래 쿼리에 남아 있던 마지막 따옴표(')를 지워 문법을 맞춥니다. MySQL에서는 -- 뒤에 공백이 있어야 합니다." },
  { id: 'hash', label: '# (주석)', value: ' #', desc: 'MySQL에서는 # 뒤도 주석입니다. -- 대신 쓸 수 있습니다.' },
]

const start = ref('title')
const clause = ref('none')
const comment = ref('none')
const query = ref('싯다르타')

const helperDisabled = computed(() => start.value !== 'quote')
const pieces = computed(() => {
  const list = [STARTS.find((s) => s.id === start.value)]
  if (!helperDisabled.value) {
    list.push(CLAUSES.find((c) => c.id === clause.value), COMMENTS.find((c) => c.id === comment.value))
  }
  return list
})

function compose() {
  const base = STARTS.find((s) => s.id === start.value).value
  if (helperDisabled.value) return base
  return base + CLAUSES.find((c) => c.id === clause.value).value + COMMENTS.find((c) => c.id === comment.value).value
}
function pickStart(id) { start.value = id; query.value = compose() }
function pickClause(id) { clause.value = id; query.value = compose() }
function pickComment(id) { comment.value = id; query.value = compose() }

const books = ref([])
const loading = ref(false)
const error = ref('')
const result = ref(null)
const secureResult = ref(null)
const view = ref('vulnerable')
const progress = ref(null)

function encodeQuery(value) { return encodeURIComponent(value) }

async function readJson(response) {
  try { return await response.json() } catch { return null }
}

async function request(path, name, trackProgress = true) {
  const body = await readJson(await fetch(`${path}?name=${encodeURIComponent(name)}`))
  if (!body) throw new Error('서버 응답을 해석하지 못했습니다.')
  if (trackProgress && body.progress) progress.value = body.progress
  if (!body.ok) throw new Error(body.error?.message || '요청을 처리하지 못했습니다.')
  return body
}

async function runLab() {
  // 이전 결과는 요청 중에도 화면에 남겨 깜빡임과 스크롤 점프를 막는다.
  loading.value = true
  error.value = ''
  try {
    // 같은 입력을 취약한 코드와 안전한 코드(파라미터 바인딩)에 함께 보내, 결과 화면에서 골라 볼 수 있게 한다.
    // 진행 상태(힌트·성공)는 취약한 코드 응답 기준이며, 실습 식별 쿠키가 먼저 정해지도록 순서대로 보낸다.
    const name = query.value
    const vulnerable = await request(`${API}/get`, name)
    const secure = await request(`${API}/secure/get`, name, false)
    result.value = vulnerable
    secureResult.value = secure
  } catch (err) {
    error.value = `${err.message}`
  } finally {
    loading.value = false
  }
}

function shown() {
  return view.value === 'secure' && secureResult.value ? secureResult.value : result.value
}

async function loadInitial() {
  try {
    const [bookRes, progressRes] = await Promise.all([fetch(`${API}/books`), fetch(`${API}/progress`)])
    const bookBody = await readJson(bookRes)
    const progressBody = await readJson(progressRes)
    if (!bookBody?.ok) throw new Error(bookBody?.error?.message || '도서 목록을 불러오지 못했습니다.')
    books.value = bookBody.data.books
    if (progressBody?.ok) progress.value = progressBody.data.progress
  } catch (err) {
    error.value = `${err.message} 백엔드와 데이터베이스 연결을 확인해 주세요.`
  }
}

onMounted(loadInitial)
</script>

<template>
  <div class="content lab-content lab-page">
    <div class="lab-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> HANDS-ON LAB <span class="slash">/</span> SQL INJECTION</div><h1>SQL Injection</h1><p>검색 요청에 포함된 입력값이 SQL 쿼리에 어떻게 반영되는지 확인합니다.</p></div></div>
    <nav class="lesson-tabs" aria-label="취약점 학습 섹션">
      <button v-for="item in sections" :key="item.id" class="lesson-tab" :class="{ selected: activeSection === item.id }" @click="activeSection = item.id">
        <span>{{ item.number }}</span>{{ item.label }}
      </button>
    </nav>

    <!-- ── 01 취약점 소개 ─────────────────────────────────────────────── -->
    <section v-if="activeSection === 'intro'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">01 · OVERVIEW</div>
        <h2>SQL Injection이란?</h2>
        <p>SQL Injection(SQL 삽입)은 애플리케이션이 사용자 입력을 SQL 문장에 안전하지 않게 포함할 때 발생하는 취약점입니다. 공격자는 입력값을 통해 데이터베이스가 해석하는 조건이나 명령의 의미를 바꿀 수 있습니다.</p>
        <p>
          웹 서비스의 검색, 로그인, 게시글 조회처럼 데이터베이스를 사용하는 거의 모든 기능이 대상이 됩니다.
          서버가 입력값을 SQL 문자열에 그대로 이어 붙이면, 데이터베이스는 어디까지가 개발자가 작성한 SQL이고 어디부터가 사용자가 보낸 값인지 구분하지 못합니다.
          그래서 입력에 섞인 작은따옴표(<code>'</code>), <code>OR</code>, <code>UNION</code>, 주석(<code>--</code>) 같은 문법이 개발자가 작성한 코드처럼 실행됩니다.
        </p>
        <p>
          공격 방식은 크게 세 가지로 나뉩니다.
          <b>In-band</b>는 공격 결과가 응답 화면에 그대로 나오는 방식으로, 오류 메시지로 구조를 알아내는 Error-based와 UNION으로 다른 테이블을 붙여 가져오는 UNION-based가 있습니다.
          <b>Blind</b>는 결과가 직접 보이지 않을 때 참/거짓에 따른 응답 차이(Boolean-based)나 응답 지연(Time-based)으로 데이터를 한 글자씩 추측합니다.
          <b>Out-of-band</b>는 DNS·HTTP 요청 같은 별도 통로로 데이터를 빼냅니다.
        </p>
        <p>
          OWASP Top 10 2021에서 Injection은 A03(3위)이었고, 2025에서는 A05(5위)로 분류됩니다. SQL Injection은 이 Injection 범주에 포함되는 대표 취약점입니다.
          한 줄의 취약한 쿼리만으로 같은 데이터베이스 안의 회원 정보, 결제 정보, 관리자 계정까지 노출될 수 있기 때문입니다.
        </p>
      </article>

      <div class="reading-cards">
        <article class="panel reading-card">
          <span class="reading-card-icon">⚠</span>
          <h3>왜 위험한가요?</h3>
          <p>
            <b>데이터 유출:</b> UNION SELECT로 검색 기능과 관계없는 회원 테이블의 아이디, 비밀번호, 이메일, 카드 정보를 한 번에 가져옵니다.<br />
            <b>인증 우회:</b> 로그인 쿼리의 조건을 <code>' OR '1'='1' -- </code>로 무력화해 비밀번호 없이 관리자로 로그인합니다.<br />
            <b>데이터 변조·삭제:</b> 쿼리 실행 권한이 넓으면 UPDATE, DELETE, DROP으로 가격·잔액을 바꾸거나 데이터를 지웁니다.<br />
            <b>서버 장악으로 확장:</b> DB 설정과 권한에 따라 파일 읽기·쓰기, 운영체제 명령 실행으로 이어집니다.<br />
            <b>2차 피해:</b> 유출된 비밀번호는 다른 사이트 로그인에 재사용되어(크리덴셜 스터핑) 피해가 번집니다.
          </p>
        </article>
        <article class="panel reading-card">
          <span class="reading-card-icon">⌕</span>
          <h3>실제 사례</h3>
          <p>
            <b>Heartland Payment Systems (2008):</b> 웹 애플리케이션의 SQL Injection으로 내부망에 침투해 악성코드를 심었고, 약 1억 3천만 건의 카드 정보가 유출되었습니다.<br />
            <b>Sony Pictures (2011):</b> 해커 그룹 LulzSec이 단순한 SQL Injection으로 평문 저장된 회원 계정 정보 약 100만 건을 빼냈다고 공개했습니다.<br />
            <b>TalkTalk (2015):</b> 방치된 옛 웹 페이지의 SQL Injection으로 약 15만 명의 개인정보가 유출되어, 영국 ICO로부터 40만 파운드의 과징금을 받았습니다.<br />
            <b>MOVEit Transfer (2023, CVE-2023-34362):</b> 파일 전송 솔루션의 SQL Injection 제로데이가 Cl0p 랜섬웨어 조직에 악용되어 전 세계 수천 개 기관의 데이터가 유출되었습니다.
          </p>
        </article>
      </div>
    </section>

    <!-- ── 02 발생 원인 ──────────────────────────────────────────────── -->
    <section v-else-if="activeSection === 'cause'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">02 · ROOT CAUSE</div>
        <h2>사용자 입력을 SQL 코드와 데이터로 구분하지 못하는 것이 원인입니다.</h2>
        <p>서버가 검색어를 SQL 문자열에 직접 이어 붙이면 입력값 안의 따옴표나 조건식이 단순한 데이터가 아니라 SQL 문법으로 해석될 수 있습니다.</p>
        <p>
          데이터베이스는 완성된 SQL 문자열 하나를 받아 처음부터 해석합니다.
          문자열이 만들어지는 순간 입력값은 이미 SQL 문장의 일부가 되었기 때문에, 데이터베이스 입장에서는 개발자가 쓴 <code>WHERE title = '</code>와 공격자가 넣은 <code>' UNION SELECT …</code>를 구분할 방법이 없습니다.
        </p>
        <p>
          게다가 대부분의 웹 애플리케이션은 하나의 DB 계정으로 여러 테이블에 접근합니다.
          그래서 도서 검색처럼 사소해 보이는 기능 하나의 취약점이 같은 데이터베이스에 있는 회원 테이블 전체의 노출로 이어집니다.
        </p>
      </article>

      <article class="panel cause-panel">
        <div class="sqli-block-title"><span>CAUSE</span><h3>주요 발생 원인</h3></div>
        <div class="cause-row"><span class="cause-number">A</span><div><h3>문자열 직접 결합</h3><p>입력값이 쿼리의 일부가 되어 조회 조건을 바꿀 수 있습니다. f-string, + 연산, format()으로 SQL을 만드는 모든 코드가 해당됩니다.</p><code>f"SELECT … FROM books WHERE title = '{name}'"</code></div></div>
        <div class="cause-row"><span class="cause-number">B</span><div><h3>입력값 필터링에 의존</h3><p>특정 문자만 차단하는 검증은 우회될 수 있으며, 입력을 SQL 코드로 해석하는 근본 원인을 해결하지 못합니다. 대소문자 섞기, 주석 삽입, 인코딩으로 키워드 필터를 쉽게 피합니다.</p><code>UnIoN/**/SeLeCt  ·  %27  ·  0x61646d696e</code></div></div>
        <div class="cause-row"><span class="cause-number">C</span><div><h3>상세한 DB 오류 메시지 노출</h3><p>SQL 문법 오류나 컬럼 수 불일치 메시지를 그대로 화면에 보여 주면, 공격자는 오류를 보며 쿼리 구조를 하나씩 알아냅니다.</p><code>The used SELECT statements have a different number of columns</code></div></div>
        <div class="cause-row"><span class="cause-number">D</span><div><h3>과도한 DB 권한과 평문 저장</h3><p>검색 기능용 DB 계정이 회원 테이블과 information_schema까지 읽을 수 있고, 비밀번호가 해시 없이 저장되어 있으면 한 번의 주입으로 피해가 최대가 됩니다.</p></div></div>
      </article>

      <article class="panel flow-panel">
        <div class="sqli-block-title"><span>ATTACK</span><h3>공격 방법 (UNION-based)</h3></div>
        <div class="flow-step"><span>1</span><div><b>취약 지점 찾기</b><p>검색어에 작은따옴표 하나를 넣어 봅니다. SQL 문법 오류가 나거나 결과가 이상해지면, 입력이 SQL 문장 안에 그대로 들어간다는 뜻입니다.</p><code>name='  →  WHERE title = '''  →  SQL syntax error</code></div><i>↓</i></div>
        <div class="flow-step"><span>2</span><div><b>조건 우회 확인</b><p>따옴표로 문자열을 닫고 항상 참인 조건을 붙인 뒤, 나머지는 주석으로 지웁니다. 검색어와 관계없이 모든 행이 나오면 주입이 성공한 것입니다.</p><code>' OR '1'='1' --   →  WHERE title = '' OR '1'='1' -- '</code></div><i>↓</i></div>
        <div class="flow-step"><span>3</span><div><b>컬럼 수 알아내기</b><p>UNION은 앞뒤 SELECT의 컬럼 수가 같아야 합니다. ORDER BY 번호를 늘리거나 UNION SELECT에 값을 하나씩 추가하며 오류가 사라지는 지점을 찾습니다.</p><code>' ORDER BY 4 --   ·  ' UNION SELECT 1,2,3,4 -- </code></div><i>↓</i></div>
        <div class="flow-step"><span>4</span><div><b>테이블과 컬럼 이름 알아내기</b><p>information_schema에는 데이터베이스의 테이블·컬럼 목록이 들어 있습니다. 이를 UNION으로 조회해 회원 정보가 담긴 테이블을 찾습니다.</p><code>' UNION SELECT 1, table_name, column_name, 4 FROM information_schema.columns WHERE table_schema = database() -- </code></div><i>↓</i></div>
        <div class="flow-step"><span>5</span><div><b>데이터 탈취</b><p>찾아낸 테이블의 컬럼을 화면에 출력되는 자리(title, author 등)에 맞춰 넣으면, 도서 검색 결과에 회원 계정과 비밀번호가 섞여 나옵니다.</p><code>' UNION SELECT id, account, password, email FROM users -- </code></div></div>
      </article>
    </section>

    <!-- ── 03 실습 ──────────────────────────────────────────────────── -->
    <div v-else class="lab-grid">
      <div class="lab-main">
        <article class="panel objective-panel sqli-scenario-panel">
          <div class="panel-title"><span class="panel-icon">✎</span><div><h2>시나리오</h2><p>온라인 서점 Vuln Books</p></div></div>
          <p class="sqli-scenario-text">작은 온라인 서점 <b>Vuln Books</b>는 회원 정보(<code>users</code>)와 도서 목록(<code>books</code>)을 같은 데이터베이스에 저장합니다. 누구나 로그인 없이 쓸 수 있는 도서 검색 기능은 개발 일정에 쫓겨 입력값 검증 없이 급하게 만들어졌습니다. 당신은 이 서점의 보안 점검을 맡은 모의해킹 담당자로, 검색창 하나만으로 회원 계정과 비밀번호가 새어 나갈 수 있는지 확인해야 합니다.</p>
        </article>
        <article class="panel objective-panel"><div class="panel-title"><span class="panel-icon target-icon">◎</span><div><h2>실습 목표</h2><p>도서 검색 기능을 이용해 users 테이블의 계정과 비밀번호를 조회해 보세요.</p></div></div><div class="objective-steps"><div><span>01</span><p>판매 중인 도서명으로 정상 검색을 해 봅니다.</p></div><div><span>02</span><p>따옴표와 SQL 구문을 넣어 실행된 SQL의 변화를 확인합니다.</p></div><div><span>03</span><p>UNION으로 users 테이블의 데이터를 가져옵니다.</p></div></div></article>

        <article class="panel exercise-panel">
          <div class="exercise-title"><div><div class="eyebrow muted">BOOK STORE</div><h2>판매 중인 도서</h2></div><span class="sqli-count">books · {{ books.length }}권</span></div>
          <p class="exercise-description">아래는 현재 판매 중인 도서명입니다. 도서 검색에서 도서명을 입력해 결과를 확인해보세요.(정확히 입력해야 조회됩니다.)</p>
          <ul class="sqli-catalog">
            <li v-for="book in books" :key="book.id" class="sqli-book">{{ book.title }}</li>
          </ul>
        </article>

        <article class="panel exercise-panel">
          <div class="exercise-title"><div><div class="eyebrow muted">PRACTICE</div><h2>도서 검색</h2></div><span class="method-pill">GET</span></div>
          <p class="exercise-description">검색창에 도서명을 입력하고 검색을 눌러 보세요. 입력 도우미에서 조각을 고르면 검색어가 자동으로 만들어집니다.</p>
          <details class="sqli-builder">
            <summary class="sqli-builder-head"><b>입력 도우미</b><small>설명과 입력 조각 보기 · 선택한 조각은 검색어에 반영됩니다.</small><span class="sqli-builder-toggle" aria-hidden="true"></span></summary>
            <div class="sqli-builder-row"><span>① 시작</span><div class="sqli-chips">
              <button v-for="item in STARTS" :key="item.id" type="button" class="sqli-chip" :class="{ selected: start === item.id }" @click="pickStart(item.id)">{{ item.label }}</button>
            </div></div>
            <div class="sqli-builder-row"><span>② 붙일 구문</span><div class="sqli-chips">
              <button v-for="item in CLAUSES" :key="item.id" type="button" class="sqli-chip" :class="{ selected: !helperDisabled && clause === item.id }" :disabled="helperDisabled" @click="pickClause(item.id)">{{ item.label }}</button>
              <small v-if="helperDisabled" class="sqli-chip-note">' (따옴표)를 고르면 선택할 수 있습니다.</small>
            </div></div>
            <div class="sqli-builder-row"><span>③ 주석 처리</span><div class="sqli-chips">
              <button v-for="item in COMMENTS" :key="item.id" type="button" class="sqli-chip" :class="{ selected: !helperDisabled && comment === item.id }" :disabled="helperDisabled" @click="pickComment(item.id)">{{ item.label }}</button>
              <small v-if="helperDisabled" class="sqli-chip-note">' (따옴표)를 고르면 선택할 수 있습니다.</small>
            </div></div>
            <ul class="sqli-pieces"><li v-for="piece in pieces" :key="piece.id">{{ piece.desc }}</li></ul>
          </details>

          <form @submit.prevent="runLab">
            <label for="search-query">도서명</label>
            <div class="input-row"><input id="search-query" v-model="query" placeholder="예: 싯다르타" autocomplete="off" spellcheck="false" maxlength="200" /><button class="run-button" :class="{ busy: loading }" :disabled="loading" :aria-busy="loading"><span class="run-label run-idle" :aria-hidden="loading">검색 <span class="run-arrow">→</span></span><span class="run-label run-busy" :aria-hidden="!loading">검색 중…</span></button></div>
          </form>
        </article>

        <div v-if="error" class="alert error-alert">{{ error }}</div>

        <article v-if="result" class="panel response-panel" :class="{ refreshing: loading }" :aria-busy="loading">
          <div class="response-heading"><div><div class="eyebrow muted">SERVER RESPONSE</div><h2>조회 결과</h2></div><span class="response-status" :class="{ 'lab-status-error': shown().data.db_error }"><i></i> {{ shown().data.db_error ? 'SQL Error' : '200 OK' }}</span></div>

          <div class="sqli-view-switch" role="tablist" aria-label="결과를 볼 코드 선택">
            <button type="button" role="tab" :aria-selected="view === 'vulnerable'" :class="{ selected: view === 'vulnerable' }" @click="view = 'vulnerable'">취약한 코드</button>
            <button type="button" role="tab" :aria-selected="view === 'secure'" :class="{ selected: view === 'secure' }" @click="view = 'secure'">안전한 코드</button>
          </div>

          <div class="sqli-block-label">보낸 요청</div>
          <div class="request-preview sqli-sent-request"><code><span>GET</span> {{ API }}{{ view === 'secure' && secureResult ? '/secure/get' : '/get' }}?name={{ encodeQuery(shown().data.name) }}</code></div>

          <div class="sqli-block-label">실행된 SQL <small v-if="view === 'secure' && secureResult">입력값은 :name 자리에 데이터로만 전달됩니다</small></div>
          <pre class="sqli-executed">{{ shown().data.sql }}</pre>

          <div v-if="shown().data.db_error" class="sqli-db-error"><b>Database Error</b><code>{{ shown().data.db_error }}</code></div>
          <template v-else>
            <div class="result-summary">{{ shown().data.rows.length }}개의 행이 반환되었습니다.<span v-if="shown().data.injected.some(Boolean)" class="detected">books 테이블에 없는 행 포함</span></div>
            <div v-if="shown().data.rows.length" class="sqli-table-wrap">
              <table class="sqli-table">
                <thead><tr><th v-for="column in shown().data.columns" :key="column">{{ column }}</th></tr></thead>
                <tbody>
                  <tr v-for="(row, index) in shown().data.rows" :key="index" :class="{ injected: shown().data.injected[index] }">
                    <td v-for="(cell, cellIndex) in row" :key="cellIndex">{{ cell === null ? 'NULL' : cell }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </template>

          <div class="lab-verdict" :class="shown().evaluation.success ? 'lab-verdict-success' : 'lab-verdict-fail'">
            <b v-if="view === 'secure' && secureResult">{{ shown().evaluation.success ? '안전한 코드에서도 노출됨' : '안전한 코드: 주입되지 않음' }}</b>
            <b v-else>{{ shown().evaluation.success ? '실습 성공' : '아직 성공하지 못했습니다' }}</b>
            <p v-if="view === 'secure' && secureResult && !shown().evaluation.success">안전한 코드는 같은 입력 전체를 하나의 도서명 문자열로 취급했습니다. 그런 이름의 도서가 없으므로 아무 행도 조회되지 않고, users 테이블에도 접근하지 않습니다.</p>
            <p v-else>{{ shown().evaluation.reason }}</p>
          </div>
        </article>

        <article v-if="result?.evaluation.success && view === 'vulnerable'" class="panel sqli-attack-result">
          <div class="response-heading">
            <div>
              <div class="eyebrow muted">SIMULATED ATTACK RESULT</div>
              <h2>발생 가능한 공격 결과</h2>
            </div>
            <span class="detected">계정 정보 유출</span>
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
        <article class="panel info-panel"><div class="aside-title"><span class="aside-symbol">⌁</span><h3>취약점 정보</h3></div><div class="info-item"><small>분류</small><b>Injection · UNION-based</b></div><div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> URL 쿼리스트링</b></div><div class="info-item"><small>검색 대상</small><b>books (id, title, author, price)</b></div><div class="info-item"><small>탈취 목표</small><b>users 테이블</b></div></article>
        <article class="panel tip-panel">
          <div class="tip-heading"><span>✦</span> 학습 힌트</div>
          <template v-if="progress">
            <p v-if="progress.solved">실습을 완료했습니다. 안전한 코드 비교와 코드 리뷰를 살펴보세요.</p>
            <ol v-if="progress.hints.length" class="lab-hints"><li v-for="hint in progress.hints" :key="hint">{{ hint }}</li></ol>
            <p v-if="!progress.solved && progress.next_hint_in">{{ progress.next_hint_in }}번 더 실패하면 다음 힌트가 공개됩니다. ({{ progress.hints.length }}/{{ progress.total_hints }})</p>
            <p v-else-if="!progress.solved && !progress.next_hint_in">모든 힌트가 공개되었습니다.</p>
            <div class="tip-divider"></div><small>실패 {{ progress.failures }}회 · 힌트는 {{ progress.failures_per_hint }}번 실패할 때마다 하나씩 공개됩니다.</small>
          </template>
          <p v-else>검색 요청을 보내면 진행 상황에 따라 힌트가 공개됩니다.</p>
        </article>
        <div class="safety-note"><span>ⓘ</span><p>이 실습은 로컬 교육용 books·users 테이블만 대상으로 합니다. 다른 실습 테이블, 여러 문장(;), 지연·파일 함수는 차단됩니다.</p></div>
      </aside>
    </div>
  </div>
</template>
