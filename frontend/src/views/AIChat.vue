<template>
  <div class="page chat-page">
    <section class="chat card">
      <!-- 头部 -->
      <header class="chat-head">
        <div class="bot">
          <span class="bot-avatar">
            <el-icon><MagicStick /></el-icon>
          </span>
          <div>
            <strong>会议室 AI 助手</strong>
            <span class="state">
              <i class="dot" :class="{ busy: streaming }"></i>
              {{ streaming ? '正在思考…' : '在线，随时为你解答' }}
            </span>
          </div>
        </div>

        <el-button text :icon="Delete" @click="clearChat" :disabled="streaming">
          清空对话
        </el-button>
      </header>

      <!-- 消息区 -->
      <div ref="scrollRef" class="messages" v-loading="booting">
        <!-- 欢迎屏 -->
        <div v-if="!messages.length" class="welcome">
          <div class="welcome-icon">
            <el-icon><MagicStick /></el-icon>
          </div>
          <h2>你好，我是会议室助手</h2>
          <p>告诉我开会的人数和时间，我会查找空房，等你确认后再提交预约。</p>

          <div class="suggestions">
            <button
              v-for="item in suggestions"
              :key="item"
              class="suggestion"
              @click="send(item)"
            >
              {{ item }}
            </button>
          </div>
        </div>

        <!-- 消息 -->
        <div
          v-for="msg in messages"
          :key="msg.id"
          class="row"
          :class="msg.role"
        >
          <el-avatar v-if="msg.role === 'assistant'" :size="32" class="row-avatar">
            <el-icon><MagicStick /></el-icon>
          </el-avatar>

          <div class="bubble-wrap">
            <!-- 工具调用过程 -->
            <div v-if="msg.tools?.length" class="tools">
              <div
                v-for="(tool, index) in msg.tools"
                :key="index"
                class="tool"
                :class="tool.status"
              >
                <el-icon class="tool-icon">
                  <Loading v-if="tool.status === 'running'" />
                  <CircleCheck v-else />
                </el-icon>
                <span class="tool-label">
                  {{ tool.status === 'running' ? `正在${tool.label}…` : tool.label }}
                </span>
                <span v-if="tool.preview" class="tool-preview">{{ tool.preview }}</span>
              </div>
            </div>

            <div class="bubble" :class="{ error: msg.error }">
              <template v-if="msg.role === 'assistant'">
                <div
                  v-if="msg.content"
                  class="markdown"
                  v-html="renderMarkdown(msg.content)"
                ></div>
                <span v-else-if="!msg.error && streaming" class="typing">
                  <i></i><i></i><i></i>
                </span>
                <span v-if="msg.error" class="error-text">{{ msg.error }}</span>
              </template>

              <template v-else>{{ msg.content }}</template>
            </div>
          </div>

          <el-avatar v-if="msg.role === 'user'" :size="32" class="row-avatar user">
            {{ userInitial }}
          </el-avatar>
        </div>
      </div>

      <!-- 输入区 -->
      <footer class="composer">
        <el-input
          v-model="input"
          type="textarea"
          :autosize="{ minRows: 1, maxRows: 5 }"
          resize="none"
          placeholder="输入问题，Enter 发送，Shift + Enter 换行"
          @keydown.enter.exact.prevent="send()"
          @keydown.enter.shift.stop
        />

        <div class="composer-actions">
          <el-button
            v-if="streaming"
            type="danger"
            plain
            round
            @click="stop"
          >
            停止
          </el-button>
          <el-button
            type="primary"
            round
            :disabled="!input.trim() || streaming"
            @click="send()"
          >
            <el-icon><Promotion /></el-icon>
            <span>发送</span>
          </el-button>
        </div>
      </footer>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { Delete } from '@element-plus/icons-vue'

import { chatStreamApi } from '@/api/ai'
import { currentUser } from '@/utils/user'

// breaks: true —— 让模型输出里的单个换行也变成 <br>，否则整段挤在一起
marked.setOptions({ breaks: true, gfm: true })

const scrollRef = ref()
const input = ref('')
const messages = ref([])
const streaming = ref(false)
const booting = ref(false)

let controller = null
let seed = 0

const userInitial = computed(() =>
  (currentUser.name || currentUser.username || 'U').slice(0, 1)
)

const suggestions = [
  '明天下午三点，4 个人开会，开一小时',
  '现在有哪些会议室开放？',
  'C1102 路演厅有哪些设备？',
  '已通过的预约能取消吗？',
  '预约时间有什么限制？'
]

function renderMarkdown(text) {
  return DOMPurify.sanitize(marked.parse(text || ''))
}

