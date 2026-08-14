/**
 * 聊天状态管理
 * 使用 Zustand 管理会话列表、当前会话、消息列表、流式响应内容
 * 提供选择会话、创建会话、发送消息、工具确认等操作
 */
import { create } from 'zustand'
import type { Conversation, Message, ToolCallInfo } from '../types'
import { chatApi } from '../api/chatApi'

interface PendingToolCall {
  tools: ToolCallInfo[]
  messages: Message[]
  conversationId: number
}

interface ChatState {
  conversations: Conversation[]
  currentConversation: Conversation | null
  messages: Message[]
  isLoading: boolean
  isStreaming: boolean
  streamContent: string
  selectedConversationId: number | null
  pendingToolCall: PendingToolCall | null

  // Actions
  selectConversation: (conversation: Conversation) => void
  createConversation: (userId: number) => Promise<Conversation>
  addMessage: (message: Message) => void
  setStreamContent: (content: string) => void
  setIsStreaming: (isStreaming: boolean) => void
  setPendingToolCall: (pending: PendingToolCall | null) => void
  clearMessages: () => void
}

export const useChatStore = create<ChatState>((set, get) => ({
  conversations: [],
  currentConversation: null,
  messages: [],
  isLoading: false,
  isStreaming: false,
  streamContent: '',
  selectedConversationId: null,
  pendingToolCall: null,

  selectConversation: (conversation: Conversation) => {
    set({
      currentConversation: conversation,
      selectedConversationId: conversation.id,
      messages: [],
      streamContent: '',
    })
  },

  createConversation: async (userId: number) => {
    const result = await chatApi.createConversation(userId)
    const conversation: Conversation = {
      id: result.conversation_id,
      user_id: userId,
      title: '新会话',
    }
    set((state) => ({
      conversations: [conversation, ...state.conversations],
      currentConversation: conversation,
      messages: [],
      streamContent: '',
      selectedConversationId: conversation.id,
    }))
    return conversation
  },

  addMessage: (message: Message) => {
    set((state) => ({ messages: [...state.messages, message] }))
  },

  setStreamContent: (content: string) => {
    set({ streamContent: content })
  },

  setIsStreaming: (isStreaming: boolean) => {
    set({ isStreaming })
  },

  setPendingToolCall: (pending: PendingToolCall | null) => {
    set({ pendingToolCall: pending })
  },

  clearMessages: () => {
    set({ messages: [], streamContent: '' })
  },
}))