<template>
  <div class="page">
    <header class="page-head">
      <div>
        <h1 class="page-title">我的预约</h1>
        <p class="page-desc">查看预约进度，待审核的预约可以取消</p>
      </div>
      <el-button type="primary" round @click="router.push('/labs')">
        <el-icon><Plus /></el-icon>
        <span>新的预约</span>
      </el-button>
    </header>

    <div class="card card--pad">
      <div class="toolbar">
        <el-radio-group v-model="query.status" @change="reload">
          <el-radio-button :value="null">全部</el-radio-button>
          <el-radio-button :value="0">待审核</el-radio-button>
          <el-radio-button :value="1">已通过</el-radio-button>
          <el-radio-button :value="2">已拒绝</el-radio-button>
          <el-radio-button :value="3">已取消</el-radio-button>
        </el-radio-group>

        <div class="spacer"></div>

        <el-button :icon="Refresh" circle @click="loadData" />
      </div>

      <el-table
        v-loading="loading"
        :data="list"
        row-key="id"
        :header-cell-style="{ background: '#f8fafc' }"
      >
        <el-table-column label="会议室" min-width="150">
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

        <el-table-column label="日期" prop="date" width="120" />

        <el-table-column label="时间段" width="140">
          <template #default="{ row }">
            <span class="time">{{ row.start_time }} - {{ row.end_time }}</span>
          </template>
        </el-table-column>

        <el-table-column label="备注" min-width="140">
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

        <el-table-column label="操作" width="110" align="center">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 0"
              type="danger"
              text
              size="small"
              @click="onCancel(row)"
            >
              取消预约
            </el-button>
            <span v-else class="noop">—</span>
          </template>
        </el-table-column>

        <template #empty>
          <div class="empty-block">
            <el-icon style="font-size: 28px"><Calendar /></el-icon>
            <p>还没有预约记录</p>
            <el-button type="primary" text @click="router.push('/labs')">去预约</el-button>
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
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'

import { getReservationListApi, cancelReservationApi } from '@/api/reservation'
import { statusText, statusType } from '@/utils/status'

const router = useRouter()

const loading = ref(false)
const list = ref([])
const total = ref(0)

const query = reactive({
  page: 1,
  page_size: 10,
  status: null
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
}

function reload() {
  query.page = 1
  loadData()
}

async function onCancel(row) {
  try {
    await ElMessageBox.confirm(
      `确定取消 ${row.date} ${row.start_time}-${row.end_time} 的预约吗？`,
      '取消预约',
      { type: 'warning', confirmButtonText: '确定取消', cancelButtonText: '再想想' }
    )
  } catch {
    return
  }

  await cancelReservationApi(row.id)
  ElMessage.success('预约已取消')
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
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
  color: var(--ink-200);
}

.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 18px;
}
</style>
