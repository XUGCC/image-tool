<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import type { ImageAsset, JobDetail, JobItem } from '@/types';

const props = withDefaults(
  defineProps<{
    job: JobDetail | null;
    showActions?: boolean;
    layout?: 'strip' | 'history-strip';
  }>(),
  {
    showActions: false,
    layout: 'strip',
  },
);

const emit = defineEmits<{
  (event: 'cancel'): void;
}>();

const collapsed = ref(false);
const detailVisible = ref(false);
const activeItemId = ref('');
const cardStripRef = ref<HTMLElement | null>(null);

const isHistoryLayout = computed(() => props.layout === 'history-strip');
const isTerminalStatus = computed(() =>
  !props.job ? true : ['completed', 'partial_success', 'failed', 'cancelled'].includes(props.job.status),
);

const headerDescription = computed(() => {
  if (isHistoryLayout.value) {
    return '历史记录保持单行 4 张卡片，继续向右滑动查看。';
  }
  return '结果区保持 4 到 5 张卡片窗口，滚轮可继续向右查看。';
});

const activeItem = computed(() => {
  if (!props.job) {
    return null;
  }
  return props.job.items.find((item) => item.item_id === activeItemId.value) ?? null;
});

const activePrompt = computed(() => {
  if (!activeItem.value) {
    return '';
  }
  return activeItem.value.assembled_prompt || activeItem.value.subject_prompt || '';
});

const bulkDownloadUrl = computed(() => {
  if (!props.job) {
    return null;
  }
  return props.job.download_url || (props.job.can_download ? `/api/jobs/${props.job.job_id}/download` : null);
});

const showCancelButton = computed(() => Boolean(props.showActions && props.job));
const canCancel = computed(() => Boolean(props.job && !isTerminalStatus.value && !props.job.cancel_requested));

const progressMeta = computed(() => {
  const job = props.job;
  if (!job) {
    return {
      percent: 0,
      label: '0%',
      barClass: '',
    };
  }

  const totalUnits = job.progress.total_images || job.progress.total_items || 0;
  const completedUnits = job.progress.total_images ? job.progress.completed_images : job.progress.completed_items;
  const failedUnits = job.progress.total_images ? job.progress.failed_images : job.progress.failed_items;
  const processedUnits = completedUnits + failedUnits;

  if (totalUnits <= 0) {
    return {
      percent: 0,
      label: '0%',
      barClass: '',
    };
  }

  let visualUnits = completedUnits;

  if (isTerminalStatus.value) {
    visualUnits = processedUnits;
  } else if (job.status === 'running') {
    if (job.current_image_id) {
      visualUnits += 0.45;
    } else if (job.current_item_id) {
      visualUnits += 0.2;
    } else {
      visualUnits += 0.08;
    }
  } else if (job.status === 'queued') {
    visualUnits += 0.04;
  }

  let percent = Math.round((visualUnits / totalUnits) * 100);
  percent = Math.max(0, Math.min(100, percent));

  if (job.status === 'completed') {
    percent = 100;
  }

  if (job.cancel_requested && !isTerminalStatus.value) {
    percent = Math.max(percent, 3);
  }

  const barClass =
    job.status === 'failed'
      ? 'is-failed'
      : job.status === 'completed'
        ? 'is-complete'
        : job.cancel_requested
          ? 'is-cancelling'
          : job.status === 'running'
            ? 'is-running'
            : '';

  return {
    percent,
    label: `${percent}%`,
    barClass,
  };
});

const cancelButtonText = computed(() => {
  if (!props.job) {
    return '取消后续生成';
  }
  return props.job.cancel_requested ? '正在取消后续生成' : '取消后续生成';
});

watch(
  () => props.job?.job_id,
  () => {
    detailVisible.value = false;
    activeItemId.value = '';
  },
  { immediate: true },
);

function openLink(url: string | null) {
  if (!url) {
    return;
  }
  window.open(url, '_blank');
}

function openBulkDownload() {
  openLink(bulkDownloadUrl.value);
}

