
<script setup>
import { ref } from 'vue'
import '../sqli/sqli.css'
import './idor.css'
import '../lab-common.css'
const userId = ref(1)
const loading = ref(false)
const error = ref('')
const result = ref(null)
const responseStatus = ref('')
const responseBody = ref(null)
const failCount = ref(0)
const hintLevel = ref(0)
const activeSection = ref('intro')
const mode = ref('safe')
const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' }
]

async function runLab() {
  loading.value = true
  error.value = ''
  result.value = null
responseStatus.value = ''
responseBody.value = null

  try {
    const response = await fetch(
  mode.value === 'safe'
    ? `/api/labs/idor/profile/${userId.value}`
    : `/api/labs/idor/vulnerable/profile/${userId.value}`
    )

    const body = await response.json()

responseStatus.value = `${response.status} ${response.statusText}`
responseBody.value = body
    if (body.success === false) {
        failCount.value += 1
        hintLevel.value = Math.floor(failCount.value / 2)
    }

    if (!response.ok) {
      throw new Error(body.error || '조회 실패')
    }

    result.value = body
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="content lab-content">
    <div class="lab-heading">
  <div>
    <div class="eyebrow">
      <span class="eyebrow-dot"></span>
      HANDS-ON LAB / IDOR
    </div>
    <h1>IDOR</h1>
    <p>객체별 접근 권한 검증의 중요성을 확인합니다.</p>
  </div>
</div>

    <nav class="lesson-tabs">
      <button
        v-for="item in sections"
        :key="item.id"
        class="lesson-tab"
        :class="{ selected: activeSection === item.id }"
        :aria-pressed="activeSection === item.id"
        @click="activeSection = item.id"
      >
        <span>{{ item.number }}</span>
        {{ item.label }}
      </button>
    </nav>

    
<section v-if="activeSection === 'intro'" class="reading-section">
  <article class="panel reading-hero">
    <div class="reading-kicker">01 · OVERVIEW</div>
    <h2>IDOR란?</h2>

    <p>
      IDOR(Insecure Direct Object Reference)는 서버가 사용자 프로필,
      주문 내역, 문서 등의 객체에 대한 접근 권한을 제대로 검증하지
      않아 발생하는 웹 보안 취약점입니다. 웹 애플리케이션에서는
      각각의 데이터를 구분하기 위해 사용자 ID, 주문 번호 등의
      객체 식별자를 사용합니다.
    </p>

    <p>
      사용자가 정상적으로 로그인했더라도 모든 데이터에 접근할
      권한이 있는 것은 아닙니다. 서버가 요청된 객체의 소유자와
      현재 사용자의 접근 권한을 확인하지 않으면 다른 사용자의
      개인정보나 비공개 데이터가 노출될 수 있습니다.
    </p>

    <p>
      이 실습에서는 교육용 사용자 프로필 조회 기능을 통해
      객체별 접근 권한 검증이 적용된 안전한 방식과 검증이
      누락된 취약한 방식의 응답 차이를 비교합니다.
    </p>
  </article>

  <div class="reading-cards">
    <article class="panel reading-card">
      <span class="reading-card-icon" aria-hidden="true">⌕</span>
      <h3>무엇이 노출될 수 있나요?</h3>
      <p>
        사용자의 이름, 연락처, 이메일, 계정 정보, 주문 내역 등
        개인에게만 허용된 정보가 노출될 수 있습니다.
        서비스의 기능과 접근 권한 설정에 따라 개인정보 유출뿐만
        아니라 데이터의 무단 수정이나 삭제로 이어질 수 있습니다.
        이 실습에서는 사용자 프로필 정보의 노출 여부를 확인합니다.
      </p>
    </article>

    <article class="panel reading-card">
      <span class="reading-card-icon" aria-hidden="true">↗</span>
      <h3>왜 알아야 하나요?</h3>
      <p>
        사용자 인증(Authentication)과 접근 권한 검증
        (Authorization)은 서로 다른 보안 절차입니다.
        로그인 기능이 정상적으로 구현되어 있더라도 객체별
        접근 권한 검증이 누락되면 데이터가 노출될 수 있습니다.
        따라서 서버에서 요청마다 접근 권한을 검증하는
        안전한 개발 방법을 이해해야 합니다.
      </p>
    </article>
  </div>
</section>


    
<section v-else-if="activeSection === 'cause'" class="reading-section">
  <article class="panel reading-hero">
    <div class="reading-kicker">02 · ROOT CAUSE</div>
    <h2>객체별 접근 권한 검증 누락</h2>

    <p>
      IDOR 취약점은 서버가 사용자의 인증 여부만 확인하고
      요청된 객체에 대한 접근 권한을 검증하지 않을 때 발생합니다.
      데이터가 존재하는지 확인하는 과정과 사용자가 해당 데이터에
      접근할 권한이 있는지 확인하는 과정은 서로 구분해야 합니다.
    </p>

    <p>
      사용자 ID와 같은 객체 식별자는 데이터를 구분하기 위한
      값이며, 그 자체로 접근 권한을 증명하지 않습니다.
      따라서 서버는 요청된 객체와 현재 사용자의 권한 관계를
      반드시 확인해야 합니다.
    </p>
  </article>

  <article class="panel cause-panel">
    <div class="cause-row">
      <span class="cause-number">A</span>
      <div>
        <h3>객체별 접근 권한 검증 누락</h3>
        <p>
          서버가 요청된 데이터의 존재 여부만 확인하고
          현재 사용자가 해당 데이터에 접근할 권한이 있는지
          확인하지 않는 경우입니다.
        </p>
        <p>
          사용자 인증에 성공했더라도 다른 사용자의 데이터에
          접근할 권한까지 부여되는 것은 아닙니다.
          서버는 객체의 소유 관계와 사용자의 권한을 검증해야 합니다.
        </p>
      </div>
    </div>

    <div class="cause-row">
      <span class="cause-number">B</span>
      <div>
        <h3>사용자 입력값에 대한 과도한 신뢰</h3>
        <p>
          클라이언트에서 전달한 사용자 ID 등의 객체 식별자를
          서버가 별도의 권한 검증 없이 신뢰하는 경우입니다.
        </p>
        <p>
          입력값의 형식이 올바르고 데이터가 실제로 존재하더라도
          해당 데이터에 접근할 권한이 있다는 의미는 아닙니다.
          입력값 검증과 접근 권한 검증은 별도로 수행해야 합니다.
        </p>
      </div>
    </div>

    <div class="cause-row">
      <span class="cause-number">C</span>
      <div>
        <h3>인증과 인가의 구분 부족</h3>
        <p>
          인증은 사용자가 누구인지 확인하는 과정이며,
          인가는 해당 사용자가 특정 기능이나 데이터에
          접근할 수 있는지 판단하는 과정입니다.
        </p>
        <p>
          인증 기능만 구현하고 객체별 인가 절차를 생략하면
          정상적으로 로그인한 사용자에게도 허용되지 않은
          데이터가 노출될 수 있습니다.
        </p>
      </div>
    </div>
  </article>

  <article class="panel reading-hero">
    <div class="reading-kicker">03 · DEFENSE</div>
    <h2>안전한 처리 방법</h2>

    <p>
      서버에서 인증된 사용자의 신원을 확인하고 요청된 객체의
      소유 관계와 접근 권한을 검증해야 합니다.
      권한이 없는 요청은 차단하고 불필요한 개인정보가
      응답에 포함되지 않도록 처리해야 합니다.
    </p>

    <p>
      접근 권한 검증은 프론트엔드 화면이 아닌 백엔드에서
      수행해야 하며, 모든 객체 접근 요청에 일관되게
      적용되어야 합니다.
    </p>
  </article>
</section>


    <section v-else class="idor-practice-layout">
    <article class="panel idor-scenario">
  <div class="panel-title">
    <span class="panel-icon">
  <svg
    width="24"
    height="24"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.8"
    stroke-linecap="round"
    stroke-linejoin="round"
  >
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
    <path d="M14 2v6h6"/>
    <path d="M8 13h8"/>
    <path d="M8 17h8"/>
  </svg>
</span>
    <div>
      <h2>시나리오</h2>
      <p>사내 포털 vuln-lab.local</p>
    </div>
  </div>

  <p class="idor-scenario-text">
    <strong>vuln-lab.local</strong>은 직원들이 자신의
    프로필을 조회할 수 있는 사내 포털입니다.
    그러나 개발자가 객체별 접근 권한 검증을
    누락하면 다른 사용자의 개인정보가 노출될 수 있습니다.
    당신은 이 포털의 보안 점검 담당자로,
    안전한 방식과 취약한 방식의 조회 결과를 비교하여
    접근 권한 검증이 정상적으로 이루어지는지
    확인해야 합니다.
  </p>
</article>
  <article class="panel objective-panel idor-goal">
    <div class="panel-title">
      <span class="panel-icon target-icon">◎</span>
      <div>
        <h2>실습 목표</h2>
        <p>객체별 접근 권한 검증에 따른 조회 결과를 비교해 보세요.</p>
      </div>
    </div>

    <div class="objective-steps">
      <div>
        <span>01</span>
        <p>본인의 프로필을 조회합니다.</p>
      </div>
      <div>
        <span>02</span>
        <p>접근 권한 검증 방식을 비교합니다.</p>
      </div>
      <div>
        <span>03</span>
        <p>요청과 응답 결과를 확인합니다.</p>
      </div>
    </div>
  </article>

<aside class="lab-aside idor-info">
  <article class="panel info-panel">
    <div class="aside-title">
      <span class="aside-symbol">⌁</span>
      <h3>취약점 정보</h3>
    </div>

    <div class="info-item">
      <small>분류</small>
      <b>Broken Access Control</b>
    </div>

    <div class="info-item">
      <small>요청 방식</small>
      <b>
        <span class="method-dot">GET</span>
        HTTP GET
      </b>
    </div>

    <div class="info-item">
      <small>대상 기능</small>
      <b>사용자 프로필 조회</b>
    </div>
  </article>

  <article class="panel tip-panel">
  <div class="tip-heading">
    <span>✦</span> 학습 힌트
  </div>

  <p>실습 실패 횟수: {{ failCount }}회</p>

  <p v-if="hintLevel === 0">
    사용자 인증과 객체별 접근 권한 검증은
    서로 다른 보안 절차입니다.
  </p>

  <p v-else-if="hintLevel === 1">
    힌트 1. 인증과 인가의 차이를 생각해 보세요.
  </p>

  <p v-else-if="hintLevel === 2">
    힌트 2. 서버에서 객체별 접근 권한을
    검증하는지 확인해 보세요.
  </p>

  <p v-else>
    힌트 3. 요청한 객체의 소유자와
    현재 사용자를 비교하는 것이 중요합니다.
  </p>

    <hr />

    <p>
      실패 {{ failCount }}회 ·
      힌트는 2번 실패할 때마다 하나씩 공개됩니다.
    </p>
  </article>

  <div class="safety-note">
    <span>ⓘ</span>
    <p>이 실습은 로컬 교육 환경에서만 사용하세요.</p>
  </div>
</aside>
      <article class="idor-panel">
        <h2>사용자 프로필 조회 실습</h2>
        <p>현재 실습 사용자 ID: 1</p>
<select v-model="mode">
  <option value="safe">안전한 방식</option>
  <option value="vulnerable">취약한 방식</option>
</select>
        <input
          v-model.number="userId"
          type="number"
          min="1"
        />

        <button
          class="idor-button"
          @click="runLab"
          :disabled="loading"
        >
          {{ loading ? '조회 중...' : '프로필 조회' }}
        </button>

        <h3>요청 미리보기</h3>
        <pre>GET /api/labs/idor/{{ mode === 'safe' ? '' : 'vulnerable/' }}profile/{{ userId }}</pre>
        <div v-if="responseStatus">
    <h3>HTTP 응답</h3>
    <p>상태 코드: {{ responseStatus }}</p>

    <h3>응답 본문</h3>
    <pre>{{ JSON.stringify(responseBody, null, 2) }}</pre>
    </div>
<div v-if="responseBody && typeof responseBody.success === 'boolean'"
     class="idor-result-box"
     :class="responseBody.success ? 'idor-success' : 'idor-fail'">

    <h3>실습 결과</h3>

    <p v-if="responseBody.success" style="color: #205b43;">
        실습 성공
    </p>

    <p v-else style="color: #b91c1c;">
        실습 목표 미달성
    </p>
</div>
<div v-if="responseBody && responseBody.success === true"
     class="idor-secure-code">
    <h3>Secure Code</h3>

    <p>
        서버에서 현재 사용자와 요청한 객체의
        접근 권한을 검증해야 합니다.
    </p>

    <pre>if user_id != current_user_id:
    return jsonify(
        error="접근 권한이 없습니다."
    ), 403</pre>

    <p>
        실제 서비스에서는 인증된 세션을 기반으로
        객체별 접근 권한을 확인해야 합니다.
    </p>
</div>

        <p v-if="error" class="idor-error">
          {{ error }}
        </p>

        <div v-if="result">
          <h3>조회 결과</h3>
          <p>ID: {{ result.id }}</p>
          <p>계정: {{ result.account }}</p>
          <p>설명: {{ result.description }}</p>
        </div>
      </article>
    </section>
  </div>
</template>
<style scoped>
.idor-practice-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 325px;
  gap: 20px;
  align-items: start;
}

.idor-scenario {
  grid-column: 1;
  grid-row: 1;
  padding: 30px;
}

.idor-scenario-text {
  .idor-scenario-text {
  background: transparent !important;
  border: none !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  padding: 0 !important;
  margin-top: 20px;
  color: #222222;
  font-size: 16px;
  font-weight: 400;
  line-height: 1.8;
}
  margin-top: 20px;
  color: #607773;
  line-height: 1.9;
}

.idor-goal {
  grid-column: 1;
  grid-row: 2;
}

.idor-panel {
  grid-column: 1;
  grid-row: 3;
  margin-top: 0;
}

.idor-info {
  grid-column: 2;
  grid-row: 1 / 4;
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 0;
  background: transparent;
  border: none;
}

.tip-panel hr {
  border: 0;
  border-top: 1px solid #dce6df;
  margin: 16px 0;
}

@media (max-width: 1000px) {
  .idor-practice-layout {
    grid-template-columns: minmax(0, 1fr);
  }

  .idor-info {
    grid-column: 1;
    grid-row: 4;
  }
}
/* 취약점 소개 및 발생 원인 본문 통일 */
.reading-hero p,
.reading-card p,
.cause-row p,
.cause-item p,
.defense-callout p {
  color: #222222;
  font-size: 16px;
  font-weight: 400;
  line-height: 1.8;
}
</style>