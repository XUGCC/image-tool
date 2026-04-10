<script setup lang="ts">
import { computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';

const route = useRoute();
const router = useRouter();

const menuItems = [
  { label: '批量生成', path: '/' },
  { label: '历史任务', path: '/history' },
  { label: '系统设置', path: '/settings' },
];

const activePath = computed(() => route.path);

function handleSelect(path: string) {
  router.push(path);
}
</script>

<template>
  <div class="app-shell">
    <aside class="app-sidebar">
      <div class="app-sidebar-inner">
        <div class="brand-card brand-card--compact">
          <p class="brand-kicker">ComfyUI Batch Studio</p>
          <h1>本地批量生图工具</h1>
          <p>批量解析、预览、生成与下载都收在同一个工作台里。</p>
        </div>

        <el-menu :default-active="activePath" class="app-menu" @select="handleSelect">
          <el-menu-item v-for="item in menuItems" :key="item.path" :index="item.path">
            {{ item.label }}
          </el-menu-item>
        </el-menu>
      </div>
    </aside>

    <main class="app-main">
      <RouterView />
    </main>
  </div>
</template>
