import { createCanvas } from '@napi-rs/canvas'
import sharp from 'sharp'
const { sin, cos, PI, hypot } = Math
const cross = ([a, b, c], [x, y, z]) => [b * z - c * y, c * x - a * z, a * y - b * x]
const unit = ([x, y, z]) => {
  const k = 1 / hypot(x, y, z)
  return [x * k, y * k, z * k]
}

// Orthographic trefoil. Sort the ink strips back to front so the strands
// pass over and under one another without transparency at crossings.
function engrave(c) {
  const g = c.getContext('2d')
  g.scale(4, 4)
  const count = 432,
    lines = 46
  function at(t) {
    const x = sin(t) + 2 * sin(2 * t),
      y = cos(t) - 2 * cos(2 * t) + 0.46
    return [310 + 74 * (x * 0.96 + y * 0.28), 254 + 71 * (y * 0.96 - x * 0.28), -77 * sin(3 * t)]
  }
  const rings = Array.from({ length: count }, (_, i) => {
    const t = (2 * PI * i) / count
    const a = at(t),
      b = at(t + 0.001),
      d = unit([b[0] - a[0], b[1] - a[1], b[2] - a[2]])
    const u = unit(cross([0, 0, 1], d)),
      v = cross(d, u)
    const r = 48 + 6 * cos(3 * t - 0.8)
    const points = Array.from({ length: lines + 1 }, (_, j) => {
      const angle = (PI * j) / lines
      const x = cos(angle),
        y = sin(angle)
      const normal = [u[0] * x + v[0] * y, u[1] * x + v[1] * y, u[2] * x + v[2] * y]
      const light = Math.max(0, -0.28 * normal[0] - 0.62 * normal[1] + 0.68 * normal[2])
      return { x: a[0] + normal[0] * r, y: a[1] + normal[1] * r, light }
    })
    return { points, z: a[2], i }
  })
  g.lineJoin = 'round'
  for (const { points: p, i, z } of [...rings].sort((a, b) => a.z - b.z)) {
    const q = rings[(i + 1) % count].points
    g.beginPath()
    p.forEach(({ x, y }) => g.lineTo(x, y))
    for (let j = lines; j >= 0; j--) g.lineTo(q[j].x, q[j].y)
    g.closePath()
    g.fillStyle = g.strokeStyle = z < -36 ? '#c5dcd4' : '#eef2e8'
    g.lineWidth = 0.75
    g.fill()
    g.stroke()
    g.lineCap = 'round'
    p.forEach(({ x, y, light }, j) => {
      g.beginPath()
      g.moveTo(x, y)
      g.lineTo(q[j].x, q[j].y)
      g.lineWidth = 1.58 - light * 1.07
      g.strokeStyle = light < 0.24 ? '#043f46' : light < 0.55 ? '#07585b' : '#097877'
      g.stroke()
    })
    if (i % 3 === 0) {
      g.beginPath()
      p.forEach(({ x, y }) => g.lineTo(x, y))
      g.lineWidth = 0.58
      g.strokeStyle = '#07545bc4'
      g.stroke()
    }
  }
}

export async function renderKnot(out) {
  const canvas = createCanvas(2480, 2080)
  engrave(canvas)
  const master = canvas.toBuffer('image/png')
  for (const width of [480, 960, 1600]) {
    await sharp(master)
      .resize(width)
      .webp({ quality: 94, smartSubsample: true })
      .toFile(out + '/knot-' + width + '.webp')
  }
}
