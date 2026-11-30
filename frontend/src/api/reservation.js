import request from '@/utils/request'

/** params: { page, page_size, status } */
export function getReservationListApi(params) {
  return request.get('/reservation/list', { params })
}

export function createReservationApi(data) {
  return request.post('/reservation', data)
}

export function cancelReservationApi(id) {
  return request.put(`/reservation/${id}/cancel`)
}

/** status: 1 通过 / 2 拒绝 */
export function auditReservationApi(id, status) {
  return request.put(`/reservation/${id}/audit`, { status })
}
