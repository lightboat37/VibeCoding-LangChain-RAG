<template>
  <div class="document-table">
    <!-- 搜索和操作栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-input
          v-model="searchText"
          placeholder="搜索文档..."
          :prefix-icon="Search"
          clearable
          style="width: 260px"
          @change="loadData"
        />
        <el-select
          v-model="statusFilter"
          placeholder="状态筛选"
          clearable
          style="width: 140px"
          @change="loadData"
        >
          <el-option label="全部" value="" />
          <el-option label="处理中" value="processing" />
          <el-option label="已完成" value="completed" />
          <el-option label="失败" value="failed" />
        </el-select>
      </div>
      <div class="toolbar-right">
        <el-button type="primary" @click="$emit('upload')">
          <el-icon><Upload /></el-icon> 上传文档
        </el-button>
      </div>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-row">
      <el-statistic title="文档总数" :value="stats.total_documents" />
      <el-statistic title="已完成" :value="stats.completed_documents" />
      <el-statistic title="处理中" :value="stats.processing_documents" />
      <el-statistic title="向量块总数" :value="stats.total_chunks" />
    </div>

    <!-- 文档列表 -->
    <el-table :data="documents" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="title" label="标题" min-width="180" show-overflow-tooltip />
      <el-table-column prop="file_name" label="文件名" min-width="160" show-overflow-tooltip />
      <el-table-column prop="file_type" label="类型" width="80" align="center">
        <template #default="{ row }">
          <el-tag size="small">{{ row.file_type?.toUpperCase() }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="file_size" label="大小" width="100" align="center">
        <template #default="{ row }">
          {{ formatFileSize(row.file_size) }}
        </template>
      </el-table-column>
      <el-table-column prop="chunk_count" label="分块数" width="80" align="center" />
      <el-table-column prop="status" label="状态" width="130" align="center">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">
            <el-icon v-if="row.status === 'processing' || row.status === 'uploading'" class="is-loading">
              <Loading />
            </el-icon>
            {{ statusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="上传时间" width="160" align="center">
        <template #default="{ row }">
          {{ formatDate(row.created_at) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="180" align="center" fixed="right">
        <template #default="{ row }">
          <el-button
            v-if="row.status === 'failed'"
            size="small"
            type="warning"
            link
            @click="handleReprocess(row.id)"
          >
            重试
          </el-button>
          <el-popconfirm
            title="确定删除该文档？向量数据也将被删除。"
            @confirm="handleDelete(row.id)"
          >
            <template #reference>
              <el-button size="small" type="danger" link>删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        @change="loadData"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, reactive } from 'vue'
import { Search, Upload, Loading } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { kbAPI } from '@/api/kb'

const emit = defineEmits<{
  upload: []
}>()

const loading = ref(false)
const documents = ref<any[]>([])
const currentPage = ref(1)
const pageSize = ref(10)
const total = ref(0)
const searchText = ref('')
const statusFilter = ref('')
const stats = reactive({
  total_documents: 0,
  completed_documents: 0,
  processing_documents: 0,
  failed_documents: 0,
  total_chunks: 0,
})

let pollingTimer: ReturnType<typeof setTimeout> | null = null

onMounted(() => {
  loadData()
  loadStats()
})

onUnmounted(() => {
  stopPolling()
})

defineExpose({ loadData, loadStats })

function stopPolling() {
  if (pollingTimer) {
    clearTimeout(pollingTimer)
    pollingTimer = null
  }
}

function startPolling() {
  stopPolling()
  pollingTimer = setTimeout(async () => {
    await loadData()
    await loadStats()
    // 如果还有处理中的文档，继续轮询
    const hasProcessing = documents.value.some(
      d => d.status === 'processing' || d.status === 'uploading'
    )
    if (hasProcessing) {
      startPolling()
    }
  }, 3000) // 每 3 秒检查一次
}

async function loadData() {
  loading.value = true
  try {
    const res = await kbAPI.list({
      page: currentPage.value,
      page_size: pageSize.value,
      search: searchText.value || undefined,
      status: statusFilter.value || undefined,
    })
    documents.value = res.data.items
    total.value = res.data.total

    // 检查是否有处理中的文档，启动或停止轮询
    const hasProcessing = documents.value.some(
      d => d.status === 'processing' || d.status === 'uploading'
    )
    if (hasProcessing) {
      startPolling()
    } else {
      stopPolling()
    }
  } catch (e: any) {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

async function loadStats() {
  try {
    const res = await kbAPI.stats()
    Object.assign(stats, res.data)
  } catch { /* ignore */ }
}

async function handleDelete(id: number) {
  try {
    await kbAPI.delete(id)
    ElMessage.success('文档已删除')
    loadData()
    loadStats()
  } catch { /* ignore */ }
}

async function handleReprocess(id: number) {
  try {
    await kbAPI.reprocess(id)
    ElMessage.success('文档正在重新处理')
    loadData()
    loadStats()
  } catch { /* ignore */ }
}

function formatFileSize(bytes: number | null): string {
  if (!bytes) return '-'
  const units = ['B', 'KB', 'MB', 'GB']
  let i = 0
  let size = bytes
  while (size >= 1024 && i < units.length - 1) {
    size /= 1024
    i++
  }
  return size.toFixed(1) + ' ' + units[i]
}

function formatDate(dateStr: string): string {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

function statusType(status: string): string {
  const map: Record<string, string> = {
    completed: 'success',
    processing: 'warning',
    uploading: 'info',
    failed: 'danger',
  }
  return map[status] || 'info'
}

function statusLabel(status: string): string {
  const map: Record<string, string> = {
    uploading: '待处理',
    processing: '处理中',
    completed: '已完成',
    failed: '失败',
  }
  return map[status] || status
}
</script>

<style scoped>
.document-table {
  padding: 20px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.toolbar-left {
  display: flex;
  gap: 12px;
}

.stats-row {
  display: flex;
  gap: 24px;
  margin-bottom: 20px;
  padding: 16px 20px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
}

.pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
