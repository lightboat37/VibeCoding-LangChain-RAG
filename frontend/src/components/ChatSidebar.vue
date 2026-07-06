<template>
  <div class="chat-sidebar">
    <div class="sidebar-header">
      <el-button type="primary" style="width: 100%" @click="handleNewChat">
        <el-icon><Plus /></el-icon> 新建对话
      </el-button>
    </div>

    <div class="conversation-list">
      <div
        v-for="conv in chatStore.conversations"
        :key="conv.id"
        :class="['conv-item', { active: chatStore.currentConversationId === conv.id }]"
        @click="$emit('select', conv.id)"
      >
        <div class="conv-content">
          <div class="conv-title">{{ conv.title }}</div>
          <div class="conv-meta">
            <span>{{ conv.message_count }} 条消息</span>
            <span>{{ formatTime(conv.updated_at) }}</span>
          </div>
        </div>
        <el-popconfirm
          title="确定删除该会话？"
          @confirm.stop="handleDelete(conv.id)"
        >
          <template #reference>
            <el-button
              class="conv-delete"
              :icon="Delete"
              circle
              size="small"
              text
              @click.stop
            />
          </template>
        </el-popconfirm>
      </div>

      <el-empty v-if="chatStore.conversations.length === 0" description="暂无对话" :image-size="60" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { Plus, Delete } from '@element-plus/icons-vue'
import { useChatStore } from '@/stores/chat'

const chatStore = useChatStore()

const emit = defineEmits<{
  select: [id: number]
  newChat: []
}>()

function handleNewChat() {
  emit('newChat')
}

function handleDelete(id: number) {
  chatStore.deleteConversation(id)
}

function formatTime(dateStr: string): string {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  const now = new Date()
  const diff = now.getTime() - d.getTime()
  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`
  return d.toLocaleDateString()
}
</script>

<style scoped>
.chat-sidebar {
  width: 280px;
  height: 100%;
  background: #fff;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
}

.sidebar-header {
  padding: 12px;
  border-bottom: 1px solid #e4e7ed;
}

.conversation-list {
  flex: 1;
  overflow-y: auto;
}

.conv-item {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  cursor: pointer;
  border-bottom: 1px solid #f0f0f0;
  transition: background 0.2s;
}

.conv-item:hover {
  background: #f5f7fa;
}

.conv-item.active {
  background: #ecf5ff;
  border-left: 3px solid #409eff;
}

.conv-content {
  flex: 1;
  min-width: 0;
}

.conv-title {
  font-size: 14px;
  color: #303133;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.conv-meta {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  display: flex;
  gap: 8px;
}

.conv-delete {
  opacity: 0;
  flex-shrink: 0;
}

.conv-item:hover .conv-delete {
  opacity: 1;
}
</style>
