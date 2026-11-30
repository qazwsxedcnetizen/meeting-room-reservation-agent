<template>
  <div class="shell" :class="{ 'is-collapsed': collapsed }">
    <!-- 侧边栏 -->
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">🧪</div>
        <div class="brand-text" v-show="!collapsed">
          <strong>会议室</strong>
          <span>预约系统</span>
        </div>
      </div>

      <nav class="nav">
        <p class="nav-group" v-show="!collapsed">工作台</p>
        <router-link
          v-for="item in userMenus"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :class="{ active: isActive(item.path) }"
        >
          <el-icon class="nav-icon"><component :is="item.icon" /></el-icon>
          <span v-show="!collapsed">{{ item.label }}</span>
        </router-link>

        <template v-if="isAdmin">
          <p class="nav-group" v-show="!collapsed">管理</p>
          <router-link
            v-for="item in adminMenus"
            :key="item.path"
            :to="item.path"
            class="nav-item"
            :class="{ active: isActive(item.path) }"
          >
            <el-icon class="nav-icon"><component :is="item.icon" /></el-icon>
            <span v-show="!collapsed">{{ item.label }}</span>
          </router-link>
        </template>
      </nav>

      <div class="sidebar-foot" v-show="!collapsed">
        <span class="foot-dot"></span>
        服务运行中
      </div>
    </aside>

    <!-- 右侧主体 -->
    <div class="main">
      <header class="topbar">
        <button class="icon-btn" @click="collapsed = !collapsed" :title="collapsed ? '展开菜单' : '收起菜单'">
          <el-icon><Fold v-if="!collapsed" /><Expand v-else /></el-icon>
        </button>

        <div class="crumb">
          <span class="crumb-root">控制台</span>
          <span class="crumb-sep">/</span>
          <span class="crumb-current">{{ route.meta.title || '' }}</span>
        </div>

        <div class="topbar-right">
          <router-link to="/ai" class="ai-entry">
            <el-icon><ChatDotRound /></el-icon>
            <span>问问 AI</span>
          </router-link>

          <el-dropdown trigger="click" @command="onCommand">
            <div class="user-chip">
              <el-avatar :size="30" :src="currentUser.avatar || undefined">
                {{ initial }}
              </el-avatar>
              <div class="user-meta">
                <strong>{{ currentUser.name || currentUser.username }}</strong>
                <span>{{ isAdmin ? '管理员' : '员工' }}</span>
              </div>
              <el-icon class="caret"><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <el-icon><User /></el-icon>个人信息
                </el-dropdown-item>
                <el-dropdown-item command="password">
                  <el-icon><Lock /></el-icon>修改密码
                </el-dropdown-item>
                <el-dropdown-item command="logout" divided>
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <main class="content">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import { currentUser, isAdmin as adminCheck, clearCurrentUser } from '@/utils/user'
import { clearAuth } from '@/utils/auth'

const route = useRoute()
const router = useRouter()

const collapsed = ref(false)
const isAdmin = computed(() => adminCheck())
const initial = computed(() => (currentUser.name || currentUser.username || 'U').slice(0, 1))

const userMenus = [
  { path: '/home', label: '首页', icon: 'HomeFilled' },
  { path: '/labs', label: '会议室列表', icon: 'OfficeBuilding' },
  { path: '/reservations', label: '我的预约', icon: 'Calendar' },
  { path: '/ai', label: 'AI 助手', icon: 'ChatDotRound' }
]

const adminMenus = [
  { path: '/audit', label: '预约审核', icon: 'DocumentChecked' },
  { path: '/lab-manage', label: '会议室管理', icon: 'Management' },
  { path: '/equipment-manage', label: '设备管理', icon: 'Cpu' },
  { path: '/users', label: '用户管理', icon: 'User' }
]

function isActive(path) {
  return route.path === path || route.path.startsWith(path + '/')
}

async function onCommand(command) {
  if (command === 'profile') router.push('/profile')
  if (command === 'password') router.push('/password')
  if (command === 'logout') {
    try {
      await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
        type: 'warning',
        confirmButtonText: '退出',
        cancelButtonText: '取消'
      })
      clearAuth()
      clearCurrentUser()
      ElMessage.success('已退出登录')
      router.push('/login')
    } catch {
      /* 用户点了取消 */
    }
  }
}
</script>

