<template>
  <el-dialog
    v-model="visible"
    title="上传文档"
    width="520px"
    :close-on-click-modal="false"
    @close="resetForm"
  >
    <el-form :model="form" label-width="80px">
      <el-form-item label="文档标题">
        <el-input v-model="form.title" placeholder="留空则使用文件名" />
      </el-form-item>
      <el-form-item label="文档描述">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="2"
          placeholder="可选，文档内容简述"
        />
      </el-form-item>
      <el-form-item label="选择文件" required>
        <el-upload
          ref="uploadRef"
          :auto-upload="false"
          :limit="1"
          :on-change="handleFileChange"
          :on-remove="handleFileRemove"
          :accept="acceptTypes"
          drag
        >
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">
            将文件拖到此处，或<em>点击上传</em>
          </div>
          <template #tip>
            <div class="el-upload__tip">
              支持 PDF、Word、TXT、Markdown、CSV、Excel，最大 {{ maxSize }}MB
            </div>
          </template>
        </el-upload>
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button
        type="primary"
        :loading="uploading"
        :disabled="!selectedFile"
        @click="handleUpload"
      >
        开始上传
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { UploadFilled } from '@element-plus/icons-vue'
import type { UploadFile } from 'element-plus'

const visible = defineModel<boolean>('visible', { default: false })

const emit = defineEmits<{
  uploaded: []
}>()

const uploadRef = ref()
const uploading = ref(false)
const selectedFile = ref<File | null>(null)

const form = reactive({
  title: '',
  description: '',
})

const acceptTypes = '.pdf,.docx,.txt,.md,.csv,.xlsx'
const maxSize = 50

function handleFileChange(file: UploadFile) {
  selectedFile.value = file.raw || null
}

function handleFileRemove() {
  selectedFile.value = null
}

async function handleUpload() {
  if (!selectedFile.value) return

  uploading.value = true
  try {
    const { kbAPI } = await import('@/api/kb')
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    formData.append('title', form.title || selectedFile.value.name)
    formData.append('description', form.description)

    await kbAPI.upload(formData)
    visible.value = false
    emit('uploaded')
  } catch (e: any) {
    // 错误已在拦截器中处理
  } finally {
    uploading.value = false
  }
}

function resetForm() {
  form.title = ''
  form.description = ''
  selectedFile.value = null
  uploadRef.value?.clearFiles()
}
</script>
