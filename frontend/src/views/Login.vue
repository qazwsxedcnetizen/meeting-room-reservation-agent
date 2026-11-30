<template>
  <div class="auth">
    <!-- 左侧品牌区 -->
    <section class="brand-panel">
      <div class="brand-panel-inner">
        <div class="logo">
          <span class="logo-mark">🧪</span>
          <span class="logo-text">会议室预约系统</span>
        </div>

        <h1>
          把会议室<br />
          预约这件事<em>变简单</em>
        </h1>
        <p class="sub">
          在线查看会议室与设备、一键提交预约、管理员实时审核，
          还有 AI 助手随时回答你的问题。
        </p>

        <ul class="feature-list">
          <li>
            <el-icon><OfficeBuilding /></el-icon>
            <div>
              <strong>会议室与设备一览</strong>
              <span>开放时间、容量、设备状态全都看得见</span>
            </div>
          </li>
          <li>
            <el-icon><DocumentChecked /></el-icon>
            <div>
              <strong>预约审核流程清晰</strong>
              <span>待审核 / 已通过 / 已拒绝 / 已取消，状态一目了然</span>
            </div>
          </li>
          <li>
            <el-icon><ChatDotRound /></el-icon>
            <div>
              <strong>AI 助手随时待命</strong>
              <span>查会议室、问规则、看设备，直接对话就行</span>
            </div>
          </li>
        </ul>

        <div class="deco-card deco-1">
          <span class="deco-dot"></span>
          <div>
            <strong>C1102 路演厅</strong>
            <small>08:30 - 21:30 · 可预约</small>
          </div>
        </div>
        <div class="deco-card deco-2">
          <el-icon><Select /></el-icon>
          <div>
            <strong>预约已通过</strong>
            <small>明天 09:00 - 11:00</small>
          </div>
        </div>
      </div>
    </section>

    <!-- 右侧表单 -->
    <section class="form-panel">
      <div class="form-box">
        <header>
          <h2>欢迎回来 👋</h2>
          <p>登录后即可预约会议室与设备</p>
        </header>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          size="large"
          label-position="top"
          @keyup.enter="onSubmit"
        >
          <el-form-item label="账号" prop="username">
            <el-input v-model="form.username" placeholder="请输入账号" clearable>
              <template #prefix>
                <el-icon><User /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="请输入密码"
              show-password
            >
              <template #prefix>
                <el-icon><Lock /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-button
            class="submit"
            type="primary"
            size="large"
            :loading="loading"
            @click="onSubmit"
          >
            登 录
          </el-button>
        </el-form>

        <p class="switch">
          还没有账号？
          <router-link to="/register">立即注册</router-link>
        </p>

        <div class="demo-tip">
          <strong>演示账号</strong>
          <span>管理员 admin / 123456</span>
          <span>员工 student / 123456</span>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { loginApi } from '@/api/auth'
import { setToken } from '@/utils/auth'
import { setCurrentUser } from '@/utils/user'

const router = useRouter()
const route = useRoute()

const formRef = ref()
const loading = ref(false)

const form = reactive({
  username: '',
  password: ''
})

const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

