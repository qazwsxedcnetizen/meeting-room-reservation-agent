import { reactive } from 'vue'
import { getStoredUser, setStoredUser } from './auth'

/** 全局共享的当前用户，改了一处所有地方都会跟着刷新 */
export const currentUser = reactive({
  id: null,
  username: '',
  name: '',
  role: '',
  avatar: '',
  email: '',
  phone: '',
  ...(getStoredUser() || {})
})

export function setCurrentUser(user) {
  const data = user || {}
  Object.keys(currentUser).forEach((key) => {
    if (!(key in data)) delete currentUser[key]
  })
  Object.assign(currentUser, data)
  setStoredUser({ ...data })
}

export function clearCurrentUser() {
  Object.keys(currentUser).forEach((key) => delete currentUser[key])
  setStoredUser(null)
}

export function isAdmin() {
  return currentUser.role === 'admin'
}

/** 头像为空时用名字首字兜底 */
export function displayName() {
  return currentUser.name || currentUser.username || '用户'
}
