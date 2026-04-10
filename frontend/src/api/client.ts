import http from './http';
import type {
  CreateJobResponse,
  DeleteJobResponse,
  HealthResponse,
  JobDetail,
  JobInputItem,
  JobListResponse,
  ParsedItem,
  PreviewItem,
  SystemConfig,
  TestComfyUIResponse,
  GenerationSettings,
} from '@/types';

export async function parseRawText(raw_text: string) {
  const { data } = await http.post<{ items: ParsedItem[] }>('/parser/parse', { raw_text });
  return data;
}

export async function previewJob(items: JobInputItem[], settings: GenerationSettings) {
  const { data } = await http.post<{ items: PreviewItem[] }>('/jobs/preview', { items, settings });
  return data;
}

export async function createJob(items: JobInputItem[], settings: GenerationSettings) {
  const { data } = await http.post<CreateJobResponse>('/jobs', { items, settings });
  return data;
}

export async function getJob(jobId: string) {
  const { data } = await http.get<JobDetail>(`/jobs/${jobId}`);
  return data;
}

export async function listJobs(page = 1, pageSize = 20, status?: string) {
  const { data } = await http.get<JobListResponse>('/jobs', {
    params: { page, page_size: pageSize, status: status || undefined },
  });
  return data;
}

export async function cancelJob(jobId: string) {
  const { data } = await http.post<JobDetail>(`/jobs/${jobId}/cancel`);
  return data;
}

export async function rerunJob(jobId: string) {
  const { data } = await http.post<CreateJobResponse>(`/jobs/${jobId}/rerun`);
  return data;
}

export async function deleteJob(jobId: string, removeFiles: boolean) {
  const { data } = await http.delete<DeleteJobResponse>(`/jobs/${jobId}`, {
    params: { remove_files: removeFiles },
  });
  return data;
}

export async function getSystemConfig() {
  const { data } = await http.get<SystemConfig>('/system/config');
  return data;
}

export async function saveSystemConfig(config: SystemConfig) {
  const { data } = await http.put<SystemConfig>('/system/config', config);
  return data;
}

export async function getHealth() {
  const { data } = await http.get<HealthResponse>('/system/health');
  return data;
}

export async function testComfyUI() {
  const { data } = await http.post<TestComfyUIResponse>('/system/test-comfyui');
  return data;
}
