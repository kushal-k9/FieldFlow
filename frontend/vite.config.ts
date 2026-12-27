import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv, type Plugin } from 'vite'

/**
 * For static hosts (Netlify): writes a _redirects file that forwards /api/* to the
 * backend, so the browser keeps calling its own origin. Does nothing when no backend
 * address is configured, as in the Docker build where nginx does the proxying.
 */
function apiProxyRedirects(backendUrl: string | undefined): Plugin {
  const target = backendUrl?.replace(/\/+$/, '')
  return {
    name: 'api-proxy-redirects',
    apply: 'build',
    generateBundle() {
      if (!target) return
      this.emitFile({
        type: 'asset',
        fileName: '_redirects',
        source: `/api/*  ${target}/api/:splat  200!\n`,
      })
    },
  }
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_')
  return {
    plugins: [react(), tailwindcss(), apiProxyRedirects(env.VITE_BACKEND_URL)],
    server: {
      port: 5173,
      // In development, forward /api calls to FastAPI so the browser sees one origin.
      proxy: {
        '/api': { target: 'http://localhost:8000', changeOrigin: true, ws: true },
      },
    },
  }
})
