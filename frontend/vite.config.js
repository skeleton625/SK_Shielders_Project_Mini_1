import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    host: '0.0.0.0',
    // Docker on Windows does not forward file-change events into the container,
    // so poll for changes to keep HMR / refresh working.
    watch: {
      usePolling: true,
      interval: 300,
    },
    proxy: {
      '/release-records/': 'http://release_lab:80',
      '/api': 'http://backend:5000',
    },
  },
})
