<template>
  <div :class="['message-bubble', message.role]">
    <div class="message-avatar">
      <el-avatar v-if="message.role === 'user'" :icon="UserFilled" :size="36" />
      <el-avatar v-else :size="36" style="background: #409eff">
        <el-icon :size="20"><ChatDotRound /></el-icon>
      </el-avatar>
    </div>
    <div class="message-body">
      <div class="message-role">{{ message.role === 'user' ? '你' : 'AI 助手' }}</div>
      <div class="message-content" v-html="renderedContent"></div>

      <!-- 引用来源 -->
      <div v-if="message.sources && message.sources.length > 0" class="message-sources">
        <div class="sources-label">
          <el-icon><Link /></el-icon>
          参考来源 ({{ message.sources.length }})
        </div>
        <SourceCard
          v-for="(source, idx) in message.sources"
          :key="idx"
          :source="source"
        />
      </div>

      <!-- 加载动画 -->
      <div v-if="message.role === 'assistant' && !message.content && chatStore.isLoading" class="typing-indicator">
        <span></span><span></span><span></span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { UserFilled, ChatDotRound, Link } from '@element-plus/icons-vue'
import { useChatStore } from '@/stores/chat'
import SourceCard from './SourceCard.vue'
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'
import 'highlight.js/styles/github.css'

const chatStore = useChatStore()

const props = defineProps<{
  message: {
    role: string
    content: string
    sources?: any[]
  }
}>()

const md = new MarkdownIt({
  html: false,
  breaks: true,
  linkify: true,
  highlight: function (str: string, lang: string) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return hljs.highlight(str, { language: lang }).value
      } catch {}
    }
    return '' // 使用默认处理
  },
})

const renderedContent = computed(() => {
  if (!props.message.content) return ''
  return md.render(props.message.content)
})
</script>

<style scoped>
.message-bubble {
  display: flex;
  gap: 12px;
  padding: 16px 20px;
}

.message-bubble.assistant {
  background: #f8f9fa;
}

.message-avatar {
  flex-shrink: 0;
}

.message-body {
  flex: 1;
  min-width: 0;
}

.message-role {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 6px;
}

.message-content {
  font-size: 15px;
  line-height: 1.8;
  color: #303133;
  word-break: break-word;
}

.message-content :deep(pre) {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
  font-size: 13px;
  line-height: 1.5;
}

.message-content :deep(code) {
  font-family: 'Menlo', 'Monaco', 'Courier New', monospace;
}

.message-content :deep(p) {
  margin: 8px 0;
}

.message-content :deep(ul), .message-content :deep(ol) {
  padding-left: 20px;
  margin: 8px 0;
}

.message-sources {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid #e4e7ed;
}

.sources-label {
  font-size: 12px;
  color: #909399;
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 8px;
}

.typing-indicator {
  display: flex;
  gap: 6px;
  padding: 8px 0;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #409eff;
  animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }

@keyframes typing {
  0%, 60%, 100% { opacity: 0.3; transform: scale(0.8); }
  30% { opacity: 1; transform: scale(1); }
}
</style>
