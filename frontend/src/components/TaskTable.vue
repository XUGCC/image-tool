<script setup lang="ts">
import { computed, ref } from 'vue';

import type { PreviewItem } from '@/types';

const props = defineProps<{
  modelValue: PreviewItem[];
}>();

const emit = defineEmits<{
  (event: 'update:modelValue', value: PreviewItem[]): void;
}>();

const collapsed = ref(false);

const itemCount = computed(() => props.modelValue.length);
const validCount = computed(() => props.modelValue.filter((item) => item.is_valid).length);

function updateField(index: number, field: keyof PreviewItem, value: string) {
  const next = props.modelValue.map((item, itemIndex) =>
    itemIndex === index ? { ...item, [field]: value } : item,
  );
  emit('update:modelValue', next);
}

function removeItem(index: number) {
  const next = props.modelValue.filter((_, itemIndex) => itemIndex !== index).map((item, itemIndex) => ({
    ...item,
    index: itemIndex + 1,
  }));
  emit('update:modelValue', next);
}

function addItem() {
  emit('update:modelValue', [
    ...props.modelValue,
    {
      index: props.modelValue.length + 1,
      filename: '',
      subject_prompt: '',
      is_valid: false,
      validation_errors: ['主体描述不能为空'],
      assembled_prompt: '',
      applied_constraints: [],
    },
  ]);
}
</script>

<template>
  <div class="stack task-table-panel">
    <div class="section-title section-title-tight">
      <div>
        <h3>结构化任务</h3>
        <p class="subtle-text">固定表格高度，任务多时通过内部滚动查看。</p>
      </div>

      <div class="section-actions">
        <span class="mini-stat">{{ validCount }}/{{ itemCount || 0 }} 可提交</span>
        <el-button link type="primary" @click="collapsed = !collapsed">
          {{ collapsed ? '展开' : '收起' }}
        </el-button>
        <el-button type="primary" plain @click="addItem">新增任务</el-button>
      </div>
    </div>

    <div v-show="!collapsed" class="compact-scroll-shell compact-scroll-shell--table task-table-shell">
      <div class="task-table-viewport">
        <el-table
          :data="modelValue"
          row-key="index"
          border
          height="100%"
          size="small"
          empty-text="解析完成后会在这里生成任务。"
        >
          <el-table-column label="#" width="56">
            <template #default="{ row }">
              {{ row.index }}
            </template>
          </el-table-column>

          <el-table-column label="文件名" min-width="220">
            <template #default="{ row, $index }">
              <el-input
                size="small"
                :model-value="row.filename"
                placeholder="例如 food-30001-warm-water.jpg"
                @update:model-value="updateField($index, 'filename', $event)"
              />
            </template>
          </el-table-column>

          <el-table-column label="主体描述" min-width="340">
            <template #default="{ row, $index }">
              <el-input
                size="small"
                :model-value="row.subject_prompt"
                type="textarea"
                :rows="2"
                resize="none"
                placeholder="填写图片主体描述"
                @update:model-value="updateField($index, 'subject_prompt', $event)"
              />

              <div v-if="row.validation_errors.length" class="table-error-list">
                <el-tag v-for="error in row.validation_errors" :key="error" type="danger" effect="light" size="small">
                  {{ error }}
                </el-tag>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="状态" width="96" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="row.is_valid ? 'success' : 'warning'" effect="light">
                {{ row.is_valid ? '可提交' : '待修正' }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column label="操作" width="88" align="center">
            <template #default="{ $index }">
              <el-button link type="danger" @click="removeItem($index)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </div>
</template>
