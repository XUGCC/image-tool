export type JobStatus = 'queued' | 'running' | 'completed' | 'partial_success' | 'failed' | 'cancelled';
export type ItemStatus = JobStatus;
export type ImageStatus = 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';
export type AspectRatio = '1:1' | '4:3' | '3:4' | '16:9' | '9:16' | 'custom';
export type SeedMode = 'random' | 'fixed' | 'incremental';
export type OutputFormat = 'png' | 'jpg';

export interface GenerationSettings {
  images_per_prompt: number;
  aspect_ratio: AspectRatio;
  width: number;
  height: number;
  steps: number;
  seed_mode: SeedMode;
  base_seed: number | null;
  output_format: OutputFormat;
  filename_prefix: string;
  continue_on_item_error: boolean;
  avoid_text: boolean;
  avoid_watermark: boolean;
  avoid_brand_logo: boolean;
  avoid_ui_elements: boolean;
  avoid_border: boolean;
}

export interface NodeMapping {
  prompt_node_id: string;
  ksampler_node_id: string;
  latent_node_id: string;
  save_node_id: string;
}

export interface SystemConfig {
  comfyui_base_url: string;
  workflow_path: string;
  output_dir: string;
  temp_dir: string;
  job_store: string;
  node_mapping: NodeMapping;
  defaults: GenerationSettings;
}

export interface JobInputItem {
  filename: string;
  subject_prompt: string;
}

export interface ParsedItem extends JobInputItem {
  index: number;
  is_valid: boolean;
  validation_errors: string[];
}

export interface PreviewItem extends ParsedItem {
  assembled_prompt: string;
  applied_constraints: string[];
}

export interface ImageAsset {
  image_id: string;
  filename: string;
  status: ImageStatus;
  seed: number | null;
  width: number | null;
  height: number | null;
  format: OutputFormat | null;
  path: string | null;
  preview_url: string | null;
  download_url: string | null;
  comfy_prompt_id: string | null;
  error_message: string | null;
  created_at: string | null;
  finished_at: string | null;
}

export interface JobItem {
  item_id: string;
  index: number;
  filename: string;
  subject_prompt: string;
  assembled_prompt: string;
  applied_constraints: string[];
  status: ItemStatus;
  error_message: string | null;
  started_at: string | null;
  finished_at: string | null;
  images: ImageAsset[];
}

export interface JobProgress {
  total_items: number;
  completed_items: number;
  failed_items: number;
  total_images: number;
  completed_images: number;
  failed_images: number;
}

export interface JobDetail {
  job_id: string;
  status: JobStatus;
  cancel_requested: boolean;
  progress: JobProgress;
  settings: GenerationSettings;
  items: JobItem[];
  download_url: string | null;
  can_download: boolean;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  error_message: string | null;
  current_item_id: string | null;
  current_image_id: string | null;
}

export interface JobListItem {
  job_id: string;
  status: JobStatus;
  cancel_requested: boolean;
  created_at: string;
  finished_at: string | null;
  total_items: number;
  completed_items: number;
  failed_items: number;
  completed_images: number;
}

export interface JobListResponse {
  items: JobListItem[];
  page: number;
  page_size: number;
  total: number;
}

export interface HealthResponse {
  ok: boolean;
  config_loaded: boolean;
  workflow_valid: boolean;
  comfyui_reachable: boolean;
  checked_at: string;
  message: string;
}

export interface TestComfyUIResponse {
  ok: boolean;
  message: string;
  base_url: string;
}

export interface DeleteJobResponse {
  success: boolean;
  removed_files: boolean;
  removed_output_dir: string | null;
}
