import request from '@/utils/request'

/** params: { page, page_size, keywords, lab_id } */
export function getEquipmentListApi(params) {
  return request.get('/equipment/list', { params })
}

export function createEquipmentApi(data) {
  return request.post('/equipment', data)
}

export function updateEquipmentApi(id, data) {
  return request.put(`/equipment/${id}`, data)
}

export function deleteEquipmentApi(id) {
  return request.delete(`/equipment/${id}`)
}
