<script setup>
import { computed, ref } from 'vue'

import '../sqli/sqli.css'
import './http-injection.css'

const API_PATH = '/api/lessons/http_injection/get'

const firstName = ref('')
const lastName = ref('')
const loading = ref(false)
const error = ref('')
const result = ref(null)
const activeSection = ref('intro')
const showPackets = ref(false)

const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' },
]

const requestPreview = computed(() => {
  const target = [
    `firstname=${encodeURIComponent(firstName.value)}`,
    `lastname=${encodeURIComponent(lastName.value)}`,
  ].join('&')

  return {
    method: 'GET',
    target: `${API_PATH}?${target}`,
    version: 'HTTP/1.1',
    query_parameters: {
      firstname: firstName.value,
      lastname: lastName.value,
    },
    headers: {
      Host: 'vuln-lab.local',
      Accept: 'text/html',
    },
  }
})

function formatJson(data) {
  return JSON.stringify(data, null, 2)
}

function setNormalExample() {
  firstName.value = 'Ada'
  lastName.value = 'Lovelace'
}

function setHtmlExample() {
  firstName.value = '<h1>Injected</h1>'
  lastName.value = 'Visitor'
}

async function sendRequest() {
  loading.value = true
  error.value = ''

  try {
    const query = new URLSearchParams({
      firstname: firstName.value,
      lastname: lastName.value,
    })
    const response = await fetch(`${API_PATH}?${query.toString()}`)
    const body = await response.json()

    if (!response.ok || !body.ok) {
      throw new Error(body.error?.message || '요청을 처리하지 못했습니다.')
    }

    result.value = body
  } catch (requestError) {
    error.value = `${requestError.message} 백엔드 연결을 확인해 주세요.`
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="content lab-content http-injection-page">
    <div class="lab-heading">
      <div>
        <div class="eyebrow">
          <span class="eyebrow-dot"></span>
          HANDS-ON LAB
          <span class="slash">/</span>
          HTTP INJECTION
        </div>
        <h1>HTTP Injection - GET</h1>
        <p>GET으로 전달한 이름이 HTML 응답에 반사되는 과정을 확인합니다.</p>
      </div>
      <span class="lab-badge"><span></span> 초급 · 5분</span>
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

    <section v-if="activeSection === 'intro'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">01 · OVERVIEW</div>
        <h2>HTML Injection이란?</h2>
        <p>
          사용자가 URL의 GET 파라미터로 전달한 입력값을 웹 애플리케이션이 적절히 검증하거나 인코딩하지 않고 응답 페이지에 그대로 반사(출력)할 때 발생하는 웹 보안 취약점입니다.
        </p>
        <p>
          입력값에 HTML 태그가 포함되어 있으면 브라우저가 이를 일반 텍스트가 아닌 마크업 언어로 해석해 페이지의 레이아웃이나 표시 내용을 바꿀 수 있습니다.
        </p>
        <p>
          이 실습에서는 이름을 GET 파라미터로 전달하고 응답에 반사되는 결과를 확인합니다.
        </p>
      </article>

      <div class="reading-cards">
        <article class="panel reading-card">
          <span class="reading-card-icon">⌕</span>
          <h3>무엇을 관찰하나요?</h3>
          <p>
            일반 텍스트와 HTML 태그 입력의 응답 차이를 보고, 입력값이 페이지 표시 방식에 미치는 영향을 확인합니다.
          </p>
        </article>

        <article class="panel reading-card">
          <span class="reading-card-icon">◎</span>
          <h3>왜 주의해야 하나요?</h3>
          <p>
            패킷을 조작해 화면의 레이아웃이나 텍스트를 임의로 변경하여 사용자에게 잘못된 정보를 노출시킬 수 있습니다.
            특히 &lt;script&gt; 태그나 이벤트 핸들러(onload 등)가 차단되지 않는다면 스크립트 실행을 통한 세션 하이재킹 등으로 이어질 수 있습니다.

          </p>
        </article>
      </div>

      <div class="reading-callout">
        <span>실습 범위</span>
        <p>
          반사된 응답은 스크립트 실행을 차단한 sandbox iframe에서만 표시합니다. 이 실습은
          로컬 교육 환경에서만 사용하세요.
        </p>
      </div>
    </section>

    <section v-else-if="activeSection === 'cause'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">02 · ROOT CAUSE</div>
        <h2>사용자 입력 필터링의 부재와 HTTP 응답의 직접적인 결함</h2>
        <p>
          서버가 신뢰할 수 없는 사용자의 입력값(GET 파라미터)을 검증이나 이스케이프(Escape) 처리 없이 HTTP 응답의 HTML 문서 구조에 직접 결합하기 때문입니다.
        </p>
        <p>
          브라우저는 응답 HTML을 파싱하면서 입력값 속 태그와 속성을 페이지 요소로 해석할 수 있습니다.
          그 결과 의도하지 않은 마크업이 사용자에게 표시될 수 있습니다.
        </p>
        <p>
          URL 인코딩은 파라미터를 요청으로 전달하는 형식을 처리할 뿐, HTML 응답 문맥의 출력 인코딩을
          대신하지 않습니다. 응답을 만들 때 입력값을 HTML 문맥에 맞게 이스케이프해야 합니다.
        </p>
      </article>

      <article class="panel cause-panel">
        <div class="cause-row">
          <span class="cause-number">A</span>
          <div>
            <h3>응답의 HTML 삽입과 태그 인코딩의 부재</h3>
            <p>
              입력에서 &lt;를 "&amp;lt;"로, &gt;를 "&amp;gt;"로 변환(인코딩)하지 않고 원문 그대로 
              HTML 소스 코드에 삽입하면 브라우저가 이를 정상적인 웹 페이지 요소로 실행하게 됩니다.
            </p>
          </div>
        </div>

        <div class="cause-row">
          <span class="cause-number">B</span>
          <div>
            <h3>불완전한 입력값 검증 및 필터링</h3>
            <p>
              입력값에서 특정 문자열(&lt;script&gt; 등)만 치환하거나 제거하는 블랙리스트 방식을 사용할 경우, 
              다른 HTML 태그(&lt;h1&gt;, &lt;img&gt;, &lt;form&gt;, &lt;iframe&gt; 등)나 대소문자 변형, 
              URL 인코딩 우회 기법 등에 의해 필터링이 쉽게 무력화됩니다.
            </p>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">C</span>
          <div>
            <h3>GET 방식의 구조적 특성</h3>
            <p>
              GET 방식은 전송 데이터가 HTTP 요청 본문(Body)이 아닌 URL의 쿼리 스트링(?param=value)에 포함되기 때문에 
              공격자가 별도의 폼 제출 과정 없이 주소창의 파라미터 값만 악성 HTML 코드로 수정해 링크를 생성할 수 있습니다.
            </p>
          </div>
        </div>
      </article>

      <div class="reading-callout defense-callout">
        <span>안전한 처리</span>
        <p>
          HTML 출력 인코딩을 적용하고 프레임워크의 기본 이스케이프 기능을 유지합니다. 이
          모듈의 시큐어 비교 코드는 입력값을 HTML 엔티티로 변환합니다.
        </p>
      </div>
    </section>

    <div v-else class="lab-grid">
      <div class="lab-main">
        <article class="panel objective-panel">
          <div class="panel-title">
            <span class="panel-icon target-icon">◎</span>
            <div>
              <h2>실습 목표</h2>
              <p>GET 파라미터와 반사된 Welcome 응답을 비교합니다.</p>
            </div>
          </div>

          <div class="objective-steps">
            <div><span>01</span><p>이름을 입력하고 GET 요청을 보냅니다.</p></div>
            <div><span>02</span><p>요청·응답 패킷을 JSON으로 확인합니다.</p></div>
            <div><span>03</span><p>일반 입력과 HTML 태그 입력 결과를 비교합니다.</p></div>
          </div>
        </article>

        <article class="panel exercise-panel">
          <div class="exercise-title">
            <div>
              <div class="eyebrow muted">PRACTICE</div>
              <h2>HTML Injection - Reflected (URL)</h2>
            </div>
            <span class="method-pill">GET</span>
          </div>

          <p class="exercise-description">
            이름이 <code>firstname</code>, <code>lastname</code> 쿼리 파라미터로 전송됩니다.
          </p>

          <form @submit.prevent="sendRequest">
            <div class="http-name-fields">
              <label for="http-injection-firstname">
                First name
                <input
                  id="http-injection-firstname"
                  v-model="firstName"
                  autocomplete="off"
                  placeholder="예: Ada"
                />
              </label>

              <label for="http-injection-lastname">
                Last name
                <input
                  id="http-injection-lastname"
                  v-model="lastName"
                  autocomplete="off"
                  placeholder="예: Lovelace"
                />
              </label>
            </div>

            <div class="http-form-actions">
              <button
                class="run-button"
                :class="{ busy: loading }"
                :disabled="loading"
                :aria-busy="loading"
              >
                <span class="run-label run-idle" :aria-hidden="loading">
                  요청 보내기 <span class="run-arrow">→</span>
                </span>
                <span class="run-label run-busy" :aria-hidden="!loading">전송 중…</span>
              </button>
            </div>

            <div class="hint-row">
              <span>💡</span>
              <span>
                <button type="button" class="text-button" @click="setNormalExample">일반 입력</button>
                또는
                <button type="button" class="text-button" @click="setHtmlExample">HTML 태그 예시</button>
                로 결과를 비교하세요.
              </span>
            </div>
          </form>

          <button
            type="button"
            class="packet-toggle"
            :aria-expanded="showPackets"
            @click="showPackets = !showPackets"
          >
            {{ showPackets ? '요청·응답 패킷 숨기기' : '요청·응답 패킷 보기' }}
          </button>

          <div v-if="showPackets" class="request-preview">
            <div class="preview-label">요청 패킷 미리보기 · JSON</div>
            <pre>{{ formatJson(result?.data.request_packet || requestPreview) }}</pre>
          </div>
        </article>

        <div v-if="error" class="alert error-alert">{{ error }}</div>

        <article
          v-if="result && showPackets"
          class="panel response-panel"
          :class="{ refreshing: loading }"
          :aria-busy="loading"
        >
          <div class="response-heading">
            <div>
              <div class="eyebrow muted">SERVER RESPONSE</div>
              <h2>{{ showPackets ? '응답 패킷 · JSON' : '응답 결과' }}</h2>
            </div>
            <span class="response-status"><i></i> 200 OK</span>
          </div>

          <div class="http-evaluation" :class="{ detected: result.evaluation.success }">
            {{ result.evaluation.reason }}
          </div>
          <pre v-if="showPackets" class="http-response-json">{{ formatJson(result.data.response_packet) }}</pre>
          <div class="response-explain">HTML 응답 미리보기는 아래 격리 프레임에서 확인할 수 있습니다.</div>
        </article>

        <article v-if="result" class="panel response-panel">
          <div class="response-heading">
            <div>
              <div class="eyebrow muted">REFLECTED HTML</div>
              <h2>Welcome 응답 미리보기</h2>
            </div>
          </div>
          <iframe
            class="http-render-frame"
            sandbox=""
            title="HTML Injection 응답 미리보기"
            :srcdoc="result.data.rendered_html"
          ></iframe>
          <div class="response-explain">
            미리보기는 별도 sandbox iframe에서 렌더링되며 스크립트 실행과 폼 제출은 차단됩니다.
          </div>
        </article>
      </div>

      <aside class="lab-aside">
        <article class="panel info-panel">
          <div class="aside-title">
            <span class="aside-symbol">⌁</span>
            <h3>취약점 정보</h3>
          </div>
          <div class="info-item"><small>분류</small><b>HTML Injection</b></div>
          <div class="info-item"><small>요청 방식</small><b><span class="method-dot">GET</span> URL 반사형</b></div>
          <div class="info-item"><small>입력 파라미터</small><b>firstname · lastname</b></div>
        </article>

        <article class="panel tip-panel">
          <div class="tip-heading"><span>✦</span> 학습 힌트</div>
          <p>
            먼저 일반 이름(Steve, Rogers)으로 응답을 확인한 뒤, HTML 태그가 포함된 이름을 보내고 표시 결과를 비교해 보세요.
          </p>
          <div class="tip-divider"></div>
          <small>스크립트 실행은 격리 미리보기에서 차단됩니다.</small>
        </article>

        <div class="safety-note">
          <span>ⓘ</span>
          <p>교육용 로컬 환경에서만 사용하세요.</p>
        </div>
      </aside>
    </div>
  </div>
</template>
