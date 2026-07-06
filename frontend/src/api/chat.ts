import { useAuthStore } from '@/stores/auth'

/**
 * SSE 流式聊天 - 使用 fetch 实现（Axios 不支持流式）
 */
export async function sendChatMessage(
  conversationId: number,
  message: string,
  callbacks: {
    onToken: (token: string) => void
    onSources: (sources: any[]) => void
    onDone: () => void
    onError: (error: string) => void
  },
): Promise<void> {
  const authStore = useAuthStore()

  try {
    const response = await fetch(`/api/chat/${conversationId}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${authStore.token}`,
      },
      body: JSON.stringify({ message }),
    })

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}))
      callbacks.onError(errData.detail || `请求失败 (${response.status})`)
      return
    }

    const reader = response.body?.getReader()
    if (!reader) {
      callbacks.onError('不支持流式读取')
      return
    }

    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })

      // 解析 SSE 事件
      const lines = buffer.split('\n')
      buffer = lines.pop() || '' // 保留最后一个不完整的行

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))

            if (data.token !== undefined) {
              callbacks.onToken(data.token)
            }
            if (data.sources) {
              callbacks.onSources(data.sources)
            }
            if (data.done) {
              callbacks.onDone()
            }
            if (data.error) {
              callbacks.onError(data.error)
            }
          } catch {
            // 忽略解析错误
          }
        }
      }
    }

    // 处理剩余的 buffer
    if (buffer.startsWith('data: ')) {
      try {
        const data = JSON.parse(buffer.slice(6))
        if (data.done) callbacks.onDone()
      } catch { /* ignore */ }
    }
  } catch (e: any) {
    callbacks.onError(e.message || '网络错误')
  }
}

/**
 * 重新生成最后一条回答
 */
export async function regenerateMessage(
  conversationId: number,
  callbacks: {
    onToken: (token: string) => void
    onSources: (sources: any[]) => void
    onDone: () => void
    onError: (error: string) => void
  },
): Promise<void> {
  const authStore = useAuthStore()

  try {
    const response = await fetch(`/api/chat/${conversationId}/regenerate`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${authStore.token}`,
      },
    })

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}))
      callbacks.onError(errData.detail || '请求失败')
      return
    }

    const reader = response.body?.getReader()
    if (!reader) {
      callbacks.onError('不支持流式读取')
      return
    }

    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            if (data.token !== undefined) callbacks.onToken(data.token)
            if (data.sources) callbacks.onSources(data.sources)
            if (data.done) callbacks.onDone()
            if (data.error) callbacks.onError(data.error)
          } catch { /* ignore */ }
        }
      }
    }
  } catch (e: any) {
    callbacks.onError(e.message || '网络错误')
  }
}
