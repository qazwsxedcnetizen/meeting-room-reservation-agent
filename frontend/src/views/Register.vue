<template>
  <div class="auth">
    <router-link to="/login" class="back">
      <el-icon><ArrowLeft /></el-icon>
      返回登录
    </router-link>

    <div class="panel">
      <div class="brand">
        <span class="logo-mark">🧪</span>
        <div>
          <strong>创建账号</strong>
          <span>注册后即可预约会议室与设备</span>
        </div>
      </div>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        size="large"
        label-position="top"
        @keyup.enter="onSubmit"
      >
        <el-form-item label="账号" prop="username">
          <el-input v-model="form.username" placeholder="用于登录，建议使用学号" clearable>
            <template #prefix><el-icon><User /></el-icon></template>
          </el-input>
        </el-form-item>

        <el-form-item label="姓名" prop="name">
          <el-input v-model="form.name" placeholder="真实姓名，可留空" clearable>
            <template #prefix><el-icon><Postcard /></el-icon></template>
          </el-input>
        </el-form-item>

        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" placeholder="至少 6 位" show-password>
            <template #prefix><el-icon><Lock /></el-icon></template>
          </el-input>
        </el-form-item>

        <el-form-item label="确认密码" prop="confirm">
          <el-input v-model="form.confirm" type="password" placeholder="再输入一次" show-password>
            <template #prefix><el-icon><Lock /></el-icon></template>
          </el-input>
        </el-form-item>

        <el-button class="submit" type="primary" size="large" :loading="loading" @click="onSubmit">
          注 册
        </el-button>
      </el-form>

      <p class="switch">
        已经有账号了？
        <router-link to="/login">直接登录</router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { registerApi } from '@/api/auth'

const router = useRouter()
const formRef = ref()
const loading = ref(false)

const form = reactive({
  username: '',
  name: '',
  password: '',
  confirm: ''
})

function validateConfirm(rule, value, callback) {
  if (value !== form.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [
    { required: true, message: '请输入账号', trigger: 'blur' },
    { min: 3, max: 30, message: '账号长度 3 - 30 位', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 30, message: '密码长度 6 - 30 位', trigger: 'blur' }
  ],
  confirm: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' }
  ]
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
    await registerApi({
      username: form.username,
      name: form.name || undefined,
      password: form.password
    })
    ElMessage.success('注册成功，请登录')
    router.push('/login')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 40px 20px;
  background:
    radial-gradient(760px 460px at 12% 0%, #e5e9ff 0%, transparent 58%),
    radial-gradient(700px 420px at 92% 100%, #dff7fb 0%, transparent 55%),
    var(--canvas);
}

.back {
  position: fixed;
  top: 26px;
  left: 28px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--ink-500);
  padding: 8px 14px;
  border-radius: 999px;
  background: #fff;
  border: 1px solid var(--ink-200);
  box-shadow: var(--shadow-sm);
  transition: all 0.16s ease;
}

.back:hover {
  color: var(--brand-600);
  border-color: var(--brand-300);
}

.panel {
  width: 100%;
  max-width: 420px;
  padding: 38px 36px 32px;
  background: var(--surface);
  border: 1px solid var(--ink-200);
  border-radius: 22px;
  box-shadow: var(--shadow-lg);
  animation: rise 0.36s ease both;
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

.brand {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 28px;
}

.logo-mark {
  width: 44px;
  height: 44px;
  flex: 0 0 44px;
  display: grid;
  place-items: center;
  font-size: 21px;
  border-radius: 14px;
  background: linear-gradient(135deg, #6366f1, #06b6d4);
  box-shadow: 0 14px 30px -14px rgba(99, 102, 241, 0.9);
}

.brand strong {
  display: block;
  font-size: 20px;
  letter-spacing: -0.01em;
}

.brand span {
  font-size: 12.5px;
  color: var(--ink-500);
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
  margin: 20px 0 0;
  text-align: center;
  color: var(--ink-500);
  font-size: 13.5px;
}

.switch a {
  color: var(--brand-600);
  font-weight: 600;
}
</style>
