<template>
  <div class="page">
    <!-- Hero -->
    <section class="hero card">
      <div class="hero-main">
        <p class="eyebrow">
          <span class="dot"></span>
          {{ todayText }}
        </p>
        <h1>
          {{ greeting }}，{{ currentUser.name || currentUser.username }}
        </h1>
        <p class="hero-sub">
          {{ isAdmin ? '这里是今天的会议室运行概览，记得及时处理待审核的预约。' : '选一间会议室，挑一个时间段，剩下的交给我们。' }}
        </p>

        <div class="hero-actions">
          <el-button type="primary" size="large" round @click="router.push('/labs')">
            <el-icon><OfficeBuilding /></el-icon>
            <span>去预约会议室</span>
          </el-button>
          <el-button size="large" round plain @click="router.push('/ai')">
            <el-icon><ChatDotRound /></el-icon>
            <span>问问 AI 助手</span>
          </el-button>
        </div>
      </div>

      <div class="hero-art">
        <div class="ring ring-1"></div>
        <div class="ring ring-2"></div>
        <div class="orb">
          <el-icon><Cpu /></el-icon>
        </div>
      </div>
    </section>

    <!-- 统计 -->
    <section class="stats">
      <article v-for="s in stats" :key="s.label" class="stat card">
        <div class="stat-icon" :style="{ background: s.bg, color: s.color }">
          <el-icon><component :is="s.icon" /></el-icon>
        </div>
        <div class="stat-body">
          <span class="stat-label">{{ s.label }}</span>
          <strong class="stat-value">{{ s.value }}</strong>
        </div>
      </article>
    </section>

    <div class="columns">
      <!-- 最近预约 -->
      <section class="card card--pad">
        <header class="block-head">
          <div>
            <h2>{{ isAdmin ? '最新预约' : '我的预约' }}</h2>
            <p>最近 5 条记录</p>
          </div>
          <router-link :to="isAdmin ? '/audit' : '/reservations'" class="more">
            查看全部
            <el-icon><ArrowRight /></el-icon>
          </router-link>
        </header>

        <div v-if="loading" class="skeleton">
          <div v-for="i in 3" :key="i" class="skeleton-row"></div>
        </div>

        <div v-else-if="!recent.length" class="empty-block">
          <p>还没有预约记录</p>
          <el-button type="primary" text @click="router.push('/labs')">去预约</el-button>
        </div>

        <ul v-else class="recent">
          <li v-for="item in recent" :key="item.id">
            <div class="recent-main">
              <strong>{{ item.lab_name || '会议室' }}</strong>
              <span>
                {{ item.date }} · {{ item.start_time }} - {{ item.end_time }}
                <em v-if="item.type === '设备'">{{ item.equipment_name }}</em>
              </span>
            </div>
            <el-tag :type="statusType(item.status)" effect="light" round size="small">
              {{ statusText(item.status) }}
            </el-tag>
          </li>
        </ul>
      </section>

      <!-- 快捷入口 -->
      <section class="card card--pad shortcuts">
        <header class="block-head">
          <div>
            <h2>快捷入口</h2>
            <p>常用功能一步直达</p>
          </div>
        </header>

        <div class="shortcut-grid">
          <router-link
            v-for="item in shortcuts"
            :key="item.path"
            :to="item.path"
            class="shortcut"
          >
            <span class="shortcut-icon" :style="{ background: item.bg, color: item.color }">
              <el-icon><component :is="item.icon" /></el-icon>
            </span>
            <strong>{{ item.label }}</strong>
            <small>{{ item.desc }}</small>
          </router-link>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { currentUser, isAdmin as adminCheck } from '@/utils/user'
import { statusText, statusType } from '@/utils/status'
import { getLabListApi } from '@/api/lab'
import { getEquipmentListApi } from '@/api/equipment'
import { getReservationListApi } from '@/api/reservation'

const router = useRouter()
const isAdmin = computed(() => adminCheck())

const loading = ref(true)
const recent = ref([])
const counts = ref({ labs: 0, equipments: 0, reservations: 0, pending: 0 })

const todayText = computed(() => {
  const now = new Date()
  const week = ['日', '一', '二', '三', '四', '五', '六'][now.getDay()]
  return `${now.getFullYear()} 年 ${now.getMonth() + 1} 月 ${now.getDate()} 日 · 星期${week}`
})

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 6) return '夜深了'
  if (hour < 11) return '早上好'
  if (hour < 14) return '中午好'
  if (hour < 18) return '下午好'
  return '晚上好'
})

