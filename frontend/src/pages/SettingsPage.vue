<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { ElMessage } from 'element-plus';

import SettingsForm from '@/components/SettingsForm.vue';
import { useSystemStore } from '@/stores/system';
import type { SystemConfig } from '@/types';
import { cloneDeep, defaultSystemConfig } from '@/utils/config';

const systemStore = useSystemStore();
const configDraft = ref<SystemConfig>(cloneDeep(defaultSystemConfig));
const saving = ref(false);
const testing = ref(false);

const statusChips = computed(() => {
  if (!systemStore.health) {
    return [];
  }
  return [
    { label: `配置加载：${systemStore.health.config_loaded ? '正常' : '异常'}` },
    { label: `工作流校验：${systemStore.health.workflow_valid ? '通过' : '失败'}` },
    { label: `ComfyUI：${systemStore.health.comfyui_reachable ? '可达' : '不可达'}` },
  ];
});

async function reloadAll() {
  try {
    const [config] = await Promise.all([systemStore.fetchConfig(), systemStore.fetchHealth()]);
    configDraft.value = cloneDeep(config);
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error.message || '读取配置失败');
  }
}

async function handleSave() {
  saving.value = true;
  try {
    const saved = await systemStore.saveConfig(configDraft.value);
    configDraft.value = cloneDeep(saved);
    await systemStore.fetchHealth();
    ElMessage.success('配置保存成功。');
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error.message || '配置保存失败');
  } finally {
    saving.value = false;
  }
}

async function handleTest() {
  testing.value = true;
  try {
    const result = await systemStore.runComfyTest();
    await systemStore.fetchHealth();
    if (result.ok) {
      ElMessage.success(result.message);
    } else {
      ElMessage.warning(result.message);
    }
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error.message || '测试失败');
  } finally {
    testing.value = false;
  }
}

onMounted(async () => {
  await reloadAll();
});
</script>

<template>
  <div class="page-grid stack">
    <header class="page-header">
      <div>
        <p class="page-kicker">System Setup</p>
        <h2>系统设置</h2>
        <p>配置 ComfyUI 地址、工作流文件、落盘目录与默认参数。保存前会做完整校验。</p>
      </div>
      <div style="display: flex; gap: 10px; flex-wrap: wrap;">
        <span v-for="chip in statusChips" :key="chip.label" class="pill">{{ chip.label }}</span>
      </div>
    </header>

    <section class="surface-card">
      <SettingsForm v-model="configDraft" :saving="saving" @save="handleSave" @test="handleTest" />
    </section>

    <section class="surface-card stack">
      <div class="section-title">
        <div>
          <h3>诊断信息</h3>
          <p class="subtle-text">方便快速确认配置加载、工作流契约和 ComfyUI 连通性。</p>
        </div>
      </div>

      <div v-if="systemStore.health" class="prompt-box">
        {{ systemStore.health.message }}
      </div>

      <div v-if="systemStore.lastComfyTest" class="prompt-box">
        {{ systemStore.lastComfyTest.message }}
      </div>

      <el-button plain :loading="testing" @click="handleTest">重新测试 ComfyUI</el-button>
    </section>
  </div>
</template>
