import request from '@/utils/request'

/** params: { page, page_size, keywords, status } */
export function getLabListApi(params) {
  return request.get('/lab/list', { params })
}

export function getLabApi(id) {
  return request.get(`/lab/${id}`)
}

export function createLabApi(data) {
  return request.post('/lab', data)
}

export function updateLabApi(id, data) {
  return request.put(`/lab/${id}`, data)
}

export function deleteLabApi(id) {
  return request.delete(`/lab/${id}`)
}
