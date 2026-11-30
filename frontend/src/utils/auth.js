const TOKEN_KEY = 'lab_token'
const USER_KEY = 'lab_user'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function removeToken() {
  localStorage.removeItem(TOKEN_KEY)
}

export function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null')
  } catch {
    return null
  }
}

export function setStoredUser(user) {
  localStorage.setItem(USER_KEY, JSON.stringify(user || null))
}

export function clearAuth() {
  removeToken()
  localStorage.removeItem(USER_KEY)
}

export function isAdmin() {
  return getStoredUser()?.role === 'admin'
}
