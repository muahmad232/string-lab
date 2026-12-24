import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
  const apiBase = loadEnv(mode, process.cwd(), 'VITE_').VITE_API_BASE_URL?.trim();
  if (apiBase) {
    const url = new URL(apiBase);
    if (!['http:', 'https:'].includes(url.protocol) || url.pathname !== '/' || url.search || url.hash || url.username || url.password) {
      throw new Error('VITE_API_BASE_URL must be an http(s) origin without /api, a path, query or credentials.');
    }
  }
  return {
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks: { charts: ['recharts'], icons: ['lucide-react'] },
      },
    },
  },
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/docs': 'http://127.0.0.1:8000',
      '/openapi.json': 'http://127.0.0.1:8000',
    },
  },
  };
});
