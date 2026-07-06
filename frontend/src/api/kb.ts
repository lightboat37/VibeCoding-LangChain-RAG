import request from './request'

export const kbAPI = {
  // 文档列表
  list(params?: { page?: number; page_size?: number; search?: string; status?: string }) {
    return request.get('/kb/documents', { params })
  },
  // 获取文档详情
  get(id: number) {
    return request.get(`/kb/documents/${id}`)
  },
  // 查询处理状态
  getStatus(id: number) {
    return request.get(`/kb/documents/${id}/status`)
  },
  // 上传文档
  upload(formData: FormData) {
    return request.post('/kb/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
    })
  },
  // 删除文档
  delete(id: number) {
    return request.delete(`/kb/documents/${id}`)
  },
  // 重新处理
  reprocess(id: number) {
    return request.post(`/kb/documents/${id}/reprocess`)
  },
  // 统计信息
  stats() {
    return request.get('/kb/stats')
  },
}
