<template>
  <div class="page">
    <header class="page-head">
      <div>
        <h1 class="page-title">用户管理</h1>
        <p class="page-desc">管理系统账号、角色与启用状态</p>
      </div>
      <el-button type="primary" round @click="openCreate">
        <el-icon><Plus /></el-icon>
        <span>新增用户</span>
      </el-button>
    </header>

    <div class="card card--pad">
      <div class="toolbar">
        <el-input
          v-model="query.keywords"
          placeholder="搜索账号或姓名"
          clearable
          style="width: 240px"
          @keyup.enter="reload"
          @clear="reload"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <div class="spacer"></div>
        <el-button :icon="Refresh" circle @click="loadData" />
      </div>

      <el-table v-loading="loading" :data="list" row-key="id">
        <el-table-column label="用户" min-width="180">
          <template #default="{ row }">
            <div class="person">
              <el-avatar :size="34" :src="row.avatar || undefined">
                {{ (row.name || row.username).slice(0, 1) }}
              </el-avatar>
              <div class="person-meta">
                <strong>{{ row.name }}</strong>
                <span>@{{ row.username }}</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="角色" width="110">
          <template #default="{ row }">
            <el-tag :type="row.role === 'admin' ? 'warning' : 'primary'" effect="light" round size="small">
              {{ row.role === 'admin' ? '管理员' : '员工' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="邮箱" prop="email" min-width="160">
          <template #default="{ row }">{{ row.email || '—' }}</template>
        </el-table-column>

        <el-table-column label="手机号" prop="phone" width="140">
          <template #default="{ row }">{{ row.phone || '—' }}</template>
        </el-table-column>

        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <span class="status" :class="{ off: row.status !== 1 }">
              <i class="dot"></i>{{ row.status === 1 ? '正常' : '已禁用' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="150" align="center" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click="openEdit(row)">编辑</el-button>
            <el-button type="danger" text size="small" @click="onDelete(row)">删除</el-button>
          </template>
        </el-table-column>

        <template #empty>
          <div class="empty-block"><p>没有找到用户</p></div>
        </template>
      </el-table>

      <div class="pager" v-if="total > query.page_size">
        <el-pagination
          v-model:current-page="query.page"
          :page-size="query.page_size"
          :total="total"
          layout="total, prev, pager, next"
          background
          @current-change="loadData"
        />
      </div>
    </div>

    <!-- 新增 / 编辑 -->
    <el-dialog
      v-model="dialogVisible"
      :title="editing ? '编辑用户' : '新增用户'"
      width="460px"
      :close-on-click-modal="false"
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="账号" prop="username">
          <el-input v-model="form.username" :disabled="!!editing" placeholder="登录账号" />
        </el-form-item>

        <el-form-item v-if="!editing" label="初始密码" prop="password">
          <el-input v-model="form.password" show-password placeholder="默认 123456" />
        </el-form-item>

        <el-form-item label="姓名" prop="name">
          <el-input v-model="form.name" placeholder="真实姓名" />
        </el-form-item>

        <div class="form-row">
          <el-form-item label="角色">
            <el-select v-model="form.role" style="width: 100%">
              <el-option label="员工" value="student" />
              <el-option label="管理员" value="admin" />
            </el-select>
          </el-form-item>

          <el-form-item label="状态">
            <el-select v-model="form.status" style="width: 100%">
              <el-option label="正常" :value="1" />
              <el-option label="禁用" :value="0" />
            </el-select>
          </el-form-item>
        </div>

        <el-form-item label="邮箱">
          <el-input v-model="form.email" placeholder="选填" />
        </el-form-item>

        <el-form-item label="手机号">
          <el-input v-model="form.phone" placeholder="选填" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="onSubmit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'

import {
  getUserListApi,
  createUserApi,
  updateUserApi,
  deleteUserApi
} from '@/api/user'
import { currentUser } from '@/utils/user'

const loading = ref(false)
const list = ref([])
const total = ref(0)

const query = reactive({ page: 1, page_size: 10, keywords: '' })

const dialogVisible = ref(false)
const submitting = ref(false)
const editing = ref(null)
const formRef = ref()

const form = reactive({
  username: '',
  password: '123456',
  name: '',
  email: '',
  phone: '',
  role: 'student',
  status: 1
})

const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入初始密码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }]
}

async function loadData() {
  loading.value = true
  try {
    const res = await getUserListApi({
      page: query.page,
      page_size: query.page_size,
      keywords: query.keywords || undefined
    })
    list.value = res.data.list || []
    total.value = res.data.total || 0
  } finally {
    loading.value = false
  }
}

function reload() {
  query.page = 1
  loadData()
}

function resetForm() {
  form.username = ''
  form.password = '123456'
  form.name = ''
  form.email = ''
  form.phone = ''
  form.role = 'student'
  form.status = 1
  formRef.value?.clearValidate()
}

function openCreate() {
  editing.value = null
  resetForm()
  dialogVisible.value = true
}

function openEdit(row) {
  editing.value = row
  Object.assign(form, {
    username: row.username,
    password: '',
    name: row.name,
    email: row.email || '',
    phone: row.phone || '',
    role: row.role,
    status: row.status
  })
  dialogVisible.value = true
  formRef.value?.clearValidate()
}

async function onSubmit() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }

  submitting.value = true
  try {
    if (editing.value) {
      await updateUserApi(editing.value.id, {
        name: form.name,
        email: form.email || null,
        phone: form.phone || null,
        role: form.role,
        status: form.status
      })
      ElMessage.success('用户已更新')
    } else {
      await createUserApi({
        username: form.username,
        password: form.password,
        name: form.name,
        email: form.email || null,
        phone: form.phone || null,
        role: form.role,
        status: form.status
      })
      ElMessage.success('用户已创建')
    }
    dialogVisible.value = false
    loadData()
  } finally {
    submitting.value = false
  }
}

async function onDelete(row) {
  if (row.id === currentUser.id) {
    ElMessage.warning('不能删除自己的账号')
    return
  }

  try {
    await ElMessageBox.confirm(`确定删除用户「${row.name}」吗？`, '删除用户', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
  } catch {
    return
  }

  await deleteUserApi(row.id)
  ElMessage.success('已删除')
  if (list.value.length === 1 && query.page > 1) query.page -= 1
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
.person {
  display: flex;
  align-items: center;
  gap: 10px;
}

.person-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}

.person-meta strong {
  font-size: 13.5px;
}

.person-meta span {
  font-size: 11.5px;
  color: var(--ink-400);
}

.status {
  font-size: 12.5px;
  color: #059669;
}

.status.off {
  color: var(--ink-400);
}

.status.off .dot {
  background: var(--ink-400);
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 18px;
}
</style>