const stats = computed(() => [
  {
    label: '开放会议室',
    value: counts.value.labs,
    icon: 'OfficeBuilding',
    bg: '#eef2ff',
    color: '#4f46e5'
  },
  {
    label: '在册设备',
    value: counts.value.equipments,
    icon: 'Cpu',
    bg: '#ecfeff',
    color: '#0891b2'
  },
  {
    label: isAdmin.value ? '全部预约' : '我的预约',
    value: counts.value.reservations,
    icon: 'Calendar',
    bg: '#ecfdf5',
    color: '#059669'
  },
  {
    label: '待审核',
    value: counts.value.pending,
    icon: 'AlarmClock',
    bg: '#fffbeb',
    color: '#d97706'
  }
])

const shortcuts = computed(() => {
  const common = [
    { path: '/labs', label: '预约会议室', desc: '查看开放时段', icon: 'OfficeBuilding', bg: '#eef2ff', color: '#4f46e5' },
    { path: '/reservations', label: '我的预约', desc: '查看进度 / 取消', icon: 'Calendar', bg: '#ecfdf5', color: '#059669' },
    { path: '/ai', label: 'AI 助手', desc: '问规则、查设备', icon: 'ChatDotRound', bg: '#ecfeff', color: '#0891b2' }
  ]
  if (!isAdmin.value) return common

  return [
    { path: '/audit', label: '预约审核', desc: '处理待审核', icon: 'DocumentChecked', bg: '#fffbeb', color: '#d97706' },
    { path: '/lab-manage', label: '会议室管理', desc: '新增 / 编辑', icon: 'Management', bg: '#eef2ff', color: '#4f46e5' },
    { path: '/equipment-manage', label: '设备管理', desc: '维护设备台账', icon: 'Cpu', bg: '#ecfeff', color: '#0891b2' }
  ]
})

async function loadData() {
  loading.value = true
  try {
    const [labs, equipments, reservations, pending] = await Promise.all([
      getLabListApi({ page: 1, page_size: 1, status: 1 }),
      getEquipmentListApi({ page: 1, page_size: 1 }),
      getReservationListApi({ page: 1, page_size: 5 }),
      getReservationListApi({ page: 1, page_size: 1, status: 0 })
    ])

    counts.value = {
      labs: labs.data.total || 0,
      equipments: equipments.data.total || 0,
      reservations: reservations.data.total || 0,
      pending: pending.data.total || 0
    }
    recent.value = reservations.data.list || []
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
/* ---------------- Hero ---------------- */
.hero {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 36px 40px;
  margin-bottom: 20px;
  overflow: hidden;
  color: #e2e8f0;
  border: none;
  background:
    radial-gradient(560px 320px at 88% 10%, rgba(6, 182, 212, 0.35), transparent 62%),
    radial-gradient(520px 320px at 6% 100%, rgba(99, 102, 241, 0.45), transparent 60%),
    linear-gradient(120deg, #0b1220, #16223b 60%, #0d1729);
  box-shadow: var(--shadow-lg);
}

.hero-main {
  position: relative;
  z-index: 2;
  max-width: 560px;
}

.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 16px;
  padding: 6px 12px;
  border-radius: 999px;
  font-size: 12px;
  color: #9fb0c9;
  background: rgba(148, 163, 184, 0.12);
  border: 1px solid rgba(148, 163, 184, 0.16);
}

.eyebrow .dot {
  background: #34d399;
  box-shadow: 0 0 0 3px rgba(52, 211, 153, 0.16);
}

.hero h1 {
  margin: 0 0 10px;
  font-size: 30px;
  letter-spacing: -0.02em;
  color: #f8fafc;
}

.hero-sub {
  margin: 0 0 26px;
  color: #93a3bb;
  font-size: 13.5px;
  line-height: 1.8;
  max-width: 460px;
}

.hero-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.hero-actions :deep(.el-button--primary) {
  background: linear-gradient(120deg, var(--brand-600), var(--accent));
  border: none;
  box-shadow: 0 14px 30px -14px rgba(79, 70, 229, 1);
}

.hero-actions :deep(.el-button.is-plain) {
  color: #cbd5e1;
  background: rgba(148, 163, 184, 0.1);
  border-color: rgba(148, 163, 184, 0.25);
}

.hero-art {
  position: relative;
  width: 220px;
  height: 160px;
  flex: 0 0 220px;
  display: grid;
  place-items: center;
}

.orb {
  width: 84px;
  height: 84px;
  display: grid;
  place-items: center;
  font-size: 34px;
  color: #c7d2fe;
  border-radius: 26px;
  background: linear-gradient(140deg, rgba(99, 102, 241, 0.55), rgba(6, 182, 212, 0.35));
  border: 1px solid rgba(165, 180, 252, 0.35);
  box-shadow: 0 30px 60px -30px rgba(99, 102, 241, 1);
  animation: float 7s ease-in-out infinite;
}

.ring {
  position: absolute;
  border-radius: 50%;
  border: 1px solid rgba(148, 163, 184, 0.18);
}

.ring-1 {
  width: 150px;
  height: 150px;
}

.ring-2 {
  width: 210px;
  height: 210px;
  border-color: rgba(148, 163, 184, 0.1);
}

@keyframes float {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-10px);
  }
}

