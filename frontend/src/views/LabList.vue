<template>
  <div class="page">
    <header class="page-head">
      <div>
        <h1 class="page-title">会议室列表</h1>
        <p class="page-desc">挑一间会议室，查看设备并预约开放时段</p>
      </div>
    </header>

    <div class="toolbar">
      <el-input
        v-model="query.keywords"
        placeholder="搜索会议室名称或位置"
        clearable
        style="width: 260px"
        @keyup.enter="reload"
        @clear="reload"
      >
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>

      <el-radio-group v-model="query.status" @change="reload">
        <el-radio-button :value="null">全部</el-radio-button>
        <el-radio-button :value="1">开放中</el-radio-button>
        <el-radio-button :value="0">已关闭</el-radio-button>
      </el-radio-group>

      <div class="spacer"></div>

      <el-button :icon="Refresh" circle @click="reload" />
    </div>

    <div v-loading="loading" class="grid">
      <article
        v-for="(lab, index) in list"
        :key="lab.id"
        class="lab-card card card--hover"
      >
        <div class="cover" :style="coverStyle(lab, index)">
          <span class="cover-initial">{{ (lab.name || '会').slice(0, 1) }}</span>
          <span class="cover-status" :class="{ off: lab.status !== 1 }">
            <i class="dot"></i>{{ lab.status === 1 ? '开放中' : '已关闭' }}
          </span>
          <span class="cover-code">MR-{{ String(lab.id).padStart(3, '0') }}</span>
        </div>

        <div class="body">
          <h2 class="name">{{ lab.name }}</h2>
          <p class="location">
            <el-icon><LocationInformation /></el-icon>
            {{ lab.location || '位置待补充' }}
          </p>

          <div class="chips">
            <span class="chip">
              <el-icon><Clock /></el-icon>
              {{ lab.open_time || '—' }} - {{ lab.close_time || '—' }}
            </span>
            <span class="chip">
              <el-icon><UserFilled /></el-icon>
              可容纳 {{ lab.capacity || 0 }} 人
            </span>
          </div>

          <p class="desc">{{ lab.description || '暂无简介' }}</p>

          <div class="actions">
            <el-button text type="primary" @click="goEquipments(lab)">
              查看设备
            </el-button>
            <el-button
              type="primary"
              :disabled="lab.status !== 1"
              @click="openReserve(lab)"
            >
              立即预约
            </el-button>
          </div>
        </div>
      </article>
    </div>

    <div v-if="!loading && !list.length" class="empty-block card">
      <el-icon style="font-size: 30px"><OfficeBuilding /></el-icon>
      <p>没有找到符合条件的会议室</p>
    </div>

    <div class="pager" v-if="total > query.page_size">
      <el-pagination
        v-model:current-page="query.page"
        :page-size="query.page_size"
        :total="total"
        layout="prev, pager, next"
        background
        @current-change="loadData"
      />
    </div>

    <ReserveDialog
      v-model="reserveVisible"
      :lab="activeLab"
      @success="reload"
    />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Refresh } from '@element-plus/icons-vue'

import ReserveDialog from '@/components/ReserveDialog.vue'
import { getLabListApi } from '@/api/lab'

const router = useRouter()

const loading = ref(false)
const list = ref([])
const total = ref(0)

const query = reactive({
  page: 1,
  page_size: 9,
  keywords: '',
  status: null
})

const reserveVisible = ref(false)
const activeLab = ref(null)

const COVERS = [
  'linear-gradient(135deg, #6366f1, #22d3ee)',
  'linear-gradient(135deg, #0ea5e9, #6366f1)',
  'linear-gradient(135deg, #8b5cf6, #ec4899)',
  'linear-gradient(135deg, #10b981, #0ea5e9)',
  'linear-gradient(135deg, #f59e0b, #ef4444)',
  'linear-gradient(135deg, #14b8a6, #6366f1)'
]

function coverStyle(lab, index) {
  const background = COVERS[(lab.id ?? index) % COVERS.length]
  return lab.img
    ? { background: `url(${lab.img}) center/cover no-repeat` }
    : { background }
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

function goEquipments(lab) {
  router.push(`/labs/${lab.id}/equipments`)
}

function openReserve(lab) {
  activeLab.value = lab
  reserveVisible.value = true
}

onMounted(loadData)
</script>

<style scoped>
.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
  min-height: 120px;
}

.lab-card {
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.cover {
  position: relative;
  height: 116px;
  display: flex;
  align-items: center;
  padding: 0 20px;
  color: #fff;
  overflow: hidden;
}

.cover::after {
  content: '';
  position: absolute;
  inset: 0;
  background: radial-gradient(120px 120px at 85% 20%, rgba(255, 255, 255, 0.28), transparent 70%);
}

.cover-initial {
  position: relative;
  z-index: 1;
  font-size: 46px;
  font-weight: 800;
  opacity: 0.9;
  letter-spacing: -0.04em;
  text-shadow: 0 10px 30px rgba(0, 0, 0, 0.18);
}

.cover-status {
  position: absolute;
  top: 12px;
  right: 12px;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11.5px;
  color: #0f172a;
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(6px);
}

.cover-status.off {
  color: #64748b;
}

.cover-status.off .dot {
  background: #94a3b8;
}

.cover-code {
  position: absolute;
  right: 14px;
  bottom: 10px;
  z-index: 1;
  font-size: 11px;
  letter-spacing: 0.14em;
  opacity: 0.75;
}

.body {
  padding: 16px 18px 18px;
  display: flex;
  flex-direction: column;
  flex: 1;
}

.name {
  margin: 0 0 6px;
  font-size: 16px;
  letter-spacing: -0.01em;
}

.location {
  display: flex;
  align-items: center;
  gap: 5px;
  margin: 0 0 12px;
  font-size: 12.5px;
  color: var(--ink-500);
}

.chips {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 9px;
  border-radius: 8px;
  font-size: 11.5px;
  color: var(--ink-700);
  background: var(--ink-100);
}

.desc {
  margin: 0 0 16px;
  font-size: 12.5px;
  line-height: 1.65;
  color: var(--ink-400);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 42px;
}

.actions {
  margin-top: auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding-top: 12px;
  border-top: 1px solid var(--ink-100);
}

.actions .el-button {
  margin-left: 0;
}

.pager {
  display: flex;
  justify-content: center;
  margin-top: 24px;
}

@media (max-width: 1200px) {
  .grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 720px) {
  .grid {
    grid-template-columns: 1fr;
  }
}
</style>
