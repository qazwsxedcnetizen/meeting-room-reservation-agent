import axios from 'axios'
import { ElMessage } from 'element-plus'
import { getToken, clearAuth } from './auth'

const request = axios.create({
  baseURL: '/api',
  timeout: 30000
})

// 请求拦截：统一带上 token
request.interceptors.request.use(
  (config) => {
    const token = getToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 响应拦截：把 { code, message, data } 拆开
request.interceptors.response.use(
  (response) => {
    const res = response.data

    if (res.code !== 200) {
      ElMessage.error(res.message || '请求失败')

      // 后端业务码 401 / HTTP 401 都当作登录失效
      if (res.code === 401) {
        clearAuth()
        setTimeout(() => {
          window.location.href = '/login'
        }, 600)
      }
      return Promise.reject(new Error(res.message || '请求失败'))
    }

    return res
  },
  (error) => {
    const status = error.response?.status
    const message =
      error.response?.data?.message ||
      (status === 401 ? '登录已过期，请重新登录' : error.message) ||
      '网络异常'

    ElMessage.error(message)

    if (status === 401) {
      clearAuth()
      setTimeout(() => {
        window.location.href = '/login'
      }, 600)
    }

    return Promise.reject(error)
  }
)

export default request
