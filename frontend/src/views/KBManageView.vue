<template>
  <AppLayout>
    <div class="kb-page">
      <DocumentTable
        ref="tableRef"
        @upload="showUploadDialog = true"
      />

      <UploadDialog
        v-model:visible="showUploadDialog"
        @uploaded="handleUploaded"
      />
    </div>
  </AppLayout>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import AppLayout from '@/components/AppLayout.vue'
import DocumentTable from '@/components/DocumentTable.vue'
import UploadDialog from '@/components/UploadDialog.vue'

const tableRef = ref()
const showUploadDialog = ref(false)

function handleUploaded() {
  // 刷新文档列表和统计，后续会自动轮询直到处理完成
  tableRef.value?.loadData()
  tableRef.value?.loadStats()
}
</script>

<style scoped>
.kb-page {
  height: 100%;
  overflow-y: auto;
  background: #f5f7fa;
}
</style>