function openItemDialog(item: JobItem) {
  activeItemId.value = item.item_id;
  detailVisible.value = true;
}

function handleCardStripWheel(event: WheelEvent) {
  if (!cardStripRef.value) {
    return;
  }

  if (Math.abs(event.deltaY) > Math.abs(event.deltaX)) {
    cardStripRef.value.scrollLeft += event.deltaY;
    event.preventDefault();
  }
}

function getItemTagType(status: JobItem['status']) {
  if (status === 'completed') {
    return 'success';
  }
  if (status === 'failed') {
    return 'danger';
  }
  if (status === 'cancelled') {
    return 'info';
  }
  return 'warning';
}

function getImageTagType(status: ImageAsset['status']) {
  if (status === 'completed') {
    return 'success';
  }
  if (status === 'failed') {
    return 'danger';
  }
  if (status === 'cancelled') {
    return 'info';
  }
  return 'warning';
}

function getCompletedImageCount(item: JobItem) {
  return item.images.filter((image) => image.status === 'completed').length;
}

function getPreviewImage(item: JobItem) {
  return item.images.find((image) => image.preview_url) ?? item.images[0] ?? null;
}

function getQuickDownloadImage(item: JobItem) {
  return (
    item.images.find((image) => image.download_url && image.status === 'completed') ??
    item.images.find((image) => image.download_url) ??
    null
  );
}

function getImageSummary(item: JobItem) {
  if (!item.images.length) {
    return '0/0 图';
  }
  return `${getCompletedImageCount(item)}/${item.images.length} 图`;
}

function getImageMeta(image: ImageAsset) {
  const parts: string[] = [];

  if (image.seed !== null) {
    parts.push(`Seed ${image.seed}`);
  }
  if (image.width && image.height) {
    parts.push(`${image.width}x${image.height}`);
  }
  if (image.format) {
    parts.push(image.format.toUpperCase());
  }

  return parts.length ? parts.join(' · ') : '暂无额外信息';
}
</script>