async function onSubmit() {
  if (loading.value) return

  try {
    await formRef.value.validate()
  } catch {
    return
  }

  loading.value = true
  try {
    const res = await loginApi({ ...form })
    setToken(res.data.token)
    setCurrentUser(res.data.user)
    ElMessage.success(`欢迎回来，${res.data.user.name || res.data.user.username}`)
    router.replace(route.query.redirect || '/home')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 1.05fr 1fr;
  background: var(--canvas);
}

/* ---------------- 左侧 ---------------- */
.brand-panel {
  position: relative;
  overflow: hidden;
  color: #e2e8f0;
  background:
    radial-gradient(700px 420px at 85% 8%, rgba(6, 182, 212, 0.32), transparent 60%),
    radial-gradient(620px 460px at 10% 90%, rgba(99, 102, 241, 0.42), transparent 60%),
    linear-gradient(160deg, #0b1220, #131f38 65%, #0b1220);
}

/* 细网格纹理 */
.brand-panel::before {
  content: '';
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(148, 163, 184, 0.07) 1px, transparent 1px),
    linear-gradient(90deg, rgba(148, 163, 184, 0.07) 1px, transparent 1px);
  background-size: 44px 44px;
  mask-image: radial-gradient(circle at 30% 30%, #000 0%, transparent 75%);
}

.brand-panel-inner {
  position: relative;
  height: 100%;
  padding: 48px 56px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  max-width: 640px;
  margin: 0 auto;
}

.logo {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 54px;
}

.logo-mark {
  width: 40px;
  height: 40px;
  display: grid;
  place-items: center;
  font-size: 20px;
  border-radius: 13px;
  background: linear-gradient(135deg, #6366f1, #06b6d4);
  box-shadow: 0 14px 30px -12px rgba(99, 102, 241, 0.95);
}

.logo-text {
  font-size: 14px;
  letter-spacing: 0.16em;
  color: #94a3b8;
}

h1 {
  margin: 0;
  font-size: 42px;
  line-height: 1.22;
  letter-spacing: -0.02em;
  color: #f8fafc;
}

h1 em {
  font-style: normal;
  background: linear-gradient(100deg, #a5b4fc, #67e8f9);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.sub {
  margin: 20px 0 40px;
  max-width: 430px;
  line-height: 1.85;
  color: #93a3bb;
  font-size: 14px;
}

.feature-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.feature-list li {
  display: flex;
  gap: 14px;
  align-items: flex-start;
}

.feature-list .el-icon {
  width: 36px;
  height: 36px;
  flex: 0 0 36px;
  font-size: 17px;
  border-radius: 11px;
  display: grid;
  place-items: center;
  color: #a5b4fc;
  background: rgba(99, 102, 241, 0.16);
  border: 1px solid rgba(129, 140, 248, 0.24);
}

.feature-list strong {
  display: block;
  font-size: 14px;
  color: #e2e8f0;
  margin-bottom: 3px;
}

.feature-list span {
  font-size: 12.5px;
  color: #7f8ea8;
}

/* 漂浮的小卡片 */
.deco-card {
  position: absolute;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border-radius: 14px;
  background: rgba(20, 30, 52, 0.82);
  border: 1px solid rgba(148, 163, 184, 0.18);
  backdrop-filter: blur(8px);
  box-shadow: 0 24px 50px -30px #000;
  animation: float 6s ease-in-out infinite;
}

.deco-card strong {
  display: block;
  font-size: 12.5px;
  color: #e2e8f0;
}

.deco-card small {
  font-size: 11px;
  color: #7f8ea8;
}

.deco-card .el-icon {
  color: #34d399;
  font-size: 18px;
}

.deco-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #34d399;
  box-shadow: 0 0 0 4px rgba(52, 211, 153, 0.16);
}

.deco-1 {
  right: 42px;
  bottom: 128px;
}

.deco-2 {
  right: 76px;
  bottom: 52px;
  animation-delay: 1.4s;
}

@keyframes float {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-8px);
  }
}

/* ---------------- 右侧 ---------------- */
.form-panel {
  display: grid;
  place-items: center;
  padding: 40px 24px;
}

.form-box {
  width: 100%;
  max-width: 380px;
  animation: rise 0.4s ease both;
}

@keyframes rise {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}

header h2 {
  margin: 0 0 8px;
  font-size: 26px;
  letter-spacing: -0.015em;
}

header p {
  margin: 0 0 30px;
  color: var(--ink-500);
  font-size: 13.5px;
}

.submit {
  width: 100%;
  height: 46px;
  margin-top: 6px;
  font-size: 15px;
  letter-spacing: 0.3em;
  border-radius: 12px;
}

.switch {
  margin: 22px 0 0;
  text-align: center;
  color: var(--ink-500);
  font-size: 13.5px;
}

.switch a {
  color: var(--brand-600);
  font-weight: 600;
}

.demo-tip {
  margin-top: 28px;
  padding: 14px 16px;
  border-radius: 12px;
  border: 1px dashed var(--ink-200);
  background: #fbfcff;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12.5px;
  color: var(--ink-500);
}

.demo-tip strong {
  color: var(--ink-700);
  font-size: 12px;
  letter-spacing: 0.06em;
}

@media (max-width: 980px) {
  .auth {
    grid-template-columns: 1fr;
  }
  .brand-panel {
    display: none;
  }
}
</style>
