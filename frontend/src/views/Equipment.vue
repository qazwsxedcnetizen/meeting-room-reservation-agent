<template>
  <div class="page">
    <header class="page-head">
      <div>
        <h1 class="page-title">设备管理</h1>
        <p class="page-desc">维护各会议室的设备台账与可用状态</p>
      </div>
      <el-button type="primary" round @click="openCreate">
        <el-icon><Plus /></el-icon>
        <span>新增设备</span>
      </el-button>
    </header>

    <div class="card card--pad">
      <div class="toolbar">
        <el-input
          v-model="query.keywords"
          placeholder="搜索设备名称"
          clearable
          style="width: 220px"
          @keyup.enter="reload"
          @clear="reload"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>

        <el-select
          v-model="query.lab_id"
          placeholder="全部会议室"
          clearable
          filterable
          style="width: 200px"
          @change="reload"
        >
          <el-option v-for="lab in labs" :key="lab.id" :label="lab.name" :value="lab.id" />
        </el-select>

        <div class="spacer"></div>
        <el-button :icon="Refresh" circle @click="loadData" />
      </div>

      <el-table v-loading="loading" :data="list" row-key="id">
        <el-table-column label="设备" min-width="180">
          <template #default="{ row }">
            <div class="eq-cell">
              <span class="eq-mark" :class="{ broken: row.status !== 1 }">
                <el-icon><Cpu /></el-icon>
              </span>
              <div>
                <strong>{{ row.name }}</strong>
                <span>{{ row.spec || '暂无型号' }}</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="所属会议室" prop="lab_name" min-width="150">
          <template #default="{ row }">{{ row.lab_name || '—' }}</template>
        </el-table-column>

        <el-table-column label="数量" width="90">
          <template #default="{ row }">{{ row.quantity }} 台</template>
        </el-table-column>

        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'" effect="light" round size="small">
              {{ row.status === 1 ? '正常' : '维修中' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="说明" min-width="180">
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
          <div class="empty-block"><p>还没有设备</p></div>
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
      :title="editing ? '编辑设备' : '新增设备'"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="所属会议室" prop="lab_id">
          <el-select v-model="form.lab_id" filterable placeholder="选择会议室" style="width: 100%">
            <el-option v-for="lab in labs" :key="lab.id" :label="lab.name" :value="lab.id" />
          </el-select>
        </el-form-item>

        <el-form-item label="设备名称" prop="name">
          <el-input v-model="form.name" placeholder="例如：数字示波器" />
        </el-form-item>

        <el-form-item label="型号规格">
          <el-input v-model="form.spec" placeholder="例如：RIGOL DS1102Z-E" />
        </el-form-item>

        <div class="form-row">
          <el-form-item label="数量">
            <el-input-number v-model="form.quantity" :min="1" :max="999" style="width: 100%" />
          </el-form-item>

          <el-form-item label="状态">
            <el-select v-model="form.status" style="width: 100%">
              <el-option label="正常" :value="1" />
              <el-option label="维修中" :value="0" />
            </el-select>
          </el-form-item>
        </div>

        <el-form-item label="说明">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="3"
            maxlength="200"
            show-word-limit
            placeholder="使用注意事项等"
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

import {
  getEquipmentListApi,
  createEquipmentApi,
  updateEquipmentApi,
  deleteEquipmentApi
} from '@/api/equipment'
import { getLabListApi } from '@/api/lab'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const labs = ref([])

const query = reactive({ page: 1, page_size: 10, keywords: '', lab_id: null })

const dialogVisible = ref(false)
const submitting = ref(false)
const editing = ref(null)
const formRef = ref()

const form = reactive({
  lab_id: null,
  name: '',
  spec: '',
  quantity: 1,
  description: '',
  status: 1
})

const rules = {
  lab_id: [{ required: true, message: '请选择所属会议室', trigger: 'change' }],
  name: [{ required: true, message: '请输入设备名称', trigger: 'blur' }]
}

async function loadLabs() {
  const res = await getLabListApi({ page: 1, page_size: 100 })
  labs.value = res.data.list || []
}

async function loadData() {
  loading.value = true
  try {
    const res = await getEquipmentListApi({
      page: query.page,
      page_size: query.page_size,
      keywords: query.keywords || undefined,
      lab_id: query.lab_id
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
    lab_id: query.lab_id || null,
    name: '',
    spec: '',
    quantity: 1,
    description: '',
    status: 1
  })
  dialogVisible.value = true
  formRef.value?.clearValidate()
}

function openEdit(row) {
  editing.value = row
  Object.assign(form, {
    lab_id: row.lab_id,
    name: row.name,
    spec: row.spec || '',
    quantity: row.quantity,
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

  submitting.value = true
  try {
    const payload = {
      lab_id: form.lab_id,
      name: form.name,
      spec: form.spec || null,
      quantity: form.quantity,
      description: form.description || null,
      status: form.status
    }

    if (editing.value) {
      await updateEquipmentApi(editing.value.id, payload)
      ElMessage.success('设备已更新')
    } else {
      await createEquipmentApi(payload)
      ElMessage.success('设备已创建')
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
      `确定删除设备「${row.name}」吗？已有预约的设备无法删除。`,
      '删除设备',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch {
    return
  }

  await deleteEquipmentApi(row.id)
  ElMessage.success('已删除')
  if (list.value.length === 1 && query.page > 1) query.page -= 1
  loadData()
}

onMounted(async () => {
  await loadLabs()
  await loadData()
})
</script>

<style scoped>
.eq-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.eq-mark {
  width: 32px;
  height: 32px;
  flex: 0 0 32px;
  display: grid;
  place-items: center;
  border-radius: 9px;
  color: var(--brand-600);
  background: var(--brand-50);
}

.eq-mark.broken {
  color: #b91c1c;
  background: #fef2f2;
}

.eq-cell strong {
  display: block;
  font-size: 13.5px;
}

.eq-cell span {
  font-size: 11.5px;
  color: var(--ink-400);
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
