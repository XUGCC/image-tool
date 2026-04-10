import { defineStore } from 'pinia';

import { cancelJob, getJob } from '@/api/client';
import type { JobDetail } from '@/types';

const STORAGE_KEY = 'image-tool-current-job-id';

export const useJobStore = defineStore('job', {
  state: () => ({
    currentJobId: localStorage.getItem(STORAGE_KEY) || '',
    currentJob: null as JobDetail | null,
    pollingTimer: 0 as number | undefined,
    isPolling: false,
  }),
  actions: {
    async fetchJob(jobId = this.currentJobId) {
      if (!jobId) {
        this.currentJob = null;
        return null;
      }
      const detail = await getJob(jobId);
      this.currentJobId = detail.job_id;
      this.currentJob = detail;
      localStorage.setItem(STORAGE_KEY, detail.job_id);
      return detail;
    },
    async cancelCurrentJob() {
      if (!this.currentJobId) {
        return null;
      }
      const detail = await cancelJob(this.currentJobId);
      this.currentJob = detail;
      if (detail && ['completed', 'partial_success', 'failed', 'cancelled'].includes(detail.status)) {
        this.stopPolling();
      } else if (detail && !this.isPolling) {
        this.startPolling(detail.job_id);
      }
      return detail;
    },
    startPolling(jobId: string) {
      this.stopPolling();
      this.currentJobId = jobId;
      localStorage.setItem(STORAGE_KEY, jobId);
      this.isPolling = true;
      void this.fetchJob(jobId);
      this.pollingTimer = window.setInterval(async () => {
        const detail = await this.fetchJob(jobId);
        if (detail && ['completed', 'partial_success', 'failed', 'cancelled'].includes(detail.status)) {
          this.stopPolling();
        }
      }, 2000);
    },
    stopPolling() {
      if (this.pollingTimer) {
        window.clearInterval(this.pollingTimer);
      }
      this.pollingTimer = undefined;
      this.isPolling = false;
    },
    clearCurrentJob() {
      this.stopPolling();
      this.currentJobId = '';
      this.currentJob = null;
      localStorage.removeItem(STORAGE_KEY);
    },
  },
});
