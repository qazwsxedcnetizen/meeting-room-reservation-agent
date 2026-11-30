<template>
  <div class="page">
    <header class="page-head">
      <div>
        <h1 class="page-title">会议室管理</h1>
        <p class="page-desc">维护会议室基本信息与开放状态</p>
      </div>
      <el-button type="primary" round @click="openCreate">
        <el-icon><Plus /></el-icon>
        <span>新增会议室</span>
      </el-button>
    </header>

    <div class="card card--pad">
      <div class="toolbar">
        <el-input
          v-model="query.keywords"
          placeholder="搜索名称或位置"
          clearable
          style="width: 240px"
          @keyup.enter="reload"
          @clear="reload"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>

        <el-select
          v-model="query.status"
          placeholder="全部状态"
          clearable
          style="width: 140px"
          @change="reload"
        >
          <el-option label="开放" :value="1" />
          <el-option label="关闭" :value="0" />
        </el-select>

        <div class="spacer"></div>
        <el-button :icon="Refresh" circle @click="loadData" />
      </div>

      <el-table v-loading="loading" :data="list" row-key="id">
        <el-table-column label="会议室名称" min-width="170">
          <template #default="{ row }">
            <div class="lab-cell">
              <span class="lab-mark">{{ row.name.slice(0, 1) }}</span>
              <strong>{{ row.name }}</strong>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="位置" prop="location" min-width="150">
          <template #default="{ row }">{{ row.location || '—' }}</template>
        </el-table-column>

        <el-table-column label="容量" width="90">
          <template #default="{ row }">{{ row.capacity }} 人</template>
        </el-table-column>

        <el-table-column label="开放时间" width="150">
          <template #default="{ row }">
            {{ row.open_time || '—' }} - {{ row.close_time || '—' }}
          </template>
        </el-table-column>

        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'info'" effect="light" round size="small">
              {{ row.status === 1 ? '开放' : '关闭' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="简介" min-width="180">
          <template #default="{ row }">
            <span class="desc">{{ row.description || '—' }}</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="150" align="center" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click="openEdit(row)">编辑</el-button>
            <el-button type="danger" text size="small" @click="onDelete(row)">删除</el-button>
          </template>
        </el-table-column>

        <template #empty>
          <div class="empty-block"><p>还没有会议室</p></div>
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

    <el-dialog
      v-model="dialogVisible"
      :title="editing ? '编辑会议室' : '新增会议室'"
      width="520px"
      :close-on-click-modal="false"
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="会议室名称" prop="name">
          <el-input v-model="form.name" placeholder="例如：A301 大会议室" />
        </el-form-item>

        <el-form-item label="位置">
          <el-input v-model="form.location" placeholder="例如：商务楼 C 座 501" />
        </el-form-item>

        <div class="form-row">
          <el-form-item label="可容纳人数">
            <el-input-number v-model="form.capacity" :min="0" :max="999" style="width: 100%" />
          </el-form-item>

          <el-form-item label="状态">
            <el-select v-model="form.status" style="width: 100%">
              <el-option label="开放" :value="1" />
              <el-option label="关闭" :value="0" />
            </el-select>
          </el-form-item>
        </div>

        <div class="form-row">
          <el-form-item label="开放开始时间">
            <el-time-select
              v-model="form.open_time"
              start="06:00"
              end="23:30"
              step="00:30"
              placeholder="08:00"
              style="width: 100%"
            />
          </el-form-item>

          <el-form-item label="开放结束时间">
            <el-time-select
              v-model="form.close_time"
              start="06:00"
              end="23:30"
              step="00:30"
              placeholder="22:00"
              style="width: 100%"
            />
          </el-form-item>
        </div>

        <el-form-item label="简介">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="3"
            maxlength="200"
            show-word-limit
            placeholder="简单介绍会议室的用途和配置"
          />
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

import { getLabListApi, createLabApi, updateLabApi, deleteLabApi } from '@/api/lab'

const loading = ref(false)
const list = ref([])
const total = ref(0)

const query = reactive({ page: 1, page_size: 10, keywords: '', status: null })

const dialogVisible = ref(false)
const submitting = ref(false)
const editing = ref(null)
const formRef = ref()

const form = reactive({
  name: '',
  location: '',
  capacity: 30,
  open_time: '08:00',
  close_time: '22:00',
  description: '',
  status: 1
})

const rules = {
  name: [{ required: true, message: '请输入会议室名称', trigger: 'blur' }]
}

async function loadData() {
  loading.value = true
  try {
    const res = await getLabListApi({
      page: query.page,
      page_size: query.page_size,
      keywords: query.keywords || undefined,
      status: query.status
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

function openCreate() {
  editing.value = null
  Object.assign(form, {
    name: '',
    location: '',
    capacity: 30,
    open_time: '08:00',
    close_time: '22:00',
    description: '',
    status: 1
  })
  dialogVisible.value = true
  formRef.value?.clearValidate()
}

function openEdit(row) {
  editing.value = row
  Object.assign(form, {
    name: row.name,
    location: row.location || '',
    capacity: row.capacity,
    open_time: row.open_time || '08:00',
    close_time: row.close_time || '22:00',
    description: row.description || '',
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

  if (form.open_time && form.close_time && form.close_time <= form.open_time) {
    ElMessage.warning('关闭时间必须晚于开放时间')
    return
  }

  submitting.value = true
  try {
    const payload = {
      name: form.name,
      location: form.location || null,
      capacity: form.capacity,
      open_time: form.open_time || null,
      close_time: form.close_time || null,
      description: form.description || null,
      status: form.status
    }

    if (editing.value) {
      await updateLabApi(editing.value.id, payload)
      ElMessage.success('会议室已更新')
    } else {
      await createLabApi(payload)
      ElMessage.success('会议室已创建')
    }

    dialogVisible.value = false
    loadData()
  } finally {
    submitting.value = false
  }
}

async function onDelete(row) {
  try {
    await ElMessageBox.confirm(
      `确定删除「${row.name}」吗？会议室下还有设备或预约时无法删除。`,
      '删除会议室',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch {
    return
  }

  await deleteLabApi(row.id)
  ElMessage.success('已删除')
  if (list.value.length === 1 && query.page > 1) query.page -= 1
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
.lab-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.lab-mark {
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  display: grid;
  place-items: center;
  border-radius: 9px;
  font-size: 13px;
  font-weight: 700;
  color: #fff;
  background: linear-gradient(135deg, var(--brand-600), var(--accent));
}

.desc {
  font-size: 12.5px;
  color: var(--ink-500);
  display: -webkit-box;
  -webkit-line-clamp: 1;
  line-clamp: 1;
  -webkit-box-orient: vertical;
  overflow: hidden;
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
