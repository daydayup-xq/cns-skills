import { useEffect, useState } from 'react'
import { Copy, Check, ArrowUpRight } from 'lucide-react'
import type { Translate } from './data'
export function CopyBox({ value, t, small = false }: { value: string; t: Translate; small?: boolean }) {
  const [state, set] = useState(0)
  useEffect(() => {
    if (state) {
      const timer = setTimeout(() => set(0), 2400)
      return () => clearTimeout(timer)
    }
  }, [state])
  async function copy() {
    try {
      await navigator.clipboard.writeText(value)
      set(1)
    } catch {
      set(2)
    }
  }
  const label =
    state === 1
      ? t('Copied', '已复制')
      : state === 2
        ? t('Select text to copy', '请手动选择复制')
        : t('Copy', '复制')
  return (
    <div className={'copybox' + (small ? ' compact' : '')}>
      {!small && <pre>{value}</pre>}
      <button onClick={copy} aria-label={label} title={label}>
        {state === 1 ? <Check /> : <Copy />}
        <span aria-live="polite" className={state || small ? '' : 'sr-only'}>
          {label}
        </span>
      </button>
    </div>
  )
}
export function External({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <a href={href} target="_blank" rel="noreferrer" className="external">
      {children}
      <ArrowUpRight size={16} />
    </a>
  )
}
