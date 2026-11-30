<template>
  <div class="page">
    <router-link to="/labs" class="back">
      <el-icon><ArrowLeft /></el-icon>
      返回会议室列表
    </router-link>

    <section class="lab-head card">
      <div class="lab-info">
        <span class="lab-badge">
          <el-icon><OfficeBuilding /></el-icon>
        </span>
        <div>
          <h1>{{ lab?.name || '会议室' }}</h1>
          <p>
            <el-icon><LocationInformation /></el-icon>
            {{ lab?.location || '位置待补充' }}
            <span class="sep">·</span>
            <el-icon><Clock /></el-icon>
            {{ lab?.open_time || '—' }} - {{ lab?.close_time || '—' }}
            <span class="sep">·</span>
            <el-icon><UserFilled /></el-icon>
            可容纳 {{ lab?.capacity || 0 }} 人
          </p>
        </div>
      </div>

      <div class="lab-actions">
        <el-tag :type="lab?.status === 1 ? 'success' : 'info'" round effect="light">
          {{ lab?.status === 1 ? '开放中' : '已关闭' }}
        </el-tag>
        <el-button
          type="primary"
          :disabled="lab?.status !== 1"
          @click="openReserve()"
        >
          预约本会议室
        </el-button>
      </div>
    </section>

    <p class="section-title">
      设备清单
      <span>共 {{ total }} 台</span>
    </p>

    <div v-loading="loading" class="grid">
      <article
        v-for="item in equipments"
        :key="item.id"
        class="eq-card card card--hover"
      >
        <div class="eq-top">
          <span class="eq-icon" :class="{ broken: item.status !== 1 }">
            <el-icon><Cpu /></el-icon>
          </span>
          <el-tag
            :type="item.status === 1 ? 'success' : 'danger'"
            effect="light"
            round
            size="small"
          >
            {{ item.status === 1 ? '可预约' : '维修中' }}
          </el-tag>
        </div>

        <h3>{{ item.name }}</h3>
        <p class="spec">{{ item.spec || '暂无型号信息' }}</p>
        <p class="desc">{{ item.description || '暂无说明' }}</p>

        <div class="eq-foot">
          <span class="qty">数量 {{ item.quantity }} 台</span>
          <el-button
            size="small"
            type="primary"
            plain
            :disabled="item.status !== 1 || lab?.status !== 1"
            @click="openReserve(item)"
          >
            预约此设备
          </el-button>
        </div>
      </article>
    </div>

    <div v-if="!loading && !equipments.length" class="empty-block card">
      <el-icon style="font-size: 30px"><Box /></el-icon>
      <p>这间会议室还没有登记设备</p>
    </div>

    <div class="pager" v-if="total > query.page_size">
      <el-pagination
        v-model:current-page="query.page"
        :page-size="query.page_size"
        :total="total"
        layout="prev, pager, next"
        background
        @current-change="loadEquipments"
      />
    </div>

    <ReserveDialog
      v-model="reserveVisible"
      :lab="lab"
      :equipment="activeEquipment"
      @success="loadEquipments"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'

import ReserveDialog from '@/components/ReserveDialog.vue'
import { getLabApi } from '@/api/lab'
import { getEquipmentListApi } from '@/api/equipment'

const route = useRoute()
const labId = computed(() => Number(route.params.id))

const loading = ref(false)
const lab = ref(null)
const equipments = ref([])
const total = ref(0)

const query = reactive({ page: 1, page_size: 9 })

const reserveVisible = ref(false)
const activeEquipment = ref(null)

async function loadLab() {
  const res = await getLabApi(labId.value)
  lab.value = res.data
}

async function loadEquipments() {
  loading.value = true
  try {
    const res = await getEquipmentListApi({
      page: query.page,
      page_size: query.page_size,
      lab_id: labId.value
    })
    equipments.value = res.data.list || []
    total.value = res.data.total || 0
  } finally {
    loading.value = false
  }
}

function openReserve(equipment = null) {
  activeEquipment.value = equipment
  reserveVisible.value = true
}

onMounted(async () => {
  await loadLab()
  await loadEquipments()
})
</script>

<style scoped>
.back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 16px;
  font-size: 13px;
  color: var(--ink-500);
  transition: color 0.16s ease;
}

.back:hover {
  color: var(--brand-600);
}

.lab-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 24px 26px;
  margin-bottom: 26px;
  background:
    radial-gradient(420px 200px at 92% -10%, #e0e7ff 0%, transparent 68%),
    var(--surface);
}

.lab-info {
  display: flex;
  align-items: center;
  gap: 16px;
  min-width: 0;
}

.lab-badge {
  width: 54px;
  height: 54px;
  flex: 0 0 54px;
  display: grid;
  place-items: center;
  font-size: 24px;
  color: #fff;
  border-radius: 16px;
  background: linear-gradient(135deg, var(--brand-600), var(--accent));
  box-shadow: 0 16px 30px -16px rgba(79, 70, 229, 0.9);
}

.lab-info h1 {
  margin: 0 0 6px;
  font-size: 21px;
  letter-spacing: -0.015em;
}

.lab-info p {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
  margin: 0;
  font-size: 12.5px;
  color: var(--ink-500);
}

.sep {
  margin: 0 4px;
  color: var(--ink-200);
}

.lab-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.section-title {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin: 0 0 14px;
  font-size: 15px;
  font-weight: 700;
}

.section-title span {
  font-size: 12px;
  font-weight: 400;
  color: var(--ink-400);
}

.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  min-height: 100px;
}

.eq-card {
  padding: 18px;
  display: flex;
  flex-direction: column;
}

.eq-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}

.eq-icon {
  width: 38px;
  height: 38px;
  display: grid;
  place-items: center;
  font-size: 18px;
  color: var(--brand-600);
  background: var(--brand-50);
  border-radius: 11px;
}

.eq-icon.broken {
  color: #b91c1c;
  background: #fef2f2;
}

.eq-card h3 {
  margin: 0 0 4px;
  font-size: 15px;
}

.spec {
  margin: 0 0 10px;
  font-size: 12px;
  color: var(--accent);
  font-weight: 500;
}

.desc {
  margin: 0 0 16px;
  font-size: 12.5px;
  line-height: 1.6;
  color: var(--ink-400);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 40px;
}

.eq-foot {
  margin-top: auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 12px;
  border-top: 1px solid var(--ink-100);
}

.qty {
  font-size: 12px;
  color: var(--ink-500);
}

.pager {
  display: flex;
  justify-content: center;
  margin-top: 22px;
}

@media (max-width: 1100px) {
  .grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .lab-head {
    flex-direction: column;
    align-items: flex-start;
  }
}

@media (max-width: 700px) {
  .grid {
    grid-template-columns: 1fr;
  }
}
</style>
