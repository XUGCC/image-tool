<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { useRouter } from 'vue-router';

import { cancelJob, deleteJob, getJob, listJobs, rerunJob } from '@/api/client';
import ResultGallery from '@/components/ResultGallery.vue';
import { useJobStore } from '@/stores/job';
import type { JobDetail, JobListItem, JobStatus } from '@/types';

const router = useRouter();
const jobStore = useJobStore();

const jobs = ref<JobListItem[]>([]);
const selectedJob = ref<JobDetail | null>(null);
const status = ref<JobStatus | ''>('');
const loading = ref(false);
const detailPollingTimer = ref<number | undefined>();
const HISTORY_FETCH_PAGE_SIZE = 100;

function isTerminalJob(status: JobStatus) {
  return ['completed', 'partial_success', 'failed', 'cancelled'].includes(status);
}

function stopDetailPolling() {
  if (detailPollingTimer.value) {
    window.clearInterval(detailPollingTimer.value);
  }
  detailPollingTimer.value = undefined;
}

function syncJobListItem(detail: JobDetail) {
  const jobIndex = jobs.value.findIndex((job) => job.job_id === detail.job_id);
  if (jobIndex < 0) {
    return;
  }

  jobs.value[jobIndex] = {
    ...jobs.value[jobIndex],
    status: detail.status,
    cancel_requested: detail.cancel_requested,
    completed_items: detail.progress.completed_items,
    failed_items: detail.progress.failed_items,
    completed_images: detail.progress.completed_images,
  };
}

async function refreshSelectedJob(jobId = selectedJob.value?.job_id) {
  if (!jobId) {
    return null;
  }

  const detail = await getJob(jobId);
  selectedJob.value = detail;
  syncJobListItem(detail);

  if (isTerminalJob(detail.status)) {
    stopDetailPolling();
  }

  return detail;
}

function ensureDetailPolling(job: JobDetail | null) {
  if (!job || isTerminalJob(job.status)) {
    stopDetailPolling();
    return;
  }

  if (detailPollingTimer.value) {
    return;
  }

  detailPollingTimer.value = window.setInterval(async () => {
    try {
      await refreshSelectedJob();
    } catch {
      stopDetailPolling();
    }
  }, 2000);
}

function formatTime(value: string | null) {
  if (!value) {
    return '-';
  }

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

async function fetchJobs() {
  loading.value = true;
  try {
    const firstPage = await listJobs(1, HISTORY_FETCH_PAGE_SIZE, status.value || undefined);
    const allJobs = [...firstPage.items];
    const total = firstPage.total;

    for (
      let page = 2;
      allJobs.length < total && page <= Math.ceil(total / HISTORY_FETCH_PAGE_SIZE);
      page += 1
    ) {
      const nextPage = await listJobs(page, HISTORY_FETCH_PAGE_SIZE, status.value || undefined);
      allJobs.push(...nextPage.items);
    }

    jobs.value = allJobs;

    if (!allJobs.length) {
      selectedJob.value = null;
      stopDetailPolling();
      return;
    }

    const currentSelectedId = selectedJob.value?.job_id;
    const matched = currentSelectedId ? allJobs.find((item) => item.job_id === currentSelectedId) : null;
    await inspectJob((matched || allJobs[0]).job_id);
  } finally {
    loading.value = false;
  }
}

async function inspectJob(jobId: string) {
  const detail = await refreshSelectedJob(jobId);
  ensureDetailPolling(detail);
}

async function handleRerun(jobId: string) {
  const response = await rerunJob(jobId);
  jobStore.startPolling(response.job_id);
  router.push('/');
}

async function handleCancel(jobId: string) {
  try {
    const detail = await cancelJob(jobId);
    selectedJob.value = detail;
    syncJobListItem(detail);
    ensureDetailPolling(detail);
    ElMessage.success('已请求取消，当前项会中断，后续排队任务会全部停止。');
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error.message || '取消失败');
  }
}

