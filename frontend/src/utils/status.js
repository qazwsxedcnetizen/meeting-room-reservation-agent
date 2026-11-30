/** 预约状态：0 待审核 / 1 已通过 / 2 已拒绝 / 3 已取消 */
export const RESERVATION_STATUS = {
  0: { text: '待审核', type: 'warning' },
  1: { text: '已通过', type: 'success' },
  2: { text: '已拒绝', type: 'danger' },
  3: { text: '已取消', type: 'info' }
}

export function statusText(status) {
  return RESERVATION_STATUS[status]?.text || '未知'
}

export function statusType(status) {
  return RESERVATION_STATUS[status]?.type || 'info'
}

/** 会议室/设备状态：1 正常，0 关闭/维修 */
export function openText(status) {
  return Number(status) === 1 ? '开放' : '关闭'
}

export function equipmentStatusText(status) {
  return Number(status) === 1 ? '正常' : '维修'
}
