import request from './request'

export const conversationAPI = {
  list() {
    return request.get('/conversations')
  },
  create(data: { title?: string }) {
    return request.post('/conversations', data)
  },
  getDetail(id: number) {
    return request.get(`/conversations/${id}`)
  },
  update(id: number, data: { title: string }) {
    return request.patch(`/conversations/${id}`, data)
  },
  delete(id: number) {
    return request.delete(`/conversations/${id}`)
  },
}
