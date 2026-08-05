import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'node:path'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
resolve: {
    alias: {
      // Dashboard module is an isolated Next.js-style UI module that uses
      // `@/` imports rooted at the Dashboard module itself. The host app does
      // not use `@` anywhere, so map it to the Dashboard module root.
      '@': path.resolve(__dirname, 'src/Dashboard'),
    },
  },
  server: {
    host: '0.0.0.0',
    port: 5173,
  },
})