<template>
  <div class="stack result-gallery">
    <div class="result-header">
      <div class="result-header-main">
        <h3>当前结果与进度</h3>
        <p class="subtle-text">{{ headerDescription }}</p>
      </div>

      <div v-if="job" class="result-header-actions">
        <el-button type="primary" plain :disabled="!bulkDownloadUrl" @click="openBulkDownload">
          批量下载
        </el-button>
        <el-button
          v-if="showCancelButton"
          type="danger"
          plain
          :disabled="!canCancel"
          @click="emit('cancel')"
        >
          {{ cancelButtonText }}
        </el-button>
        <el-button link type="primary" @click="collapsed = !collapsed">
          {{ collapsed ? '展开列表' : '收起列表' }}
        </el-button>
      </div>
    </div>

    <div v-if="!job" class="compact-empty compact-empty--wide">
      当前还没有任务结果
    </div>

    <template v-else>
      <div class="result-summary">
        <span class="pill">状态: {{ job.cancel_requested && !isTerminalStatus ? 'cancelling' : job.status }}</span>
        <span class="pill">任务: {{ job.progress.completed_items }}/{{ job.progress.total_items }}</span>
        <span class="pill">图片: {{ job.progress.completed_images }}/{{ job.progress.total_images }}</span>
      </div>

      <div class="progress-block">
        <div class="progress-track">
          <div
            class="progress-fill"
            :class="progressMeta.barClass"
            :style="{ width: `${progressMeta.percent}%` }"
          />
        </div>
        <span class="progress-label">{{ progressMeta.label }}</span>
      </div>

      <div v-if="job.error_message" class="danger-block">
        {{ job.error_message }}
      </div>

      <div v-show="!collapsed">
        <div v-if="!job.items.length" class="compact-empty">
          当前任务还没有可展示的条目
        </div>

        <div
          v-else
          class="result-card-window"
          :class="{
            'result-card-window--strip': !isHistoryLayout,
            'result-card-window--history': isHistoryLayout,
          }"
        >
          <div
            ref="cardStripRef"
            class="result-card-rail"
            :class="{
              'result-card-rail--strip': !isHistoryLayout,
              'result-card-rail--history': isHistoryLayout,
            }"
            @wheel="handleCardStripWheel"
          >
            <article
              v-for="item in job.items"
              :key="item.item_id"
              class="result-item-card"
              :class="{
                'result-item-card--strip': !isHistoryLayout,
                'result-item-card--history': isHistoryLayout,
              }"
              tabindex="0"
              @click="openItemDialog(item)"
              @keydown.enter.prevent="openItemDialog(item)"
              @keydown.space.prevent="openItemDialog(item)"
            >
              <div class="result-item-card-head">
                <strong>{{ item.filename }}</strong>
                <el-tag size="small" :type="getItemTagType(item.status)">
                  {{ item.status }}
                </el-tag>
              </div>

              <div class="result-item-card-media">
                <img
                  v-if="getPreviewImage(item)?.preview_url"
                  :src="getPreviewImage(item)?.preview_url || ''"
                  :alt="item.filename"
                  class="result-image result-image--card"
                />
                <div v-else class="compact-empty compact-empty--card">
                  图片暂未生成
                </div>
              </div>

              <div class="result-item-card-foot">
                <span class="mini-stat">{{ getImageSummary(item) }}</span>
                <div class="section-actions">
                  <el-button
                    v-if="getQuickDownloadImage(item)?.download_url"
                    link
                    type="primary"
                    @click.stop="openLink(getQuickDownloadImage(item)?.download_url || null)"
                  >
                    快捷下载
                  </el-button>
                  <el-button link type="primary" @click.stop="openItemDialog(item)">
                    查看详情
                  </el-button>
                </div>
              </div>
            </article>
          </div>
        </div>
      </div>
    </template>

    <el-dialog
      v-model="detailVisible"
      width="920px"
      append-to-body
      destroy-on-close
      class="result-detail-dialog"
    >
      <template #header>
        <div v-if="activeItem" class="detail-dialog-head">
          <div class="detail-dialog-title">
            <strong>{{ activeItem.filename }}</strong>
            <span class="subtle-text">卡片详情包含完整提示词、图片预览和逐张下载。</span>
          </div>
          <div class="collapse-title-meta">
            <span class="mini-stat">{{ getImageSummary(activeItem) }}</span>
            <el-tag size="small" :type="getItemTagType(activeItem.status)">
              {{ activeItem.status }}
            </el-tag>
          </div>
        </div>
      </template>

      <div v-if="activeItem" class="detail-dialog-body">
        <div class="detail-section">
          <h4>提示词</h4>
          <div class="prompt-box">
            {{ activePrompt || '暂无提示词。' }}
          </div>
        </div>

        <div v-if="activeItem.applied_constraints.length" class="tag-flow">
          <el-tag
            v-for="constraint in activeItem.applied_constraints"
            :key="constraint"
            size="small"
            effect="light"
            type="success"
          >
            {{ constraint }}
          </el-tag>
        </div>

        <div v-if="activeItem.error_message" class="danger-block">
          {{ activeItem.error_message }}
        </div>

        <div class="detail-image-grid">
          <article v-for="image in activeItem.images" :key="image.image_id" class="detail-image-card">
            <div class="image-mini-head">
              <strong>{{ image.filename }}</strong>
              <el-tag size="small" :type="getImageTagType(image.status)">
                {{ image.status }}
              </el-tag>
            </div>

            <img
              v-if="image.preview_url"
              :src="image.preview_url"
              :alt="image.filename"
              class="result-image result-image--detail"
            />

            <div v-else class="danger-block danger-block--compact">
              {{ image.error_message || '图片尚未生成。' }}
            </div>

            <div class="detail-image-meta">
              {{ getImageMeta(image) }}
            </div>

            <div class="image-mini-foot">
              <span class="subtle-text">{{ image.created_at || '等待生成完成' }}</span>
              <el-button v-if="image.download_url" link type="primary" @click="openLink(image.download_url)">
                下载
              </el-button>
            </div>
          </article>
        </div>
      </div>
    </el-dialog>
  </div>
</template>
