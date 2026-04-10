import type { GenerationSettings, SystemConfig } from '@/types';

export function cloneDeep<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}

export const defaultGenerationSettings: GenerationSettings = {
  images_per_prompt: 1,
  aspect_ratio: '4:3',
  width: 1024,
  height: 768,
  steps: 8,
  seed_mode: 'random',
  base_seed: null,
  output_format: 'png',
  filename_prefix: 'z-image-batch',
  continue_on_item_error: true,
  avoid_text: true,
  avoid_watermark: true,
  avoid_brand_logo: true,
  avoid_ui_elements: true,
  avoid_border: true,
};

export const defaultSystemConfig: SystemConfig = {
  comfyui_base_url: 'http://127.0.0.1:8188',
  workflow_path: './image_z_image_turbo.json',
  output_dir: './backend/outputs',
  temp_dir: './backend/temp',
  job_store: './backend/data/jobs.sqlite',
  node_mapping: {
    prompt_node_id: '57:27',
    ksampler_node_id: '57:3',
    latent_node_id: '57:13',
    save_node_id: '9',
  },
  defaults: cloneDeep(defaultGenerationSettings),
};
