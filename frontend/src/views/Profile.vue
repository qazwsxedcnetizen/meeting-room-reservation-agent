<template>
  <div class="page">
    <header class="page-head">
      <div>
        <h1 class="page-title">个人信息</h1>
        <p class="page-desc">更新头像与联系方式</p>
      </div>
    </header>

    <div class="columns">
      <!-- 名片 -->
      <section class="card profile-card">
        <div class="cover"></div>
        <div class="avatar-wrap">
          <el-avatar :size="86" :src="form.avatar || undefined" class="avatar">
            {{ initial }}
          </el-avatar>
        </div>

        <h2>{{ form.name || currentUser.username }}</h2>
        <p class="handle">@{{ currentUser.username }}</p>
        <el-tag :type="isAdmin ? 'warning' : 'primary'" effect="light" round size="small">
          {{ isAdmin ? '管理员' : '员工' }}
        </el-tag>

        <ul class="meta">
          <li>
            <el-icon><Message /></el-icon>
            <span>{{ form.email || '未填写邮箱' }}</span>
          </li>
          <li>
            <el-icon><Phone /></el-icon>
            <span>{{ form.phone || '未填写手机号' }}</span>
          </li>
        </ul>
      </section>

      <!-- 表单 -->
      <section class="card card--pad">
        <h3 class="block-title">基本资料</h3>

        <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
          <el-form-item label="头像">
            <div class="avatar-row">
              <el-avatar :size="52" :src="form.avatar || undefined">
                {{ initial }}
              </el-avatar>

              <el-upload
                :show-file-list="false"
                :http-request="onUpload"
                accept="image/*"
              >
                <el-button :loading="uploading" plain>上传图片</el-button>
              </el-upload>

              <el-button v-if="form.avatar" text type="danger" @click="form.avatar = ''">
                移除
              </el-button>
            </div>
            <p class="tip">支持 jpg / png / gif / webp，单张不超过 100MB</p>
          </el-form-item>

          <el-form-item label="姓名" prop="name">
            <el-input v-model="form.name" placeholder="请输入姓名" />
          </el-form-item>

          <div class="form-row">
            <el-form-item label="邮箱">
              <el-input v-model="form.email" placeholder="选填" />
            </el-form-item>

            <el-form-item label="手机号">
              <el-input v-model="form.phone" placeholder="选填" />
            </el-form-item>
          </div>

          <el-form-item label="账号">
            <el-input :model-value="currentUser.username" disabled />
          </el-form-item>

          <div class="actions">
            <el-button @click="reset">重置</el-button>
            <el-button type="primary" :loading="saving" @click="onSave">保存修改</el-button>
          </div>
        </el-form>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { updateUserInfoApi } from '@/api/user'
import { uploadFileApi } from '@/api/file'
import { currentUser, setCurrentUser, isAdmin as adminCheck } from '@/utils/user'

const formRef = ref()
const saving = ref(false)
const uploading = ref(false)

const isAdmin = computed(() => adminCheck())
const initial = computed(() => (form.name || currentUser.username || 'U').slice(0, 1))

const form = reactive({
  name: currentUser.name || '',
  email: currentUser.email || '',
  phone: currentUser.phone || '',
  avatar: currentUser.avatar || ''
})

const rules = {
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }]
}

async function onUpload(options) {
  const file = options.file
  uploading.value = true
  try {
    const res = await uploadFileApi(file)
    form.avatar = res.data.url
    ElMessage.success('头像已上传，记得点保存')
  } finally {
    uploading.value = false
  }
}

async function onSave() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }

  saving.value = true
  try {
    const res = await updateUserInfoApi({
      name: form.name,
      email: form.email || null,
      phone: form.phone || null,
      avatar: form.avatar || null
    })
    setCurrentUser(res.data)
    ElMessage.success('资料已更新')
  } finally {
    saving.value = false
  }
}

function reset() {
  form.name = currentUser.name || ''
  form.email = currentUser.email || ''
  form.phone = currentUser.phone || ''
  form.avatar = currentUser.avatar || ''
  formRef.value?.clearValidate()
}
</script>

<style scoped>
.columns {
  display: grid;
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 18px;
  align-items: start;
}

.profile-card {
  overflow: hidden;
  padding: 0 24px 26px;
  text-align: center;
}

.cover {
  height: 92px;
  margin: 0 -24px;
  background:
    radial-gradient(220px 120px at 80% 20%, rgba(6, 182, 212, 0.5), transparent 70%),
    linear-gradient(120deg, var(--brand-700), var(--brand-500));
}

.avatar-wrap {
  margin-top: -43px;
  display: flex;
  justify-content: center;
}

.avatar {
  border: 4px solid #fff;
  box-shadow: var(--shadow-md);
  background: var(--brand-500);
}

.profile-card h2 {
  margin: 12px 0 2px;
  font-size: 18px;
}

.handle {
  margin: 0 0 12px;
  font-size: 12.5px;
  color: var(--ink-400);
}

.meta {
  list-style: none;
  padding: 18px 0 0;
  margin: 18px 0 0;
  border-top: 1px solid var(--ink-100);
  display: flex;
  flex-direction: column;
  gap: 10px;
  text-align: left;
}

.meta li {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
  color: var(--ink-500);
}

.block-title {
  margin: 0 0 18px;
  font-size: 15px;
}

.avatar-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.tip {
  margin: 8px 0 0;
  font-size: 11.5px;
  color: var(--ink-400);
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 8px;
}

@media (max-width: 900px) {
  .columns {
    grid-template-columns: 1fr;
  }
  .form-row {
    grid-template-columns: 1fr;
  }
}
</style>
