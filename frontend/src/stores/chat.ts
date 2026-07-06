import { defineStore } from 'pinia'
import { ref } from 'vue'
import { conversationAPI } from '@/api/conversation'

export interface Message {
  id?: number
  role: 'user' | 'assistant'
  content: string
  sources?: any[]
}

export interface Conversation {
  id: number
  title: string
  updated_at: string
  message_count: number
}

export const useChatStore = defineStore('chat', () => {
  const conversations = ref<Conversation[]>([])
  const currentConversationId = ref<number | null>(null)
  const messages = ref<Message[]>([])
  const isLoading = ref(false)
  const streamingContent = ref('')

  async function loadConversations() {
    try {
      const res = await conversationAPI.list()
      conversations.value = res.data
    } catch (e) {
      console.error('加载会话列表失败', e)
    }
  }

  async function createConversation(title: string = '新对话'): Promise<number> {
    const res = await conversationAPI.create({ title })
    conversations.value.unshift({
      id: res.data.id,
      title: res.data.title,
      updated_at: res.data.updated_at,
      message_count: 0,
    })
    return res.data.id
  }

  async function loadMessages(conversationId: number) {
    try {
      const res = await conversationAPI.getDetail(conversationId)
      currentConversationId.value = conversationId
      messages.value = res.data.messages.map((m: any) => ({
        id: m.id,
        role: m.role as 'user' | 'assistant',
        content: m.content,
        sources: m.sources ? JSON.parse(m.sources) : undefined,
      }))
    } catch (e) {
      console.error('加载消息失败', e)
    }
  }

  function addUserMessage(content: string) {
    messages.value.push({ role: 'user', content })
  }

  function startStreaming() {
    isLoading.value = true
    streamingContent.value = ''
    messages.value.push({ role: 'assistant', content: '', sources: [] })
  }

  function appendStreamToken(token: string) {
    streamingContent.value += token
    const lastMsg = messages.value[messages.value.length - 1]
    if (lastMsg && lastMsg.role === 'assistant') {
      lastMsg.content = streamingContent.value
    }
  }

  function setSources(sources: any[]) {
    const lastMsg = messages.value[messages.value.length - 1]
    if (lastMsg && lastMsg.role === 'assistant') {
      lastMsg.sources = sources
    }
  }

  function finishStreaming() {
    isLoading.value = false
    streamingContent.value = ''
  }

  async function switchConversation(id: number) {
    await loadMessages(id)
    await loadConversations()
  }

  async function deleteConversation(id: number) {
    await conversationAPI.delete(id)
    if (currentConversationId.value === id) {
      currentConversationId.value = null
      messages.value = []
    }
    await loadConversations()
  }

  function reset() {
    conversations.value = []
    currentConversationId.value = null
    messages.value = []
    isLoading.value = false
    streamingContent.value = ''
  }

  return {
    conversations,
    currentConversationId,
    messages,
    isLoading,
    streamingContent,
    loadConversations,
    createConversation,
    loadMessages,
    addUserMessage,
    startStreaming,
    appendStreamToken,
    setSources,
    finishStreaming,
    switchConversation,
    deleteConversation,
    reset,
  }
})
