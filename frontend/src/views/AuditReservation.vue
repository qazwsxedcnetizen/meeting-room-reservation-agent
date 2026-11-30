<template>
  <div class="page">
    <header class="page-head">
      <div>
        <h1 class="page-title">预约审核</h1>
        <p class="page-desc">审核员工提交的会议室与设备预约</p>
      </div>
      <div class="pending-badge" v-if="pendingCount > 0">
        <el-icon><AlarmClock /></el-icon>
        {{ pendingCount }} 条待处理
      </div>
    </header>

    <div class="card card--pad">
      <div class="toolbar">
        <el-radio-group v-model="query.status" @change="reload">
          <el-radio-button :value="0">待审核</el-radio-button>
          <el-radio-button :value="1">已通过</el-radio-button>
          <el-radio-button :value="2">已拒绝</el-radio-button>
          <el-radio-button :value="null">全部</el-radio-button>
        </el-radio-group>

        <div class="spacer"></div>

        <el-button :icon="Refresh" circle @click="loadData" />
      </div>

      <el-table v-loading="loading" :data="list" row-key="id">
        <el-table-column label="申请人" width="130">
          <template #default="{ row }">
            <div class="person">
              <el-avatar :size="26">{{ (row.user_name || 'U').slice(0, 1) }}</el-avatar>
              <span>{{ row.user_name || `用户 ${row.user_id}` }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="预约对象" min-width="170">
          <template #default="{ row }">
            <div class="cell-lab">
              <strong>{{ row.lab_name || '—' }}</strong>
              <span v-if="row.equipment_name" class="eq">
                <el-icon><Cpu /></el-icon>
                {{ row.equipment_name }}
              </span>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="类型" width="90">
          <template #default="{ row }">
            <el-tag size="small" effect="plain" :type="row.type === '设备' ? 'warning' : 'primary'">
              {{ row.type || '会议室' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="日期" prop="date" width="118" />

        <el-table-column label="时间段" width="135">
          <template #default="{ row }">
            <span class="time">{{ row.start_time }} - {{ row.end_time }}</span>
          </template>
        </el-table-column>

        <el-table-column label="备注" min-width="120">
          <template #default="{ row }">
            <span class="remark">{{ row.remark || '—' }}</span>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" effect="light" round size="small">
              {{ statusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="150" align="center" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 0">
              <el-button type="success" size="small" plain @click="onAudit(row, 1)">
                通过
              </el-button>
              <el-button type="danger" size="small" plain @click="onAudit(row, 2)">
                拒绝
              </el-button>
            </template>
            <span v-else class="noop">已处理</span>
          </template>
        </el-table-column>

        <template #empty>
          <div class="empty-block">
            <el-icon style="font-size: 28px"><DocumentChecked /></el-icon>
            <p>当前没有需要处理的预约</p>
          </div>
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
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'

import { getReservationListApi, auditReservationApi } from '@/api/reservation'
import { statusText, statusType } from '@/utils/status'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const pendingCount = ref(0)

const query = reactive({
  page: 1,
  page_size: 10,
  status: 0
})

async function loadData() {
  loading.value = true
  try {
    const res = await getReservationListApi({
      page: query.page,
      page_size: query.page_size,
      status: query.status
    })
    list.value = res.data.list || []
    total.value = res.data.total || 0
  } finally {
    loading.value = false
  }
  loadPendingCount()
}

async function loadPendingCount() {
  const res = await getReservationListApi({ page: 1, page_size: 1, status: 0 })
  pendingCount.value = res.data.total || 0
}

function reload() {
  query.page = 1
  loadData()
}

async function onAudit(row, status) {
  const action = status === 1 ? '通过' : '拒绝'
  try {
    await ElMessageBox.confirm(
      `确定${action}「${row.user_name || '该员工'}」在 ${row.lab_name} ${row.date} ${row.start_time}-${row.end_time} 的预约吗？`,
      `${action}预约`,
      { type: status === 1 ? 'success' : 'warning', confirmButtonText: `确定${action}`, cancelButtonText: '取消' }
    )
  } catch {
    return
  }

  await auditReservationApi(row.id, status)
  ElMessage.success(`已${action}`)
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
.pending-badge {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 8px 14px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 500;
  color: #b45309;
  background: #fffbeb;
  border: 1px solid #fde68a;
}

.person {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.cell-lab {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.cell-lab strong {
  font-size: 13.5px;
}

.eq {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11.5px;
  color: var(--accent);
}

.time {
  font-variant-numeric: tabular-nums;
  color: var(--ink-700);
}

.remark {
  color: var(--ink-500);
  font-size: 12.5px;
}

.noop {
  color: var(--ink-300);
  font-size: 12.5px;
}

.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 18px;
}
</style>
