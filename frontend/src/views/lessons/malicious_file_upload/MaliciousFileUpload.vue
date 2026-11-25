<script setup>
import { ref } from 'vue'

import '../sqli/sqli.css'
import './malicious-file-upload.css'

const API_PATH = '/api/lessons/malicious_file_upload/upload'
const SAMPLE_FILENAME = 'training.php'
const SAMPLE_SCRIPT = '<?php\necho "upload-lab-demo\\n";\necho shell_exec("ip a");\necho shell_exec("ls");\n?>'

const selectedFile = ref(null)
const showExample = ref(false)
const uploadCount = ref(0)
const maliciousScriptUploaded = ref(false)
const loading = ref(false)
const error = ref('')
const result = ref(null)
const activeSection = ref('intro')

const sections = [
  { id: 'intro', number: '01', label: '취약점 소개' },
  { id: 'cause', number: '02', label: '발생 원인' },
  { id: 'practice', number: '03', label: '실습' },
]

function selectFile(event) {
  selectedFile.value = event.target.files?.[0] || null
}

async function sendRequest() {
  if (!selectedFile.value) {
    error.value = '업로드할 파일을 선택해 주세요. 교육용 예시는 참고용으로 표시됩니다.'
    return
  }

  loading.value = true
  error.value = ''
  const fileToUpload = selectedFile.value

  try {
    const formData = new FormData()
    formData.append('file', fileToUpload)

    const response = await fetch(API_PATH, {
      method: 'POST',
      body: formData,
    })
    const body = await response.json()

    if (!response.ok || !body.ok) {
      throw new Error(body.error?.message || '업로드 요청을 처리하지 못했습니다.')
    }

    uploadCount.value += 1
    const submittedName = fileToUpload.name.toLowerCase()
    if (submittedName.endsWith('.php') || submittedName.endsWith('.sh')) {
      maliciousScriptUploaded.value = true
      showExample.value = false
    }

    result.value = {
      status: response.status,
      body,
    }
  } catch (requestError) {
    error.value = `${requestError.message} 백엔드 연결을 확인해 주세요.`
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="content lab-content file-upload-page">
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
        <h2>악성 파일 업로드 취약점이란?</h2>
        <p>
          파일 업로드 기능이 확장자, 실제 파일 형식, 크기와 저장 위치를 충분히 검증하지 않으면
          허용하지 않은 파일이 시스템에 들어올 수 있습니다.
        </p>
        <p>
          이 실습은 검증되지 않은 파일이 받아들여지는 상황을 재현합니다. <code>.php</code> 파일은 PHP로,
          그 외 파일은 Bash로 일회용 컨테이너에서 실행합니다.
        </p>
      </article>

      <div class="reading-cards">
        <article class="panel reading-card">
          <span class="reading-card-icon">⌕</span>
          <h3>무엇을 관찰하나요?</h3>
          <p>파일 이름과 확장자가 업로드 처리 결과에 어떻게 반영되는지 확인합니다.</p>
        </article>
        <article class="panel reading-card">
          <span class="reading-card-icon">◎</span>
          <h3>왜 주의해야 하나요?</h3>
          <p>위험한 파일이 웹에서 실행되거나 제공되면 서비스와 사용자에게 피해를 줄 수 있습니다.</p>
        </article>
      </div>

      <div class="reading-callout">
        <span>실습 범위</span>
        <p>
          업로드 파일은 프로젝트 파일과 DB에 접근할 수 없는 일회용 컨테이너에서 실행됩니다.
          외부 네트워크는 차단되며, CPU·메모리·프로세스·시간과 임시 저장 공간이 제한됩니다.
          실제 악성 파일은 업로드하지 마세요.
        </p>
      </div>
    </section>

    <section v-else-if="activeSection === 'cause'" class="reading-section">
      <article class="panel reading-hero">
        <div class="reading-kicker">02 · ROOT CAUSE</div>
        <h2>파일 이름이나 브라우저가 보낸 형식 정보만 신뢰하는 것이 원인입니다.</h2>
        <p>
          업로드 파일의 확장자나 Content-Type만 검사하면 파일의 실제 내용과 표시된 형식이
          일치하는지 확인할 수 없습니다.
        </p>
      </article>

      <article class="panel cause-panel">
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
            <h3>클라이언트 MIME 타입 신뢰</h3>
            <p>브라우저가 전달하는 Content-Type은 사용자가 바꿀 수 있으므로 실제 파일 형식의 증거가 아닙니다.</p>
          </div>
        </div>
        <div class="cause-row">
          <span class="cause-number">C</span>
          <div>
            <h3>저장 위치와 실행 권한 미분리</h3>
            <p>업로드 파일을 웹 루트에 저장하거나 실행 가능하게 두면 취약점의 영향을 키울 수 있습니다.</p>
          </div>
        </div>
      </article>

      <div class="reading-callout defense-callout">
        <span>안전한 처리</span>
        <p>
          허용 목록, 실제 파일 서명 검사, 크기 제한을 적용하고 업로드 파일은 웹 루트 밖에 저장해
          실행 권한을 제거합니다.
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
              <p>업로드된 예시 스크립트의 격리 실행 결과를 확인합니다.</p>
            </div>
          </div>
          <div class="objective-steps">
            <div><span>01</span><p>교육용 예시 파일을 선택합니다.</p></div>
            <div><span>02</span><p>필요하면 교육용 악성 파일 예시를 펼쳐 확인합니다.</p></div>
            <div><span>03</span><p>격리 컨테이너에서 스크립트가 실행된 결과를 확인합니다.</p></div>
          </div>
        </article>

        <article class="panel exercise-panel">
          <div class="exercise-title">
            <div>
              <div class="eyebrow muted">PRACTICE</div>
              <h2>파일 업로드</h2>
            </div>
            <span class="method-pill">POST</span>
          </div>
          <p class="exercise-description">
            서버에 올릴 파일을 가져와 업로드합니다.
          </p>

          <form @submit.prevent="sendRequest">
            <label class="upload-label" for="malicious-file-input">업로드할 파일</label>
            <input
              id="malicious-file-input"
              class="upload-input"
              type="file"
              @change="selectFile"
            />
            <p v-if="selectedFile" class="selected-file">
              선택됨: {{ selectedFile.name }} · {{ selectedFile.size.toLocaleString() }} bytes
            </p>
            <div class="upload-actions">
              <button
                v-if="uploadCount >= 2 && !maliciousScriptUploaded"
                type="button"
                class="text-button"
                :aria-expanded="showExample"
                aria-controls="malicious-file-example"
                @click="showExample = !showExample"
              >
                {{ showExample ? '교육용 악성 파일 예시 숨기기' : '교육용 악성 파일 예시 보기' }}
              </button>
              <button
                class="run-button"
                :class="{ busy: loading }"
                :disabled="loading"
                :aria-busy="loading"
              >
                <span class="run-label run-idle" :aria-hidden="loading">
                  업로드 요청 보내기 <span class="run-arrow">→</span>
                </span>
                <span class="run-label run-busy" :aria-hidden="!loading">전송 중…</span>
              </button>
            </div>
          </form>

          <div v-if="showExample && uploadCount >= 2 && !maliciousScriptUploaded" id="malicious-file-example" class="upload-example">
            <div class="upload-example-heading">
              <div>
                <div class="eyebrow muted">EXAMPLE SCRIPT</div>
                <h3>교육용 악성 파일 예시</h3>
              </div>
              <span class="file-extension">{{ SAMPLE_FILENAME }}</span>
            </div>
            <pre><code>{{ SAMPLE_SCRIPT }}</code></pre>
            <p>스크립트는 매 실행마다 생성되는 컨테이너 안에서 실행되며, 실행이 끝나면 컨테이너가 제거됩니다.</p>
          </div>
        </article>

        <div v-if="error" class="alert error-alert">{{ error }}</div>

        <article v-if="result" class="panel response-panel">
          <div class="response-heading">
            <div>
              <div class="eyebrow muted">SERVER RESPONSE</div>
              <h2>업로드 판정 결과</h2>
            </div>
            <span class="response-status"><i></i> {{ result.status }} OK</span>
          </div>
          <div class="upload-evaluation" :class="{ detected: result.body.evaluation.success }">
            {{ result.body.evaluation.reason }}
          </div>
          <div class="upload-summary">
            <div><small>파일명</small><b>{{ result.body.data.upload_result.filename }}</b></div>
            <div><small>확장자</small><b>{{ result.body.data.upload_result.extension }}</b></div>
            <div><small>처리 결과</small><b>{{ result.body.data.upload_result.accepted ? '허용됨' : '거부됨' }}</b></div>
          </div>
          <div class="command-results">
            <div class="command-results-heading">
              <strong>{{ result.body.data.execution_result.mode === 'display' ? '파일 내용' : '격리 스크립트 실행 결과' }}</strong>
              <span v-if="result.body.data.execution_result.mode === 'execute'">
                {{ result.body.data.execution_result.results.length }}개 실행
              </span>
            </div>
            <p v-if="result.body.data.execution_result.error" class="command-error">
              {{ result.body.data.execution_result.error }}
            </p>
            <article
              v-for="(commandResult, index) in result.body.data.execution_result.results"
              :key="`${commandResult.command}-${index}`"
              class="command-result"
            >
              <div v-if="result.body.data.execution_result.mode === 'execute'"><code>{{ commandResult.command }}</code><span>exit {{ commandResult.return_code }}</span></div>
              <pre>{{ commandResult.output || '(출력 없음)' }}</pre>
              <pre v-if="commandResult.error_output" class="command-stderr">{{ commandResult.error_output }}</pre>
            </article>
          </div>
        </article>

        <article v-if="result?.body.evaluation.success" class="panel attack-result">
          <div class="response-heading">
            <div>
              <div class="eyebrow muted">SIMULATED ATTACK RESULT</div>
              <h2>발생 가능한 공격 결과</h2>
            </div>
            <span class="detected">위험 파일 허용</span>
          </div>
          <p>{{ result.body.evaluation.simulated_impact }}</p>
        </article>
      </div>

      <aside class="lab-aside">
        <article class="panel info-panel">
          <div class="aside-title">
            <span class="aside-symbol">⌁</span>
            <h3>취약점 정보</h3>
          </div>
          <div class="info-item"><small>분류</small><b>File Upload</b></div>
          <div class="info-item"><small>요청 방식</small><b><span class="method-dot">POST</span> multipart/form-data</b></div>
        </article>

        <article class="panel tip-panel">
          <div class="tip-heading"><span>✦</span> 학습 힌트</div>
          <p>사용자는 보통 서버가 요구하는 파일만 올리지만 파일을 업로드에 실행시키는 모습을 생각해보세요.</p>
          <div class="tip-divider"></div>
          <small>파일은 API 서버에 저장되지 않으며 새 컨테이너에서 실행 후 제거됩니다.</small>
        </article>

        <div class="safety-note">
          <span>ⓘ</span>
          <p>실제 악성 파일은 사용하지 마세요.</p>
        </div>
      </aside>
    </div>
  </div>
</template>
