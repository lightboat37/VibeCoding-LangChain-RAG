<template>
  <div class="source-card">
    <div class="source-header" @click="expanded = !expanded">
      <el-icon><Document /></el-icon>
      <span class="source-title">{{ source.doc_title }}</span>
      <el-tag size="small" type="info">相似度: {{ (source.score * 100).toFixed(1) }}%</el-tag>
      <el-icon class="expand-icon">
        <ArrowDown v-if="!expanded" />
        <ArrowUp v-else />
      </el-icon>
    </div>
    <div v-show="expanded" class="source-content">
      {{ source.chunk_text }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Document, ArrowDown, ArrowUp } from '@element-plus/icons-vue'

defineProps<{
  source: {
    doc_title: string
    chunk_text: string
    score: number
  }
}>()

const expanded = ref(false)
</script>

<style scoped>
.source-card {
  background: #f8f9fa;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  margin-top: 6px;
  overflow: hidden;
}

.source-header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  cursor: pointer;
  font-size: 13px;
  color: #606266;
}

.source-header:hover {
  background: #f0f2f5;
}

.source-title {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.expand-icon {
  color: #909399;
}

.source-content {
  padding: 10px 12px;
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
  border-top: 1px solid #e4e7ed;
  background: #fff;
  white-space: pre-wrap;
  max-height: 200px;
  overflow-y: auto;
}
</style>