async function handleDelete(jobId: string) {
  const removeFiles = await ElMessageBox.confirm(
    '是否连同图片文件一起删除？取消则只删除数据库记录。',
    '删除任务',
    {
      distinguishCancelAndClose: true,
      confirmButtonText: '删除记录和文件',
      cancelButtonText: '只删记录',
      type: 'warning',
    },
  )
    .then(() => true)
    .catch((action: string) => {
      if (action === 'cancel') {
        return false;
      }
      throw new Error('close');
    });

  try {
    await deleteJob(jobId, removeFiles);
    ElMessage.success('任务已删除。');
    if (selectedJob.value?.job_id === jobId) {
      selectedJob.value = null;
      stopDetailPolling();
    }
    await fetchJobs();
  } catch (error: any) {
    if (error.message === 'close') {
      return;
    }
    ElMessage.error(error?.response?.data?.detail || error.message || '删除失败');
  }
}

onMounted(async () => {
  await fetchJobs();
});

onBeforeUnmount(() => {
  stopDetailPolling();
});
</script>

<template>
  <div class="page-grid stack">
    <header class="page-header">
      <div>
        <p class="page-kicker">History</p>
        <h2>历史任务</h2>
        <p>左侧任务列表固定，右侧折叠查看详情，不再被大卡片推着走。</p>
      </div>
    </header>

    <div class="history-layout">
      <section class="surface-card compact-card history-sidebar">
        <div class="section-title section-title-tight">
          <div>
            <h3>任务列表</h3>
            <p class="subtle-text">筛选后在左侧固定选择，右侧单独查看细节。</p>
          </div>
        </div>

        <div class="history-toolbar">
          <el-select
            v-model="status"
            placeholder="全部状态"
            clearable
            class="history-filter"
            @change="fetchJobs"
          >
            <el-option label="queued" value="queued" />
            <el-option label="running" value="running" />
            <el-option label="completed" value="completed" />
            <el-option label="partial_success" value="partial_success" />
            <el-option label="failed" value="failed" />
            <el-option label="cancelled" value="cancelled" />
          </el-select>

          <el-button plain @click="fetchJobs">刷新</el-button>
        </div>

        <div v-loading="loading" class="history-list-scroll">
          <button
            v-for="job in jobs"
            :key="job.job_id"
            class="job-list-card"
            :class="{ 'is-active': selectedJob?.job_id === job.job_id }"
            type="button"
            @click="inspectJob(job.job_id)"
          >
            <div class="job-list-head">
              <strong>{{ job.job_id }}</strong>
              <el-tag size="small">{{ job.status }}</el-tag>
            </div>

            <div class="job-list-metrics">
              <span>{{ job.completed_items }}/{{ job.total_items }} 项</span>
              <span>{{ job.completed_images }} 图</span>
              <span>{{ formatTime(job.created_at) }}</span>
            </div>
          </button>

          <div v-if="!loading && !jobs.length" class="compact-empty compact-empty--sidebar">
            暂无历史任务
          </div>
        </div>
      </section>

      <section class="surface-card compact-card history-detail">
        <div class="section-title section-title-tight">
          <div>
            <h3>{{ selectedJob ? '任务详情' : '历史结果' }}</h3>
            <p class="subtle-text">
              {{ selectedJob ? `创建于 ${formatTime(selectedJob.created_at)}` : '从左侧选择任务查看详情。' }}
            </p>
          </div>

          <div v-if="selectedJob" class="section-actions">
            <el-button type="primary" plain @click="handleRerun(selectedJob.job_id)">重跑</el-button>
            <el-button type="danger" plain @click="handleDelete(selectedJob.job_id)">删除</el-button>
          </div>
        </div>

        <div class="history-detail-body">
          <ResultGallery
            :job="selectedJob"
            show-actions
            layout="history-strip"
            @cancel="selectedJob && handleCancel(selectedJob.job_id)"
          />
        </div>
      </section>
    </div>
  </div>
</template>
