/**
 * 聊天相关 API
 * 提供创建会话和发送消息（流式）的接口封装
 */
import instance from './baseApi'
import type { ChatRequest, CreateConversationResponse } from '../types'

export const chatApi = {
  /**
   * 创建新会话
   * 后端 POST /api/conversations 返回 { conversation_id: number }
   */
  async createConversation(userId: number): Promise<CreateConversationResponse> {
    const response = await instance.post<CreateConversationResponse>('/conversations', {
      user_id: userId,
    })
    return response.data
  },

  /**
   * 发送聊天消息（流式）
   * 后端 POST /api/chat 返回 text/event-stream
   *
   * 使用 fetch 而非 axios，因为 axios 的 responseType: 'stream' 在浏览器端
   * 无法正确获取 ReadableStream，fetch 是获取流式响应的正确方式。
   */
  async sendMessageStream(request: ChatRequest): Promise<Response> {
    const token = sessionStorage.getItem('token')
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(request),
    })
    return response
  },
}