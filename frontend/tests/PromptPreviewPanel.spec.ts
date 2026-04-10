import ElementPlus from 'element-plus';
import { nextTick } from 'vue';
import { mount } from '@vue/test-utils';

import PromptPreviewPanel from '@/components/PromptPreviewPanel.vue';

describe('PromptPreviewPanel', () => {
  it('renders prompt summary and opens a dialog with the full content', async () => {
    const longPrompt =
      '透明玻璃杯中的温热白开水，桌面静物，轻微热气，清透干净，柔和自然光，写实摄影风格，无文字，无水印，无品牌 logo，无 UI 元素，无边框，突出玻璃质感与干净背景，画面保持留白，主体居中，桌面材质自然，背景简洁统一，避免杂乱元素。';

    const wrapper = mount(PromptPreviewPanel, {
      attachTo: document.body,
      global: {
        plugins: [ElementPlus],
        stubs: {
          teleport: true,
        },
      },
      props: {
        items: [
          {
            index: 1,
            filename: 'food-30001-warm-water.jpg',
            subject_prompt: '透明玻璃杯中的温热白开水',
            is_valid: true,
            validation_errors: [],
            assembled_prompt: longPrompt,
            applied_constraints: ['无文字', '无水印'],
          },
        ],
      },
    });

    expect(wrapper.text()).toContain('food-30001-warm-water.jpg');
    expect(wrapper.text()).toContain('2 条约束');
    expect(wrapper.text()).toContain('点击查看全部');
    expect(wrapper.text()).not.toContain(longPrompt);

    await wrapper.find('.preview-list-row').trigger('click');
    await nextTick();

    expect(wrapper.text()).toContain(longPrompt);
    expect(wrapper.text()).not.toContain('原始主体描述');
    expect(wrapper.text()).toContain('已应用约束');
    expect(wrapper.text()).toContain('无文字');
    expect(wrapper.text()).toContain('无水印');
  });
});
