<script setup lang="ts">
import type { SystemConfig } from '@/types';

const props = defineProps<{
  modelValue: SystemConfig;
  saving?: boolean;
}>();

const emit = defineEmits<{
  (event: 'update:modelValue', value: SystemConfig): void;
  (event: 'save'): void;
  (event: 'test'): void;
}>();

function updateField<K extends keyof SystemConfig>(field: K, value: SystemConfig[K]) {
  emit('update:modelValue', { ...props.modelValue, [field]: value });
}

function updateNodeMapping(field: keyof SystemConfig['node_mapping'], value: string) {
  emit('update:modelValue', {
    ...props.modelValue,
    node_mapping: {
      ...props.modelValue.node_mapping,
      [field]: value,
    },
  });
}

function updateDefaults<K extends keyof SystemConfig['defaults']>(
  field: K,
  value: SystemConfig['defaults'][K],
) {
  emit('update:modelValue', {
    ...props.modelValue,
    defaults: {
      ...props.modelValue.defaults,
      [field]: value,
    },
  });
}
</script>

<template>
  <div class="stack">
    <div class="section-title">
      <div>
        <h3>系统配置</h3>
        <p class="subtle-text">保存前会执行 URL、路径、节点映射与工作流字段校验。</p>
      </div>
      <div style="display: flex; gap: 8px;">
        <el-button plain @click="emit('test')">测试 ComfyUI</el-button>
        <el-button type="primary" :loading="saving" @click="emit('save')">保存配置</el-button>
      </div>
    </div>

    <el-form label-position="top">
      <el-row :gutter="16">
        <el-col :md="12" :sm="24">
          <el-form-item label="ComfyUI 地址">
            <el-input :model-value="modelValue.comfyui_base_url" @update:model-value="updateField('comfyui_base_url', $event)" />
          </el-form-item>
        </el-col>
        <el-col :md="12" :sm="24">
          <el-form-item label="工作流路径">
            <el-input :model-value="modelValue.workflow_path" @update:model-value="updateField('workflow_path', $event)" />
          </el-form-item>
        </el-col>
        <el-col :md="12" :sm="24">
          <el-form-item label="输出目录">
            <el-input :model-value="modelValue.output_dir" @update:model-value="updateField('output_dir', $event)" />
          </el-form-item>
        </el-col>
        <el-col :md="12" :sm="24">
          <el-form-item label="临时目录">
            <el-input :model-value="modelValue.temp_dir" @update:model-value="updateField('temp_dir', $event)" />
          </el-form-item>
        </el-col>
        <el-col :span="24">
          <el-form-item label="SQLite 路径">
            <el-input :model-value="modelValue.job_store" @update:model-value="updateField('job_store', $event)" />
          </el-form-item>
        </el-col>
      </el-row>

      <div class="surface-card" style="padding: 16px;">
        <div class="section-title">
          <h3>工作流节点映射</h3>
        </div>
        <el-row :gutter="16">
          <el-col :md="6" :sm="12" :xs="24">
            <el-form-item label="Prompt 节点">
              <el-input :model-value="modelValue.node_mapping.prompt_node_id" @update:model-value="updateNodeMapping('prompt_node_id', $event)" />
            </el-form-item>
          </el-col>
          <el-col :md="6" :sm="12" :xs="24">
            <el-form-item label="KSampler 节点">
              <el-input :model-value="modelValue.node_mapping.ksampler_node_id" @update:model-value="updateNodeMapping('ksampler_node_id', $event)" />
            </el-form-item>
          </el-col>
          <el-col :md="6" :sm="12" :xs="24">
            <el-form-item label="Latent 节点">
              <el-input :model-value="modelValue.node_mapping.latent_node_id" @update:model-value="updateNodeMapping('latent_node_id', $event)" />
            </el-form-item>
          </el-col>
          <el-col :md="6" :sm="12" :xs="24">
            <el-form-item label="Save 节点">
              <el-input :model-value="modelValue.node_mapping.save_node_id" @update:model-value="updateNodeMapping('save_node_id', $event)" />
            </el-form-item>
          </el-col>
        </el-row>
      </div>

      <div class="surface-card" style="padding: 16px;">
        <div class="section-title">
          <h3>默认参数</h3>
        </div>
        <el-row :gutter="16">
          <el-col :md="8" :sm="12" :xs="24">
            <el-form-item label="宽度">
              <el-input-number :min="1" :model-value="modelValue.defaults.width" @update:model-value="updateDefaults('width', Number($event))" />
            </el-form-item>
          </el-col>
          <el-col :md="8" :sm="12" :xs="24">
            <el-form-item label="高度">
              <el-input-number :min="1" :model-value="modelValue.defaults.height" @update:model-value="updateDefaults('height', Number($event))" />
            </el-form-item>
          </el-col>
          <el-col :md="8" :sm="12" :xs="24">
            <el-form-item label="步数">
              <el-input-number :min="1" :max="50" :model-value="modelValue.defaults.steps" @update:model-value="updateDefaults('steps', Number($event))" />
            </el-form-item>
          </el-col>
          <el-col :md="8" :sm="12" :xs="24">
            <el-form-item label="每条生成张数">
              <el-input-number :min="1" :max="9" :model-value="modelValue.defaults.images_per_prompt" @update:model-value="updateDefaults('images_per_prompt', Number($event))" />
            </el-form-item>
          </el-col>
          <el-col :md="8" :sm="12" :xs="24">
            <el-form-item label="比例">
              <el-select :model-value="modelValue.defaults.aspect_ratio" @update:model-value="updateDefaults('aspect_ratio', $event)">
                <el-option label="1:1" value="1:1" />
                <el-option label="4:3" value="4:3" />
                <el-option label="3:4" value="3:4" />
                <el-option label="16:9" value="16:9" />
                <el-option label="9:16" value="9:16" />
                <el-option label="custom" value="custom" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :md="8" :sm="12" :xs="24">
            <el-form-item label="输出格式">
              <el-select :model-value="modelValue.defaults.output_format" @update:model-value="updateDefaults('output_format', $event)">
                <el-option label="PNG" value="png" />
                <el-option label="JPG" value="jpg" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-space wrap>
          <el-checkbox :model-value="modelValue.defaults.avoid_text" @update:model-value="updateDefaults('avoid_text', Boolean($event))">无文字</el-checkbox>
          <el-checkbox :model-value="modelValue.defaults.avoid_watermark" @update:model-value="updateDefaults('avoid_watermark', Boolean($event))">无水印</el-checkbox>
          <el-checkbox :model-value="modelValue.defaults.avoid_brand_logo" @update:model-value="updateDefaults('avoid_brand_logo', Boolean($event))">无品牌 logo</el-checkbox>
          <el-checkbox :model-value="modelValue.defaults.avoid_ui_elements" @update:model-value="updateDefaults('avoid_ui_elements', Boolean($event))">无 UI 元素</el-checkbox>
          <el-checkbox :model-value="modelValue.defaults.avoid_border" @update:model-value="updateDefaults('avoid_border', Boolean($event))">无边框</el-checkbox>
        </el-space>
      </div>
    </el-form>
  </div>
</template>
