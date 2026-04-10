import { createRouter, createWebHistory } from 'vue-router';

import BatchPage from '@/pages/BatchPage.vue';
import HistoryPage from '@/pages/HistoryPage.vue';
import SettingsPage from '@/pages/SettingsPage.vue';

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'batch', component: BatchPage },
    { path: '/history', name: 'history', component: HistoryPage },
    { path: '/settings', name: 'settings', component: SettingsPage },
  ],
});

export default router;
