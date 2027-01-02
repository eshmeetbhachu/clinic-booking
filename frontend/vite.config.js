import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // The API allows only this origin (FRONTEND_ORIGIN), so never switch ports.
  server: { port: 5173, strictPort: true },
})
