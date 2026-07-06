import request from './request'

export const authAPI = {
  login(data: { username: string; password: string }) {
    return request.post('/auth/login', data)
  },
  register(data: { username: string; password: string; email?: string }) {
    return request.post('/auth/register', data)
  },
  changePassword(data: { old_password: string; new_password: string }) {
    return request.post('/auth/change-password', data)
  },
  getMe() {
    return request.get('/auth/me')
  },
}
