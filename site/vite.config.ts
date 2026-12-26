import { defineConfig, type Connect } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { existsSync, readFileSync, createReadStream } from 'node:fs'
import { resolve, extname } from 'node:path'

// Preview the companion checkout without writing to it or publishing its dataset.
const galleryCandidates = [
  resolve('../../cns-paper-figure-gallery'),
  resolve('../../../projects/cns-paper-figure-gallery'),
]
const gallery =
  galleryCandidates.find((dir) => existsSync(dir + '/index.html')) ?? galleryCandidates[0]
const available = existsSync(gallery + '/index.html')
const mount = ({ middlewares }: { middlewares: Connect.Server }) => {
  if (!available) return
  middlewares.use('/companion', (req, res, next) => {
    const path = req.url?.split('?')[0] || '/'
    if (path === '/' || path === '/index.html') {
      res.setHeader('Content-Type', 'text/html; charset=utf-8')
      return res.end(
        readFileSync(gallery + '/index.html', 'utf8').replace(
          '<div class="brand-title-row">',
          '<div class="brand-title-row"><a class="repo-star-link" href="/#gallery">← CNS Skills</a>',
        ),
      )
    }
    const types: Record<string, string> = {
      '.js': 'text/javascript',
      '.css': 'text/css',
      '.json': 'application/json',
      '.png': 'image/png',
      '.jpg': 'image/jpeg',
      '.html': 'text/html',
    }
    if (
      !/^\/(?:assets\/[\w-]+\.(?:js|css|png|jpg)|data\/[\w-]+\.json|support\.html|agent\.html)$/.test(
        path,
      ) ||
      !existsSync(gallery + path)
    )
      return next()
    res.setHeader('Content-Type', types[extname(path)])
    createReadStream(gallery + path).pipe(res)
  })
}
export default defineConfig({
  base: './',
  publicDir: '.generated/public',
  plugins: [
    react(),
    tailwindcss(),
    { name: 'local-companion', configureServer: mount, configurePreviewServer: mount },
  ],
  define: { __COMPANION__: JSON.stringify(available) },
})
