import ElementPlus from 'element-plus';
import { mount } from '@vue/test-utils';

import ResultGallery from '@/components/ResultGallery.vue';
import type { JobDetail } from '@/types';

function createJob(overrides: Partial<JobDetail> = {}): JobDetail {
  return {
    job_id: 'job_20260408_182800_ab12cd',
    status: 'running',
    cancel_requested: false,
    progress: {
      total_items: 3,
      completed_items: 1,
      failed_items: 0,
      total_images: 3,
      completed_images: 1,
      failed_images: 0,
    },
    settings: {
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
    },
    items: [],
    download_url: '/api/jobs/job_20260408_182800_ab12cd/download',
    can_download: true,
    created_at: '2026-04-08T18:28:00+08:00',
    started_at: '2026-04-08T18:28:02+08:00',
    finished_at: null,
    error_message: null,
    current_item_id: 'item_123',
    current_image_id: 'img_123',
    ...overrides,
  };
}

describe('ResultGallery', () => {
  it('renders bulk download and cancel actions when actions are enabled', async () => {
    const openSpy = vi.spyOn(window, 'open').mockImplementation(() => null);

    const wrapper = mount(ResultGallery, {
      global: {
        plugins: [ElementPlus],
      },
      props: {
        job: createJob(),
        showActions: true,
      },
    });

    expect(wrapper.text()).toContain('批量下载');
    expect(wrapper.text()).toContain('取消后续生成');

    const cancelButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('取消后续生成'));

    expect(cancelButton).toBeTruthy();
    await cancelButton!.trigger('click');

    expect(wrapper.emitted('cancel')).toHaveLength(1);

    openSpy.mockRestore();
  });
});