<style scoped>
.shell {
  display: flex;
  min-height: 100vh;
  background:
    radial-gradient(900px 500px at 100% -10%, #e8ecff 0%, transparent 55%),
    radial-gradient(700px 400px at 0% 110%, #dff7fb 0%, transparent 50%),
    var(--canvas);
}

/* ---------------- 侧边栏 ---------------- */
.sidebar {
  width: 244px;
  flex: 0 0 244px;
  display: flex;
  flex-direction: column;
  padding: 20px 14px;
  color: #cbd5e1;
  background:
    radial-gradient(420px 220px at 10% 0%, rgba(99, 102, 241, 0.35), transparent 60%),
    linear-gradient(180deg, #0b1220 0%, #101a2e 100%);
  position: sticky;
  top: 0;
  height: 100vh;
  transition: width 0.2s ease, flex-basis 0.2s ease;
  overflow: hidden;
}

.is-collapsed .sidebar {
  width: 82px;
  flex-basis: 82px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 4px 8px 22px;
}

.brand-mark {
  width: 38px;
  height: 38px;
  flex: 0 0 38px;
  display: grid;
  place-items: center;
  font-size: 19px;
  border-radius: 12px;
  background: linear-gradient(135deg, #6366f1, #06b6d4);
  box-shadow: 0 10px 24px -10px rgba(99, 102, 241, 0.9);
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
  white-space: nowrap;
}

.brand-text strong {
  color: #f8fafc;
  font-size: 15px;
  letter-spacing: 0.01em;
}

.brand-text span {
  color: #7c8aa5;
  font-size: 11.5px;
}

.nav {
  flex: 1;
  overflow-y: auto;
}

.nav-group {
  margin: 14px 10px 8px;
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #5b6b85;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  margin-bottom: 4px;
  border-radius: 11px;
  color: #a9b6cc;
  font-size: 13.5px;
  font-weight: 500;
  white-space: nowrap;
  transition: background 0.16s ease, color 0.16s ease;
  position: relative;
}

.nav-item:hover {
  background: rgba(148, 163, 184, 0.1);
  color: #e2e8f0;
}

.nav-item.active {
  color: #fff;
  background: linear-gradient(100deg, rgba(99, 102, 241, 0.95), rgba(6, 182, 212, 0.55));
  box-shadow: 0 12px 26px -16px rgba(99, 102, 241, 1);
}

.nav-icon {
  font-size: 17px;
}

.is-collapsed .nav-item {
  justify-content: center;
  padding: 12px;
}

.sidebar-foot {
  margin-top: 18px;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(148, 163, 184, 0.08);
  color: #7c8aa5;
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.foot-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #34d399;
  box-shadow: 0 0 0 3px rgba(52, 211, 153, 0.18);
}

/* ---------------- 主体 ---------------- */
.main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.topbar {
  height: 66px;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 0 26px;
  background: rgba(255, 255, 255, 0.72);
  backdrop-filter: blur(14px);
  border-bottom: 1px solid rgba(226, 232, 240, 0.9);
  position: sticky;
  top: 0;
  z-index: 20;
}

.icon-btn {
  width: 34px;
  height: 34px;
  display: grid;
  place-items: center;
  border: 1px solid var(--ink-200);
  background: #fff;
  color: var(--ink-500);
  border-radius: 9px;
  cursor: pointer;
  transition: all 0.16s ease;
}

.icon-btn:hover {
  color: var(--brand-600);
  border-color: var(--brand-300);
}

.crumb {
  font-size: 13px;
  color: var(--ink-400);
  display: flex;
  gap: 8px;
  align-items: center;
}

.crumb-current {
  color: var(--ink-700);
  font-weight: 600;
}

.topbar-right {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 14px;
}

.ai-entry {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  height: 34px;
  padding: 0 14px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 500;
  color: #fff;
  background: linear-gradient(120deg, var(--brand-600), var(--accent));
  box-shadow: 0 10px 24px -14px rgba(79, 70, 229, 0.9);
  transition: transform 0.16s ease;
}

.ai-entry:hover {
  transform: translateY(-1px);
}

.user-chip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 5px 10px 5px 6px;
  border-radius: 999px;
  cursor: pointer;
  transition: background 0.16s ease;
}

.user-chip:hover {
  background: var(--ink-100);
}

.user-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.user-meta strong {
  font-size: 13px;
  color: var(--ink-900);
}

.user-meta span {
  font-size: 11px;
  color: var(--ink-400);
}

.caret {
  font-size: 12px;
  color: var(--ink-400);
}

.content {
  flex: 1;
  padding: 26px;
  max-width: 1360px;
  width: 100%;
  margin: 0 auto;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.16s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 900px) {
  .sidebar {
    width: 82px;
    flex-basis: 82px;
  }
  .content {
    padding: 18px 14px;
  }
  .user-meta,
  .crumb {
    display: none;
  }
}
</style>
