import { mkdir, copyFile, readFile, readdir, writeFile } from 'node:fs/promises'
import assert from 'node:assert/strict'
import sharp from 'sharp'

import { renderKnot } from './engrave.mjs'
const out = '.generated/public'
await mkdir(out + '/images', { recursive: true })
await renderKnot(out)
const read = async (path) => (await readFile(path, 'utf8')).replaceAll('\r\n', '\n')
const md = await read('../skills/cns-figure-skill/README.md')
const kit = await read('../skills/cns-figure-skill/scripts/cns_figure_kit.py')
const colors = {}
for (const [, name, block] of kit.matchAll(/    "(\w+)": \{\n        "name": "\1",([\s\S]*?)\n    \}/g)) {
  colors[name] = [...block.matchAll(/"(?:primary|secondary|accent|neutral)": "(#\w+)"/g)].map((m) => m[1])
}
const prompts = {}
const files = {}
for (const [, id, section] of md.matchAll(/^#### (R?\d+(?:–\d+)?)\. ([\s\S]*?)(?=^#### |(?![\s\S]))/gm)) {
  const raw = section.match(/```text\n([\s\S]*?)\n```/)?.[1]
  assert(raw, 'Missing prompt for ' + id)
  if (id.includes('–')) {
    for (const block of raw.split(/\n\n(?=# \d+\.)/)) prompts[block.match(/^# (\d+)/)[1]] = block
  } else prompts[id] = raw
  for (const [, path, stem] of section.matchAll(/\.\.\/\.\.\/examples\/([\w/]+\/(\w+))\.png/g)) {
    const key = (stem[0] === 'r' ? 'R' : '') + Number(stem.match(/\d+/)[0])
    const src = '../examples/' + path + '.png'
    const { width, height } = await sharp(src).metadata()
    const base = out + '/images/' + stem
    await copyFile(src, base + '.png')
    await sharp(src)
      .resize({ width: 840, withoutEnlargement: true })
      .webp({ quality: 87, smartSubsample: true })
      .toFile(base + '.webp')
    ;(files[key] ??= []).push({ stem, width, height })
  }
}
assert.equal(Object.keys(prompts).length, 26)
assert.equal(Object.keys(files).length, 26)
for (const id in prompts) {
  assert(prompts[id].includes('Use $cns-figure-skill') && md.includes(prompts[id]))
  assert.equal(files[id].length, id === '2' ? 3 : Number(id) <= 5 || id === 'R4' ? 2 : 1)
}
for (const [dir, prefix, count] of [
  ['fig1_showcase', '', 20],
  ['results_showcase', 'R', 13],
]) {
  const expected = (await readdir('../examples/' + dir)).filter(
    (x) => x.endsWith('.png') && x !== 'hero_banner.png',
  )
  const names = Object.entries(files)
    .filter(([id]) => id.startsWith('R') === !!prefix)
    .flatMap(([, v]) => v.map((i) => i.stem + '.png'))
  assert.equal(names.length, count)
  assert.deepEqual(names.sort(), expected.sort())
}
for (const name of ['wechat-pay.jpg', 'xqai-banner.svg', 'banner_en.png', 'banner_zh.png', 'logo.png']) {
  await copyFile('../assets/' + name, out + '/' + name)
}
await sharp('../assets/logo.png')
  .resize(112)
  .webp({ quality: 95 })
  .toFile(out + '/mark.webp')
for (const [source, family] of [
  ['@fontsource/instrument-serif', 'serif'],
  ['@fontsource-variable/dm-sans', 'sans'],
  ['@fontsource-variable/jetbrains-mono', 'mono'],
]) {
  const root = 'node_modules/' + source
  const stem = source.split('/')[1] + '-latin-' + (family === 'serif' ? '400' : 'wght') + '-'
  await copyFile(root + '/files/' + stem + 'normal.woff2', out + '/' + family + '.woff2')
  if (family === 'serif') await copyFile(root + '/files/' + stem + 'italic.woff2', out + '/italic.woff2')
  await copyFile(root + '/LICENSE', out + '/' + family + '-license.txt')
}
await writeFile('.generated/archive.json', JSON.stringify({ prompts, files, colors }))
console.log(
  'Verified 26 prompts, 20 + 13 plates and ' + Object.keys(colors).length + ' palette definitions.',
)
