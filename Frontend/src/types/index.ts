/**
 * 类型定义文件
 * 定义应用中使用的所有 TypeScript 接口类型
 */
export interface User {
  id: number
  username: string
  email: string
  status: string
  created_at: string
  last_login?: string | null
}

export interface Message {
  role: 'user' | 'assistant'
  content: string
}

export interface Conversation {
  id: number
  user_id?: number
  title?: string
  created_at?: string
  updated_at?: string
}

export interface LoginRequest {
  email: string
  password: string
}

export interface RegisterRequest {
  username: string
  email: string
  password: string
}

export interface TokenResponse {
  access_token: string
  token_type?: string
}

export interface ChatRequest {
  messages: Message[]
  user_id: number
  conversation_id: number
  tool_approved?: boolean | null
}

export interface ToolCallInfo {
  name: string
  arguments: Record<string, string>
}

export interface ToolConfirmEvent {
  type: 'tool_confirm'
  tools: ToolCallInfo[]
}

export interface CreateConversationResponse {
  conversation_id: number
}