function scrollToBottom() {
  nextTick(() => {
    const el = scrollRef.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

function push(role, content = '', extra = {}) {
  const msg = { id: ++seed, role, content, tools: [], error: '', ...extra }
  messages.value.push(msg)
  scrollToBottom()
  return messages.value[messages.value.length - 1]
}

async function send(text) {
  const content = (text ?? input.value).trim()
  if (!content || streaming.value) return

  input.value = ''
  push('user', content)
  const reply = push('assistant')

  streaming.value = true
  controller = new AbortController()

  try {
    // 只把 user / assistant 的历史发给后端，工具过程不参与
    const history = messages.value
      .filter((m) => m.id !== reply.id && (m.role === 'user' || m.content))
      .map((m) => ({ role: m.role, content: m.content }))

    await chatStreamApi({
      messages: history,
      signal: controller.signal,
      onEvent({ event, data }) {
        if (event === 'token') {
          reply.content += data.content || ''
          scrollToBottom()
        } else if (event === 'tool_start') {
          reply.tools.push({
            name: data.name,
            label: data.label || data.name,
            status: 'running',
            preview: ''
          })
          scrollToBottom()
        } else if (event === 'tool_end') {
          const tool = [...reply.tools].reverse().find((item) => item.status === 'running')
          if (tool) {
            tool.status = 'done'
            tool.preview = data.preview || ''
          }
          scrollToBottom()
        } else if (event === 'done') {
          if (data.content) reply.content = data.content
        } else if (event === 'error') {
          reply.error = data.message || 'AI 服务出错'
        }
      }
    })
  } catch (err) {
    if (err.name === 'AbortError') {
      reply.content = reply.content || '（已停止）'
    } else {
      reply.error = err.message || '请求失败'
    }
  } finally {
    streaming.value = false
    controller = null
    // 工具还在转圈的，统一标记成完成，避免界面一直转
    reply.tools.forEach((tool) => {
      if (tool.status === 'running') tool.status = 'done'
    })
    scrollToBottom()
  }
}

function stop() {
  controller?.abort()
}

function clearChat() {
  messages.value = []
  input.value = ''
}

onMounted(() => {
  booting.value = false
  scrollToBottom()
})
</script>

<style scoped>
.chat-page {
  height: calc(100vh - 66px - 52px);
  min-height: 540px;
}

.chat {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* ---------------- 头部 ---------------- */
.chat-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 20px;
  border-bottom: 1px solid var(--ink-100);
  background:
    radial-gradient(320px 120px at 8% 0%, #eef2ff, transparent 70%),
    #fff;
}

.bot {
  display: flex;
  align-items: center;
  gap: 12px;
}

.bot-avatar {
  width: 40px;
  height: 40px;
  display: grid;
  place-items: center;
  font-size: 19px;
  color: #fff;
  border-radius: 13px;
  background: linear-gradient(135deg, var(--brand-600), var(--accent));
  box-shadow: 0 12px 26px -14px rgba(79, 70, 229, 0.9);
}

.bot strong {
  display: block;
  font-size: 14px;
}

.state {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  color: #059669;
}

.state .dot {
  background: #10b981;
  box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.15);
}

.state .dot.busy {
  background: #f59e0b;
  box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.16);
  animation: pulse 1.2s ease infinite;
}

@keyframes pulse {
  50% {
    opacity: 0.45;
  }
}

/* ---------------- 消息区 ---------------- */
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px 26px 10px;
  background:
    radial-gradient(600px 300px at 100% 0%, #f7f9ff 0%, transparent 60%),
    #fcfdff;
  scroll-behavior: smooth;
}

.welcome {
  max-width: 520px;
  margin: 6vh auto 0;
  text-align: center;
}

.welcome-icon {
  width: 64px;
  height: 64px;
  margin: 0 auto 18px;
  display: grid;
  place-items: center;
  font-size: 28px;
  color: #fff;
  border-radius: 20px;
  background: linear-gradient(135deg, var(--brand-600), var(--accent));
  box-shadow: 0 22px 44px -22px rgba(79, 70, 229, 0.9);
}

.welcome h2 {
  margin: 0 0 8px;
  font-size: 20px;
  letter-spacing: -0.015em;
}

.welcome p {
  margin: 0 0 22px;
  font-size: 13px;
  color: var(--ink-500);
}

.suggestions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
}

.suggestion {
  padding: 9px 15px;
  border-radius: 999px;
  border: 1px solid var(--ink-200);
  background: #fff;
  color: var(--ink-700);
  font-size: 12.5px;
  cursor: pointer;
  transition: all 0.16s ease;
  font-family: inherit;
}

.suggestion:hover {
  color: var(--brand-600);
  border-color: var(--brand-300);
  background: var(--brand-50);
  transform: translateY(-1px);
}

.row {
  display: flex;
  gap: 10px;
  margin-bottom: 18px;
  align-items: flex-start;
}

.row.user {
  justify-content: flex-end;
}

.row-avatar {
  flex: 0 0 32px;
  background: linear-gradient(135deg, var(--brand-600), var(--accent));
  color: #fff;
  font-size: 14px;
}

.row-avatar.user {
  background: linear-gradient(135deg, #0ea5e9, #14b8a6);
}

.bubble-wrap {
  max-width: min(680px, 78%);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.row.user .bubble-wrap {
  align-items: flex-end;
}

.bubble {
  padding: 12px 16px;
  border-radius: 16px;
  font-size: 13.5px;
  line-height: 1.75;
  white-space: pre-wrap;
  word-break: break-word;
}

.row.assistant .bubble {
  background: #fff;
  border: 1px solid var(--ink-200);
  border-top-left-radius: 6px;
  box-shadow: var(--shadow-sm);
}

.row.user .bubble {
  color: #fff;
  background: linear-gradient(120deg, var(--brand-600), var(--brand-500));
  border-top-right-radius: 6px;
  box-shadow: 0 12px 24px -16px rgba(79, 70, 229, 0.95);
}

.bubble.error {
  border-color: #fecaca;
  background: #fff7f7;
}

.error-text {
  color: #b91c1c;
  font-size: 12.5px;
}

/* --------- 工具过程 --------- */
.tools {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.tool {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  align-self: flex-start;
  padding: 6px 11px;
  border-radius: 999px;
  font-size: 11.5px;
  color: var(--ink-500);
  background: #fff;
  border: 1px solid var(--ink-200);
}

.tool.running {
  color: var(--brand-600);
  border-color: var(--brand-100);
  background: var(--brand-50);
}

.tool.done {
  color: #059669;
  border-color: #d1fae5;
  background: #f0fdf7;
}

.tool-icon {
  font-size: 13px;
}

.tool.running .tool-icon {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.tool-preview {
  color: var(--ink-400);
  border-left: 1px solid var(--ink-200);
  padding-left: 7px;
}

/* --------- 打字动画 --------- */
.typing {
  display: inline-flex;
  gap: 4px;
  padding: 4px 0;
}

.typing i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--brand-300);
  animation: blink 1.2s infinite ease-in-out;
}

.typing i:nth-child(2) {
  animation-delay: 0.15s;
}

.typing i:nth-child(3) {
  animation-delay: 0.3s;
}

@keyframes blink {
  0%,
  80%,
  100% {
    opacity: 0.25;
    transform: translateY(0);
  }
  40% {
    opacity: 1;
    transform: translateY(-2px);
  }
}

/* ---------------- 输入区 ---------------- */
.composer {
  display: flex;
  align-items: flex-end;
  gap: 12px;
  padding: 14px 20px 16px;
  border-top: 1px solid var(--ink-100);
  background: #fff;
}

.composer :deep(.el-textarea__inner) {
  border-radius: 14px;
  padding: 10px 14px;
  font-size: 13.5px;
  line-height: 1.7;
  box-shadow: 0 0 0 1px var(--ink-200) inset;
}

.composer-actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

/* ---------------- Markdown ---------------- */
.markdown {
  white-space: normal;
}

.markdown :deep(p) {
  margin: 0 0 10px;
}

.markdown :deep(p:last-child) {
  margin-bottom: 0;
}

.markdown :deep(ul),
.markdown :deep(ol) {
  margin: 6px 0 10px;
  padding-left: 20px;
}

.markdown :deep(li) {
  margin: 3px 0;
}

.markdown :deep(code) {
  padding: 2px 6px;
  border-radius: 5px;
  font-size: 12.5px;
  background: var(--ink-100);
  color: var(--brand-700);
  font-family: 'JetBrains Mono', Consolas, monospace;
}

.markdown :deep(pre) {
  padding: 12px 14px;
  border-radius: 10px;
  background: #0f172a;
  overflow-x: auto;
}

.markdown :deep(pre code) {
  padding: 0;
  background: transparent;
  color: #e2e8f0;
}

.markdown :deep(strong) {
  color: var(--ink-900);
}

.markdown :deep(a) {
  color: var(--brand-600);
  text-decoration: underline;
}

.markdown :deep(table) {
  border-collapse: collapse;
  width: 100%;
  margin: 8px 0;
  font-size: 12.5px;
}

.markdown :deep(th),
.markdown :deep(td) {
  border: 1px solid var(--ink-200);
  padding: 6px 10px;
  text-align: left;
}

.markdown :deep(th) {
  background: var(--ink-100);
}

@media (max-width: 700px) {
  .bubble-wrap {
    max-width: 88%;
  }
  .messages {
    padding: 18px 14px 8px;
  }
}
</style>
