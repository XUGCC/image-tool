import { defineStore } from 'pinia';

import { getHealth, getSystemConfig, saveSystemConfig, testComfyUI } from '@/api/client';
import type { HealthResponse, SystemConfig, TestComfyUIResponse } from '@/types';

export const useSystemStore = defineStore('system', {
  state: () => ({
    config: null as SystemConfig | null,
    health: null as HealthResponse | null,
    lastComfyTest: null as TestComfyUIResponse | null,
  }),
  actions: {
    async fetchConfig() {
      this.config = await getSystemConfig();
      return this.config;
    },
    async fetchHealth() {
      this.health = await getHealth();
      return this.health;
    },
    async saveConfig(config: SystemConfig) {
      this.config = await saveSystemConfig(config);
      return this.config;
    },
    async runComfyTest() {
      this.lastComfyTest = await testComfyUI();
      return this.lastComfyTest;
    },
  },
});
