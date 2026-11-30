import { createRouter, createWebHistory } from 'vue-router'
import { ElMessage } from 'element-plus'

import { getToken } from '@/utils/auth'
import { currentUser, setCurrentUser } from '@/utils/user'
import { getUserInfoApi } from '@/api/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '登录', public: true }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/Register.vue'),
    meta: { title: '注册', public: true }
  },
  {
    path: '/',
    component: () => import('@/layouts/Layout.vue'),
    redirect: '/home',
    children: [
      {
        path: 'home',
        name: 'Home',
        component: () => import('@/views/Home.vue'),
        meta: { title: '首页' }
      },
      {
        path: 'labs',
        name: 'LabList',
        component: () => import('@/views/LabList.vue'),
        meta: { title: '会议室列表' }
      },
      {
        path: 'labs/:id/equipments',
        name: 'LabEquipment',
        component: () => import('@/views/LabEquipment.vue'),
        meta: { title: '会议室设备' }
      },
      {
        path: 'reservations',
        name: 'MyReservation',
        component: () => import('@/views/MyReservation.vue'),
        meta: { title: '我的预约' }
      },
      {
        path: 'audit',
        name: 'AuditReservation',
        component: () => import('@/views/AuditReservation.vue'),
        meta: { title: '预约审核', admin: true }
      },
      {
        path: 'users',
        name: 'UserManage',
        component: () => import('@/views/User.vue'),
        meta: { title: '用户管理', admin: true }
      },
      {
        path: 'lab-manage',
        name: 'LabManage',
        component: () => import('@/views/Lab.vue'),
        meta: { title: '会议室管理', admin: true }
      },
      {
        path: 'equipment-manage',
        name: 'EquipmentManage',
        component: () => import('@/views/Equipment.vue'),
        meta: { title: '设备管理', admin: true }
      },
      {
        path: 'ai',
        name: 'AIChat',
        component: () => import('@/views/AIChat.vue'),
        meta: { title: 'AI 助手' }
      },
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('@/views/Profile.vue'),
        meta: { title: '个人信息' }
      },
      {
        path: 'password',
        name: 'Password',
        component: () => import('@/views/Password.vue'),
        meta: { title: '修改密码' }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/home'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 })
})

router.beforeEach(async (to) => {
  document.title = to.meta.title
    ? `${to.meta.title} · 会议室预约系统`
    : '会议室预约系统'

  const token = getToken()

  if (to.meta.public) {
    return token ? '/home' : true
  }

  if (!token) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }

  // 刷新页面后 store 是空的，补拉一次用户信息
  if (!currentUser.id) {
    try {
      const res = await getUserInfoApi()
      setCurrentUser(res.data)
    } catch {
      return { path: '/login' }
    }
  }

  if (to.meta.admin && currentUser.role !== 'admin') {
    ElMessage.error('无权限访问该页面')
    return '/home'
  }

  return true
})

export default router
