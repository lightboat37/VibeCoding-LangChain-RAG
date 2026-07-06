<template>
  <div class="app-layout">
    <el-container>
      <el-header class="app-header">
        <div class="header-left">
          <h1 class="logo" @click="$router.push('/chat')">📚 企业级知识库问答系统</h1>
        </div>
        <div class="header-right">
          <el-menu
            mode="horizontal"
            :default-active="activeMenu"
            :ellipsis="false"
            @select="handleMenuSelect"
          >
            <el-menu-item index="/chat">
              <el-icon><ChatDotRound /></el-icon> 问答
            </el-menu-item>
            <el-menu-item v-if="authStore.isAdmin" index="/kb">
              <el-icon><FolderOpened /></el-icon> 知识库管理
            </el-menu-item>
            <el-sub-menu index="user">
              <template #title>
                <el-icon><UserFilled /></el-icon>
                {{ authStore.username }}
              </template>
              <el-menu-item index="/profile">
                <el-icon><Setting /></el-icon> 个人中心
              </el-menu-item>
              <el-menu-item index="logout">
                <el-icon><SwitchButton /></el-icon> 退出登录
              </el-menu-item>
            </el-sub-menu>
          </el-menu>
        </div>
      </el-header>
      <el-main class="app-main">
        <slot />
      </el-main>
    </el-container>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useChatStore } from '@/stores/chat'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const chatStore = useChatStore()

const activeMenu = computed(() => {
  if (route.path.startsWith('/kb')) return '/kb'
  if (route.path.startsWith('/chat')) return '/chat'
  return '/chat'
})

function handleMenuSelect(index: string) {
  if (index === 'logout') {
    authStore.logout()
    chatStore.reset()
    router.push('/login')
  } else if (index === '/profile') {
    router.push('/profile')
  } else {
    router.push(index)
  }
}
</script>

<style scoped>
.app-layout {
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  height: 60px;
}

.header-left {
  display: flex;
  align-items: center;
}

.logo {
  font-size: 18px;
  color: #303133;
  cursor: pointer;
  white-space: nowrap;
}

.header-right {
  flex: 1;
  display: flex;
  justify-content: flex-end;
}

.header-right :deep(.el-menu) {
  border-bottom: none;
}

.header-right :deep(.el-menu--horizontal) {
  border-bottom: none;
}

.app-main {
  flex: 1;
  overflow: hidden;
  padding: 0;
  background: #f5f7fa;
}
</style>
