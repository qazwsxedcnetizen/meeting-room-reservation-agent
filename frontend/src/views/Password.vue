<template>
  <div class="page">
    <header class="page-head">
      <div>
        <h1 class="page-title">修改密码</h1>
        <p class="page-desc">修改后需要使用新密码重新登录</p>
      </div>
    </header>

    <section class="card card--pad form-card">
      <div class="aside">
        <div class="shield">
          <el-icon><Lock /></el-icon>
        </div>
        <h3>账号安全</h3>
        <ul>
          <li>密码长度至少 6 位</li>
          <li>不要与账号、生日相同</li>
          <li>不要把密码告诉他人</li>
        </ul>
      </div>

      <div class="form-wrap">
        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          @keyup.enter="onSubmit"
        >
          <el-form-item label="原密码" prop="old_password">
            <el-input v-model="form.old_password" type="password" show-password placeholder="请输入当前密码">
              <template #prefix><el-icon><Lock /></el-icon></template>
            </el-input>
          </el-form-item>

          <el-form-item label="新密码" prop="new_password">
            <el-input v-model="form.new_password" type="password" show-password placeholder="至少 6 位">
              <template #prefix><el-icon><Key /></el-icon></template>
            </el-input>
          </el-form-item>

          <el-form-item label="确认新密码" prop="confirm">
            <el-input v-model="form.confirm" type="password" show-password placeholder="再输入一次新密码">
              <template #prefix><el-icon><Key /></el-icon></template>
            </el-input>
          </el-form-item>

          <div class="actions">
            <el-button @click="reset">清空</el-button>
            <el-button type="primary" :loading="saving" @click="onSubmit">确认修改</el-button>
          </div>
        </el-form>
      </div>
    </section>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { updatePasswordApi } from '@/api/user'
import { clearAuth } from '@/utils/auth'
import { clearCurrentUser } from '@/utils/user'

const router = useRouter()
const formRef = ref()
const saving = ref(false)

const form = reactive({
  old_password: '',
  new_password: '',
  confirm: ''
})

function validateNew(rule, value, callback) {
  if (!value) return callback(new Error('请输入新密码'))
  if (value.length < 6) return callback(new Error('新密码至少 6 位'))
  if (value === form.old_password) return callback(new Error('新密码不能和原密码相同'))
  callback()
}

function validateConfirm(rule, value, callback) {
  if (value !== form.new_password) return callback(new Error('两次输入的密码不一致'))
  callback()
}

const rules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [{ validator: validateNew, trigger: 'blur' }],
  confirm: [{ validator: validateConfirm, trigger: 'blur' }]
}

function reset() {
  form.old_password = ''
  form.new_password = ''
  form.confirm = ''
  formRef.value?.clearValidate()
}

async function onSubmit() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }

  saving.value = true
  try {
    await updatePasswordApi({
      old_password: form.old_password,
      new_password: form.new_password
    })
    ElMessage.success('密码修改成功，请重新登录')
    clearAuth()
    clearCurrentUser()
    router.replace('/login')
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.form-card {
  display: grid;
  grid-template-columns: 260px minmax(0, 1fr);
  gap: 32px;
  max-width: 860px;
}

.aside {
  padding: 24px;
  border-radius: 14px;
  background: linear-gradient(160deg, #eef2ff, #ecfeff);
  border: 1px solid var(--brand-100);
}

.shield {
  width: 46px;
  height: 46px;
  display: grid;
  place-items: center;
  font-size: 21px;
  color: #fff;
  border-radius: 14px;
  background: linear-gradient(135deg, var(--brand-600), var(--accent));
  box-shadow: 0 14px 28px -14px rgba(79, 70, 229, 0.9);
}

.aside h3 {
  margin: 14px 0 10px;
  font-size: 15px;
}

.aside ul {
  margin: 0;
  padding-left: 18px;
  color: var(--ink-500);
  font-size: 12.5px;
  line-height: 2;
}

.form-wrap {
  max-width: 420px;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 6px;
}

@media (max-width: 820px) {
  .form-card {
    grid-template-columns: 1fr;
  }
  .aside {
    display: none;
  }
}
</style>
