import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'

/** Link previews need full addresses. Vercel provides the production domain at build time. */
const siteUrl = (): Plugin => {
  const host = process.env.VERCEL_PROJECT_PRODUCTION_URL
  return { name: 'site-url', transformIndexHtml: (html) => html.replaceAll('%SITE_URL%', host ? `https://${host}` : '') }
}

export default defineConfig({
  plugins: [react(), siteUrl()],
  build: { chunkSizeWarningLimit: 900 },
})
