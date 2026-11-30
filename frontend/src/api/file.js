import request from '@/utils/request'

/** 上传文件，返回 { url, disk_name, original_name, size } */
export function uploadFileApi(file) {
  const form = new FormData()
  form.append('file', file)
  return request.post('/files/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}
