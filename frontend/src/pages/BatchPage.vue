<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { ElMessage } from 'element-plus';

import { createJob, parseRawText, previewJob } from '@/api/client';
import PromptPreviewPanel from '@/components/PromptPreviewPanel.vue';
import ResultGallery from '@/components/ResultGallery.vue';
import TaskTable from '@/components/TaskTable.vue';
import { useJobStore } from '@/stores/job';
import { useSystemStore } from '@/stores/system';
import type { AspectRatio, GenerationSettings, PreviewItem } from '@/types';
import { cloneDeep, defaultGenerationSettings } from '@/utils/config';

const ratioPresets: Record<Exclude<AspectRatio, 'custom'>, { width: number; height: number }> = {
  '1:1': { width: 1024, height: 1024 },
  '4:3': { width: 1024, height: 768 },
  '3:4': { width: 768, height: 1024 },
  '16:9': { width: 1280, height: 720 },
  '9:16': { width: 720, height: 1280 },
};

const rawText = ref('');
const draftItems = ref<PreviewItem[]>([]);
const previewItems = ref<PreviewItem[]>([]);
const settings = ref<GenerationSettings>(cloneDeep(defaultGenerationSettings));
const previewLoading = ref(false);
const createLoading = ref(false);
const rawTextCollapsed = ref(false);

const systemStore = useSystemStore();
const jobStore = useJobStore();

const validItemCount = computed(() => draftItems.value.filter((item) => item.is_valid).length);
const invalidItemCount = computed(() => draftItems.value.filter((item) => !item.is_valid).length);

function hydrateDraft(items: PreviewItem[]) {
  draftItems.value = items;
}

function normalizePreviewSeedMode() {
  if (settings.value.seed_mode === 'random') {
    settings.value.base_seed = null;
  }
}

function applyAspectPreset(ratio: AspectRatio) {
  settings.value.aspect_ratio = ratio;
  if (ratio !== 'custom') {
    settings.value.width = ratioPresets[ratio].width;
    settings.value.height = ratioPresets[ratio].height;
  }
}

async function handleParse() {
  try {
    const response = await parseRawText(rawText.value);
    hydrateDraft(
      response.items.map((item) => ({
        ...item,
        assembled_prompt: '',
        applied_constraints: [],
      })),
    );
    previewItems.value = [];
    ElMessage.success(`已解析 ${response.items.length} 条任务。`);
  } catch (error) {
    ElMessage.error((error as Error).message || '解析失败');
  }
}

async function handlePreview() {
  previewLoading.value = true;
  try {
    const response = await previewJob(
      draftItems.value.map((item) => ({
        filename: item.filename,
        subject_prompt: item.subject_prompt,
      })),
      settings.value,
    );
    previewItems.value = response.items;
    hydrateDraft(response.items);
    ElMessage.success('预览已更新。');
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error.message || '预览失败');
  } finally {
    previewLoading.value = false;
  }
}

async function handleCreate() {
  createLoading.value = true;
  try {
    const response = await createJob(
      draftItems.value
        .filter((item) => item.is_valid)
        .map((item) => ({ filename: item.filename, subject_prompt: item.subject_prompt })),
      settings.value,
    );
    jobStore.startPolling(response.job_id);
    ElMessage.success(`任务已创建：${response.job_id}`);
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error.message || '创建任务失败');
  } finally {
    createLoading.value = false;
  }
}

async function restoreRunningJob() {
  if (!jobStore.currentJobId) {
    return;
  }
  try {
    const detail = await jobStore.fetchJob(jobStore.currentJobId);
    if (detail && ['queued', 'running'].includes(detail.status)) {
      jobStore.startPolling(detail.job_id);
    }
  } catch {
    jobStore.clearCurrentJob();
  }
}

onMounted(async () => {
  try {
    const config = await systemStore.fetchConfig();
    settings.value = cloneDeep(config.defaults);
  } catch {
    settings.value = cloneDeep(defaultGenerationSettings);
  }
  await restoreRunningJob();
});
</script>

