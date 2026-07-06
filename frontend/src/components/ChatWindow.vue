<template>
  <div class="chat-window">
    <!-- 消息列表 -->
    <div class="messages-area" ref="messagesArea">
      <div v-if="chatStore.messages.length === 0" class="welcome">
        <el-icon :size="48" color="#c0c4cc"><ChatDotRound /></el-icon>
        <h3>欢迎使用知识库问答系统</h3>
        <p>提出你的问题，AI 将基于知识库内容为你解答</p>
        <div class="suggestions">
          <el-button
            v-for="q in suggestions"
            :key="q"
            @click="$emit('send', q)"
            size="small"
            plain
          >
            {{ q }}
          </el-button>
        </div>
      </div>

      <MessageBubble
        v-for="(msg, idx) in chatStore.messages"
        :key="idx"
        :message="msg"
      />

      <div ref="scrollAnchor"></div>
    </div>

    <!-- 输入区域 -->
    <div class="input-area">
      <div class="input-wrapper">
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="3"
          placeholder="输入你的问题，基于知识库内容回答..."
          :disabled="chatStore.isLoading"
          resize="none"
          @keydown.enter.exact="handleSend"
        />
        <div class="input-actions">
          <span class="char-count">{{ inputText.length }} 字</span>
          <el-button
            type="primary"
            :disabled="!inputText.trim() || chatStore.isLoading"
            :loading="chatStore.isLoading"
            @click="handleSend"
          >
            <el-icon v-if="!chatStore.isLoading"><Promotion /></el-icon>
            {{ chatStore.isLoading ? '生成中...' : '发送' }}
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import { ChatDotRound, Promotion } from '@element-plus/icons-vue'
import { useChatStore } from '@/stores/chat'
import MessageBubble from './MessageBubble.vue'

const emit = defineEmits<{
  send: [message: string]
}>()

const chatStore = useChatStore()
const inputText = ref('')
const messagesArea = ref<HTMLElement>()
const scrollAnchor = ref<HTMLElement>()

const suggestions = [
  '请问这款产品的核心卖点是什么？',
  '这款产品的主要参数规格是怎样的？',
  '请对比一下同类商品的特点',
  '这款产品有什么售后服务？',
]

function handleSend() {
  const text = inputText.value.trim()
  if (!text || chatStore.isLoading) return
  inputText.value = ''
  emit('send', text)
}

// 自动滚动到底部
watch(
  () => chatStore.messages.length,
  async () => {
    await nextTick()
    scrollAnchor.value?.scrollIntoView({ behavior: 'smooth' })
  },
)

// 流式内容更新时也滚动
watch(
  () => chatStore.streamingContent,
  async () => {
    await nextTick()
    scrollAnchor.value?.scrollIntoView({ behavior: 'smooth' })
  },
)
</script>

<style scoped>
.chat-window {
  flex: 1;
  display: flex;
  flex-direction: column;
  height: 100%;
}

.messages-area {
  flex: 1;
  overflow-y: auto;
  padding: 0;
}

.welcome {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #909399;
}

.welcome h3 {
  margin: 16px 0 8px;
  color: #606266;
}

.suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 20px;
  justify-content: center;
}

.input-area {
  padding: 16px 20px;
  background: #fff;
  border-top: 1px solid #e4e7ed;
}

.input-wrapper {
  max-width: 900px;
  margin: 0 auto;
}

.input-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 8px;
}

.char-count {
  font-size: 12px;
  color: #909399;
}
</style>
