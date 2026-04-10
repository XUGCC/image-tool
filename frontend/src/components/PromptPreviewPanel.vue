<script setup lang="ts">
import { computed, ref } from 'vue';

import type { PreviewItem } from '@/types';

const props = defineProps<{
  items: PreviewItem[];
}>();

const collapsed = ref(false);
const detailVisible = ref(false);
const activeItemIndex = ref<number | null>(null);

const previewCount = computed(() => props.items.length);
const activeItem = computed(() => props.items.find((item) => item.index === activeItemIndex.value) ?? null);

function summarizePrompt(value: string) {
  const normalized = value.replace(/\s+/g, ' ').trim();

  if (!normalized) {
    return '还没有可展示的 assembled_prompt。';
  }
  if (normalized.length <= 108) {
    return normalized;
  }
  return `${normalized.slice(0, 108)}...`;
}

function getItemTitle(item: PreviewItem) {
  return item.filename || `任务 ${item.index}`;
}

function getItemMeta(item: PreviewItem) {
  if (item.applied_constraints.length) {
    return `${item.applied_constraints.length} 条约束`;
  }
  if (item.validation_errors.length) {
    return `${item.validation_errors.length} 个待修正项`;
  }
  return '无额外约束';
}

function openItemDialog(item: PreviewItem) {
  activeItemIndex.value = item.index;
  detailVisible.value = true;
}
</script>

<template>
  <div class="stack preview-panel">
    <div class="section-title section-title-tight">
      <div>
        <h3>提交前 Prompt 预览</h3>
        <p class="subtle-text">固定展示 3 到 4 条摘要，点击条目查看完整 Prompt。</p>
      </div>

      <div class="section-actions">
        <span class="mini-stat">{{ previewCount }} 条预览</span>
        <el-button link type="primary" @click="collapsed = !collapsed">
          {{ collapsed ? '展开' : '收起' }}
        </el-button>
      </div>
    </div>

    <div v-show="!collapsed" class="preview-panel-body">
      <div v-if="!items.length" class="compact-empty compact-empty--preview">
        还没有预览内容
      </div>

      <div v-else class="preview-list-shell">
        <div class="preview-list">
          <article
            v-for="item in items"
            :key="item.index"
            class="preview-list-row"
            tabindex="0"
            @click="openItemDialog(item)"
            @keydown.enter.prevent="openItemDialog(item)"
            @keydown.space.prevent="openItemDialog(item)"
          >
            <div class="preview-list-main">
              <strong>{{ getItemTitle(item) }}</strong>
              <p class="preview-list-summary">
                {{ summarizePrompt(item.assembled_prompt || item.subject_prompt) }}
              </p>
            </div>

            <div class="preview-list-side">
              <el-tag size="small" :type="item.is_valid ? 'success' : 'warning'">
                {{ item.is_valid ? '可提交' : '待修正' }}
              </el-tag>
              <span class="preview-list-meta">{{ getItemMeta(item) }}</span>
              <span class="preview-list-link">点击查看全部</span>
            </div>
          </article>
        </div>
      </div>
    </div>

    <el-dialog
      v-model="detailVisible"
      width="860px"
      append-to-body
      destroy-on-close
      class="prompt-preview-dialog"
    >
      <template #header>
        <div v-if="activeItem" class="preview-dialog-head">
          <div class="preview-dialog-title">
            <strong>{{ getItemTitle(activeItem) }}</strong>
            <span class="subtle-text">这里展示提交前会实际使用的完整 Prompt。</span>
          </div>

          <div class="collapse-title-meta">
            <span class="mini-stat">{{ getItemMeta(activeItem) }}</span>
            <el-tag size="small" :type="activeItem.is_valid ? 'success' : 'warning'">
              {{ activeItem.is_valid ? '可提交' : '待修正' }}
            </el-tag>
          </div>
        </div>
      </template>

      <div v-if="activeItem" class="preview-dialog-body">
        <div class="detail-section">
          <h4>Prompt 内容</h4>
          <div class="prompt-box">
            {{ activeItem.assembled_prompt || activeItem.subject_prompt || '暂无内容。' }}
          </div>
        </div>

        <div v-if="activeItem.applied_constraints.length" class="detail-section">
          <h4>已应用约束</h4>
          <div class="tag-flow">
            <el-tag
              v-for="constraint in activeItem.applied_constraints"
              :key="constraint"
              effect="light"
              type="success"
              size="small"
            >
              {{ constraint }}
            </el-tag>
          </div>
        </div>

        <div v-if="activeItem.validation_errors.length" class="detail-section">
          <h4>待修正项</h4>
          <div class="danger-block">
            {{ activeItem.validation_errors.join('；') }}
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>