/* ---------------- 统计 ---------------- */
.stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 20px;
}

.stat {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}

.stat:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
}

.stat-icon {
  width: 44px;
  height: 44px;
  flex: 0 0 44px;
  display: grid;
  place-items: center;
  font-size: 20px;
  border-radius: 13px;
}

.stat-body {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.stat-label {
  font-size: 12.5px;
  color: var(--ink-500);
}

.stat-value {
  font-size: 24px;
  line-height: 1.1;
  letter-spacing: -0.02em;
}

/* ---------------- 两栏 ---------------- */
.columns {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr);
  gap: 16px;
}

.block-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.block-head h2 {
  margin: 0;
  font-size: 16px;
  letter-spacing: -0.01em;
}

.block-head p {
  margin: 4px 0 0;
  font-size: 12.5px;
  color: var(--ink-400);
}

.more {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12.5px;
  color: var(--brand-600);
  font-weight: 500;
}

.recent {
  list-style: none;
  margin: 0;
  padding: 0;
}

.recent li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 13px 12px;
  border-radius: 12px;
  transition: background 0.16s ease;
}

.recent li:hover {
  background: var(--brand-50);
}

.recent li + li {
  border-top: 1px solid var(--ink-100);
}

.recent-main strong {
  display: block;
  font-size: 13.5px;
  margin-bottom: 3px;
}

.recent-main span {
  font-size: 12.5px;
  color: var(--ink-500);
}

.recent-main em {
  font-style: normal;
  margin-left: 8px;
  padding: 1px 8px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: #0e7490;
  font-size: 11.5px;
}

.skeleton-row {
  height: 46px;
  border-radius: 10px;
  margin-bottom: 10px;
  background: linear-gradient(90deg, #f1f5f9 25%, #e9eef5 37%, #f1f5f9 63%);
  background-size: 400% 100%;
  animation: shimmer 1.4s ease infinite;
}

@keyframes shimmer {
  0% {
    background-position: 100% 50%;
  }
  100% {
    background-position: 0 50%;
  }
}

/* ---------------- 快捷入口 ---------------- */
.shortcut-grid {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.shortcut {
  display: grid;
  grid-template-columns: 42px 1fr;
  grid-template-rows: auto auto;
  column-gap: 12px;
  align-items: center;
  padding: 12px;
  border-radius: 13px;
  border: 1px solid transparent;
  transition: all 0.16s ease;
}

.shortcut:hover {
  background: #fbfcff;
  border-color: var(--ink-200);
  transform: translateX(2px);
}

.shortcut-icon {
  grid-row: span 2;
  width: 42px;
  height: 42px;
  display: grid;
  place-items: center;
  font-size: 19px;
  border-radius: 12px;
}

.shortcut strong {
  font-size: 13.5px;
}

.shortcut small {
  font-size: 12px;
  color: var(--ink-400);
}

@media (max-width: 1100px) {
  .stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .columns {
    grid-template-columns: 1fr;
  }
  .hero-art {
    display: none;
  }
}

@media (max-width: 640px) {
  .hero {
    padding: 26px 22px;
  }
  .hero h1 {
    font-size: 23px;
  }
}
</style>
