import ElementPlus from 'element-plus';
import { mount } from '@vue/test-utils';

import SettingsForm from '@/components/SettingsForm.vue';
import { defaultSystemConfig } from '@/utils/config';

describe('SettingsForm', () => {
  it('emits save when save button is clicked', async () => {
    const wrapper = mount(SettingsForm, {
      global: {
        plugins: [ElementPlus],
      },
      props: {
        modelValue: defaultSystemConfig,
      },
    });

    await wrapper.findAll('button')[1].trigger('click');

    expect(wrapper.emitted('save')).toBeTruthy();
  });
});
