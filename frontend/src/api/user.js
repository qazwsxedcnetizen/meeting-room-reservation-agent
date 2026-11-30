import request from '@/utils/request'

export function getUserInfoApi() {
  return request.get('/user/info')
}

export function updateUserInfoApi(data) {
  return request.put('/user/update', data)
}

export function updatePasswordApi(data) {
  return request.put('/user/password', data)
}

export function getUserListApi(params) {
  return request.get('/user/list', { params })
}

export function createUserApi(data) {
  return request.post('/user', data)
}

export function updateUserApi(id, data) {
  return request.put(`/user/${id}`, data)
}

export function deleteUserApi(id) {
  return request.delete(`/user/${id}`)
}
