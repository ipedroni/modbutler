import tailwind from '@tailwindcss/vite'
import {fileURLToPath} from 'node:url'
import {readFileSync} from 'node:fs'

const history = readFileSync(new URL('../../CHANGELOG.md', import.meta.url), 'utf8')
const version = history.match(/^## (v[0-9]{3}) — [0-9]{4}-[0-9]{2}-[0-9]{2}$/m)?.[1]
if (!version) throw Error('Confira a versão no CHANGELOG.md')

export default {
  plugins: [tailwind(), {
    name: 'mod-butler-version',
    transformIndexHtml: html => html.replace('__APP_VERSION__', version)
  }],
  define: { __APP_VERSION__: JSON.stringify(version) },
  resolve: {alias: {'@coss/ui': fileURLToPath(new URL('./vendor', import.meta.url))}}
}