<template>
  <div class="page-grid stack">
    <header class="page-header">
      <div>
        <p class="page-kicker">Batch Generate</p>
        <h2>批量生成工作台</h2>
        <p>保持左侧输入和中间任务区紧凑，把主要空间留给提交动作、Prompt 检查和生成结果。</p>
      </div>

      <div class="header-pills">
        <span class="pill">有效项 {{ validItemCount }}</span>
        <span class="pill">待修正 {{ invalidItemCount }}</span>
      </div>
    </header>

    <section class="page-grid batch-workspace">
      <div class="batch-work-row batch-work-row--top">
        <div class="batch-stack batch-stack--top">
          <article class="surface-card compact-card input-card input-card--raw batch-card batch-card--raw">
            <div class="section-title section-title-tight">
              <div>
                <h3>原始批量文本</h3>
                <p class="subtle-text">让卡片高度更贴近输入框本身，避免大块空白。</p>
              </div>

              <div class="section-actions">
                <el-button link type="primary" @click="rawTextCollapsed = !rawTextCollapsed">
                  {{ rawTextCollapsed ? '展开' : '收起' }}
                </el-button>
                <el-button plain @click="rawText = ''">清空</el-button>
                <el-button type="primary" @click="handleParse">解析文本</el-button>
              </div>
            </div>

            <div v-show="!rawTextCollapsed" class="input-card-body input-card-body--raw">
              <el-input
                v-model="rawText"
                class="compact-textarea compact-textarea--fixed"
                type="textarea"
                :rows="8"
                placeholder="1. food-30001-warm-water.jpg&#10;透明玻璃杯中的温热白开水，桌面静物，轻微热气，清透干净..."
              />
            </div>
          </article>

          <article class="surface-card compact-card input-card input-card--task batch-card batch-card--task">
            <TaskTable v-model="draftItems" />
          </article>
        </div>

        <article class="surface-card compact-card batch-card batch-card--settings">
          <div class="section-title section-title-tight">
            <div>
              <h3>技术参数</h3>
              <p class="subtle-text">右侧参数区与左侧工作区等高，内容过多时在卡片内部滚动。</p>
            </div>
          </div>

          <div class="batch-settings-body">
            <el-form label-position="top" class="compact-form">
              <el-row :gutter="14">
                <el-col :span="12">
                  <el-form-item label="比例">
                    <el-select :model-value="settings.aspect_ratio" @update:model-value="applyAspectPreset">
                      <el-option label="1:1" value="1:1" />
                      <el-option label="4:3" value="4:3" />
                      <el-option label="3:4" value="3:4" />
                      <el-option label="16:9" value="16:9" />
                      <el-option label="9:16" value="9:16" />
                      <el-option label="custom" value="custom" />
                    </el-select>
                  </el-form-item>
                </el-col>

                <el-col :span="12">
                  <el-form-item label="每条生成张数">
                    <el-input-number v-model="settings.images_per_prompt" :min="1" :max="9" />
                  </el-form-item>
                </el-col>

                <el-col :span="12">
                  <el-form-item label="宽度">
                    <el-input-number v-model="settings.width" :min="1" />
                  </el-form-item>
                </el-col>

                <el-col :span="12">
                  <el-form-item label="高度">
                    <el-input-number v-model="settings.height" :min="1" />
                  </el-form-item>
                </el-col>

                <el-col :span="12">
                  <el-form-item label="步数">
                    <el-input-number v-model="settings.steps" :min="1" :max="50" />
                  </el-form-item>
                </el-col>

                <el-col :span="12">
                  <el-form-item label="输出格式">
                    <el-select v-model="settings.output_format">
                      <el-option label="PNG" value="png" />
                      <el-option label="JPG" value="jpg" />
                    </el-select>
                  </el-form-item>
                </el-col>

                <el-col :span="12">
                  <el-form-item label="Seed 模式">
                    <el-select v-model="settings.seed_mode" @change="normalizePreviewSeedMode">
                      <el-option label="random" value="random" />
                      <el-option label="fixed" value="fixed" />
                      <el-option label="incremental" value="incremental" />
                    </el-select>
                  </el-form-item>
                </el-col>

                <el-col :span="12">
                  <el-form-item label="Base Seed">
                    <el-input-number
                      v-model="settings.base_seed"
                      :disabled="settings.seed_mode === 'random'"
                      :min="1"
                    />
                  </el-form-item>
                </el-col>

                <el-col :span="24">
                  <el-form-item label="ComfyUI 内部 filename_prefix">
                    <el-input v-model="settings.filename_prefix" />
                  </el-form-item>
                </el-col>
              </el-row>

              <el-checkbox v-model="settings.continue_on_item_error">
                某个 Item 失败时继续跑后续 Item
              </el-checkbox>
            </el-form>
          </div>
        </article>
      </div>

      <div class="batch-work-row batch-work-row--secondary">
        <div class="batch-stack batch-stack--secondary">
          <article class="surface-card compact-card action-card batch-card batch-card--action">
            <div class="section-title section-title-tight">
              <div>
                <h3>提交动作</h3>
                <p class="subtle-text">把高频操作放在左侧上半区，预览和正式生成都更顺手。</p>
              </div>
            </div>

            <div class="action-row action-row--primary">
              <el-button type="primary" plain :loading="previewLoading" @click="handlePreview">提交前预览</el-button>
              <el-button type="primary" :loading="createLoading" @click="handleCreate">正式生成</el-button>
            </div>
          </article>

          <article class="surface-card compact-card subdued-card batch-card batch-card--constraints">
            <div class="section-title section-title-tight">
              <div>
                <h3>画面约束</h3>
                <p class="subtle-text">约束条件和动作区放在同一侧，减少视觉跳跃。</p>
              </div>
            </div>

            <div class="tag-flow tag-flow--checkbox batch-constraint-grid">
              <el-checkbox v-model="settings.avoid_text">无文字</el-checkbox>
              <el-checkbox v-model="settings.avoid_watermark">无水印</el-checkbox>
              <el-checkbox v-model="settings.avoid_brand_logo">无品牌 logo</el-checkbox>
              <el-checkbox v-model="settings.avoid_ui_elements">无 UI 元素</el-checkbox>
              <el-checkbox v-model="settings.avoid_border">无边框</el-checkbox>
            </div>
          </article>
        </div>

        <article class="surface-card compact-card prompt-preview-card batch-card batch-card--preview">
          <PromptPreviewPanel :items="previewItems" />
        </article>
      </div>
    </section>

    <section class="surface-card compact-card result-panel-card">
      <ResultGallery :job="jobStore.currentJob" show-actions @cancel="jobStore.cancelCurrentJob" />
    </section>
  </div>
</template>
