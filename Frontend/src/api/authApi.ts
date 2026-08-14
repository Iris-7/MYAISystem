/**
 * 认证相关 API
 * 提供登录、注册、获取当前用户信息的接口封装
 */
import instance from './baseApi'
import type { LoginRequest, RegisterRequest, TokenResponse, User } from '../types'

export const authApi = {
  async login(data: LoginRequest): Promise<TokenResponse> {
    // 后端 login(user_data: UserLogin) 是 Pydantic 模型，接收 JSON
    const response = await instance.post<TokenResponse>('/token', data)
    return response.data
  },

  async register(data: RegisterRequest): Promise<User> {
    const response = await instance.post<User>('/register', data)
    return response.data
  },

  async getCurrentUser(): Promise<User> {
    const response = await instance.get<User>('/users/me')
    return response.data
  },
}