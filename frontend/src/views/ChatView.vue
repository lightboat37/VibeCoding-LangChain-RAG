<template>
  <AppLayout>
    <div class="chat-page">
      <ChatSidebar
        @select="handleSelectConversation"
        @new-chat="handleNewChat"
      />

      <div class="chat-main">
        <!-- 未选择会话时 -->
        <div v-if="!chatStore.currentConversationId" class="no-conversation">
          <el-icon :size="64" color="#c0c4cc"><ChatDotRound /></el-icon>
          <h2>企业级知识库问答</h2>
          <p>点击左侧"新建对话"开始提问</p>
        </div>

        <!-- 已选择会话 -->
        <ChatWindow
          v-else
          @send="handleSendMessage"
        />
      </div>
    </div>
  </AppLayout>
</template>

<script setup lang="ts">
import { onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ChatDotRound } from '@element-plus/icons-vue'
import AppLayout from '@/components/AppLayout.vue'
import ChatSidebar from '@/components/ChatSidebar.vue'
import ChatWindow from '@/components/ChatWindow.vue'
import { useChatStore } from '@/stores/chat'
import { sendChatMessage } from '@/api/chat'

const route = useRoute()
const router = useRouter()
const chatStore = useChatStore()

onMounted(async () => {
  await chatStore.loadConversations()

  // 如果 URL 中有会话 ID，加载对应会话
  const routeId = route.params.id
  if (routeId) {
    const convId = Number(routeId)
    if (!isNaN(convId)) {
      try {
        await chatStore.loadMessages(convId)
      } catch {
        chatStore.currentConversationId = null
      }
    }
  }
})

// 监听路由变化
watch(
  () => route.params.id,
  async (newId) => {
    if (newId) {
      const convId = Number(newId)
      if (!isNaN(convId)) {
        await chatStore.loadMessages(convId)
      }
    }
  },
)

async function handleSelectConversation(id: number) {
  router.push(`/chat/${id}`)
}

async function handleNewChat() {
  try {
    const newId = await chatStore.createConversation()
    router.push(`/chat/${newId}`)
  } catch {
    ElMessage.error('创建会话失败')
  }
}

async function handleSendMessage(message: string) {
  const convId = chatStore.currentConversationId
  if (!convId) return

  // 添加用户消息到界面
  chatStore.addUserMessage(message)

  // 开始流式接收
  chatStore.startStreaming()

  await sendChatMessage(convId, message, {
    onToken(token: string) {
      chatStore.appendStreamToken(token)
    },
    onSources(sources: any[]) {
      chatStore.setSources(sources)
    },
    onDone() {
      chatStore.finishStreaming()
      // 刷新会话列表（更新消息数量）
      chatStore.loadConversations()
    },
    onError(error: string) {
      chatStore.finishStreaming()
      ElMessage.error(error)
    },
  })
}
</script>

<style scoped>
.chat-page {
  display: flex;
  height: calc(100vh - 60px);
}

.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.no-conversation {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #909399;
}

.no-conversation h2 {
  margin: 16px 0 8px;
  color: #606266;
}
</style>
