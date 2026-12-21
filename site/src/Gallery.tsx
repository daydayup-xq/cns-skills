import { useState, useRef, useLayoutEffect } from 'react'
import { ArrowLeft, ArrowRight, ChevronDown, Expand, Minus, Plus, X, RotateCcw } from 'lucide-react'
import { cases, models, venues, repo, type Study, type Translate } from './data'
import { CopyBox, External } from './common'

export type Open = (list: Study[], study: Study, index: number) => void
type Props = { t: Translate; open: Open }
const synthetic = (t: Translate) =>
  t(
    'All Mode 2 plots read deterministic synthetic CSVs from Source_Data/. No plot arrays are hard-coded. These examples provide no clinical or observational evidence.',
    'Mode 2 的全部图表均读取 Source_Data/ 下的确定性合成演示 CSV，绘图代码中零硬编码数组，不代表真实临床或观测结论。',
  )
const rights = (t: Translate) =>
  t(
    'Original figures © their authors and publishers. Shown solely for attributed academic comparison.',
    '原图版权归原作者与出版方所有，仅作署名学术对照。',
  )
const variant = (s: Study, i: number, t: Translate) => {
  if (s.id === 'R4') return i === 0 ? 'Fig. 1 · Mode 1' : 'Fig. 2 · Mode 2'
  if (s.citation && i === 0) return t('Paper', '论文') + ' Fig. ' + s.citation.fig
  if (s.id === '2') return i === 1 ? t('V1 · Linework', 'V1 · 线稿') : t('V2 · Hybrid', 'V2 · 混合')
  return t('Skill output', '技能出图')
}
function Thumb({ s, i, open, t, list }: { s: Study; i: number; list: Study[] } & Props) {
  const f = s.files[i]
  return (
    <button
      className="thumb"
      aria-label={t('Enlarge ', '放大 ') + t(s.en, s.zh) + ' · ' + variant(s, i, t)}
      onClick={() => open(list, s, i)}
    >
      <img
        src={'./images/' + f.stem + '.webp'}
        width={f.width}
        height={f.height}
        alt={t(s.en, s.zh) + ' · ' + variant(s, i, t)}
        loading="lazy"
        decoding="async"
      />
      <Expand size={16} />
    </button>
  )
}
const selected = ['10', 'R5', '14', 'R11', '13', 'R10', '8', 'R7'].map((id) =>
  cases.find((c) => c.id === id)!,
)
export function Selected({ t, open }: Props) {
  const [offset, set] = useState(0)
  return (
    <section className="selected wrap">
      <div className="row">
        <h2>{t('Selected figures', '精选图版')}</h2>
        <a className="allcases" href="#gallery">
          {t('View all 26 cases', '浏览全部 26 组案例')} <ArrowRight size={17} />
        </a>
        <div className="pair">
          <button aria-label={t('Previous selection', '上一组')} onClick={() => set((offset + 6) % 8)}>
            <ArrowLeft />
          </button>
          <button aria-label={t('Next selection', '下一组')} onClick={() => set((offset + 2) % 8)}>
            <ArrowRight />
          </button>
        </div>
      </div>
      <div className="strip">
        {[0, 1, 2, 3].map((k) => {
          const s = selected[(offset + k) % 8]
          return (
            <figure key={s.id}>
              <Thumb s={s} i={0} t={t} open={open} list={selected} />
              <figcaption>
                <em>{s.journal}</em> {t(s.en, s.zh)}
              </figcaption>
            </figure>
          )
        })}
      </div>
      <p className="note">
        {t('Results figures use synthetic demonstration data.', '结果图使用合成演示数据。')}
      </p>
    </section>
  )
}
function Citation({ s, t }: { s: Study; t: Translate }) {
  const c = s.citation
  return (
    <div className="cite">
      <p>
        {c.title}. Fig. {c.fig}.
      </p>
      <External href={c.url}>{c.ref}</External>
      <p>{rights(t)}</p>
    </div>
  )
}
function Card({ s, list, t, open }: { s: Study; list: Study[] } & Props) {
  const [index, set] = useState(s.files.length - 1)
  return (
    <article className="study">
      <div className="meta">
        <span>
          {s.mode === 1 ? t('Case ', '案例 ') : ' '}
          {s.label}
        </span>
        <span>
          {s.journal}
          {s.width ? ' · ' + s.width + ' mm' : ''}
        </span>
      </div>
      <Thumb s={s} i={index} list={list} open={open} t={t} />
      <button className="study-title" onClick={() => open(list, s, index)}>
        {t(s.en, s.zh)} <Plus size={18} />
      </button>
      <div className="model">{models[s.model]}</div>
      {s.files.length > 1 && (
        <div className="variants">
          {s.files.map((f, i) => (
            <button key={f.stem} aria-pressed={index === i} onClick={() => set(i)}>
              {variant(s, i, t)}
            </button>
          ))}
        </div>
      )}
      {s.citation && (
        <details>
          <summary>{t('Paper & copyright', '论文出处与版权')}</summary>
          <Citation s={s} t={t} />
        </details>
      )}
      {s.id === 'R4' && (
        <p className="note">
          {t(
            'Fig. 2 inherits coral_slate from Fig. 1. The 128k OOM stays missing.',
            '图 2 继承图 1 的 coral_slate 配色，128k 显存溢出位置保留缺失值。',
          )}
        </p>
      )}
    </article>
  )
}
function Filter({
  items,
  value,
  set,
  label,
}: {
  items: string[]
  value: number
  set: (x: number) => void
  label: string
}) {
  return (
    <label className="dropdown">
      <select value={value} aria-label={label} onChange={(e) => set(Number(e.target.value))}>
        <option value={-1}>{label}</option>
        {items.map((item, i) => (
          <option value={i} key={item}>
            {item}
          </option>
        ))}
      </select>
      <ChevronDown size={15} />
    </label>
  )
}
export function Gallery({ t, open }: Props) {
  const [mode, M] = useState(0),
    [model, A] = useState(-1),
    [venue, V] = useState(-1)
  const list = cases.filter(
    (s) =>
      (!mode || mode === s.mode) && (model < 0 || model === s.model) && (venue < 0 || venue === s.venue),
  )
  function reset() {
    M(0)
    A(-1)
    V(-1)
  }
  return (
    <section id="gallery" className="block-section wrap">
      <p className="kicker">03 / cns-figure-skill</p>
      <div className="section-intro">
        <h2>{t('Figure gallery', '实测图廊')}</h2>
        <p>
          {t(
            '14 conceptual cases and 12 results cases. Open any plate for the original PNG, prompt and production notes. Compare cases 1–5 with the cited paper figures.',
            '14 组概念主图，12 组结果图。点击任意图版即可查看高清 PNG、原始提示词和制图参数。案例 1–5 可切换对照论文原图。',
          )}
        </p>
      </div>
      <div className="filters">
        <div className="modes">
          {[t('All', '全部'), 'Mode 1', 'Mode 2'].map((x, i) => (
            <button key={i} aria-pressed={i === mode} onClick={() => M(i)}>
              {x}
            </button>
          ))}
        </div>
        <Filter items={models} value={model} set={A} label={t('All models', '全部模型')} />
        <Filter items={venues} value={venue} set={V} label={t('All venues', '全部期刊与会议')} />
        <span aria-live="polite">{list.length} / 26</span>
        <button
          className="reset"
          title={t('Reset filters', '重置筛选')}
          aria-label={t('Reset filters', '重置筛选')}
          onClick={reset}
        >
          <RotateCcw size={16} />
        </button>
      </div>
      <div className="archive-note">
        {mode !== 2 && <p>{rights(t)}</p>}
        {mode !== 1 && <p>{synthetic(t)}</p>}
      </div>
      <div className="grid-cases">
        {list.map((s) => (
          <Card key={s.id} {...{ s, t, open, list }} />
        ))}
      </div>
      {!list.length && (
        <div className="empty">
          {t('No cases match this combination.', '没有符合这组条件的案例。')}{' '}
          <button onClick={reset}>{t('Reset filters', '重置筛选')}</button>
        </div>
      )}
      <section className="audit">
        <h3>{t('Four-model audit matrix', '四模型审计矩阵')}</h3>
        <p>
          {t(
            'The project reports that all 26 zero-context cases passed vector, font, bounds and overlap checks with zero warnings. Counts refer to cases, including paired figures as one case.',
            '项目记录显示，26 组零上下文案例均通过矢量、字体、边界与重叠审计，警告数为零。下表按案例计数，成对图版计为一组。',
          )}
        </p>
        <table>
          <thead>
            <tr>
              <th>{t('Model', '模型')}</th>
              <th>Mode 1</th>
              <th>Mode 2</th>
              <th>{t('Total', '总计')}</th>
            </tr>
          </thead>
          <tbody>
            {models.map((name, i) => {
              const group = cases.filter((s) => s.model === i)
              return (
                <tr key={i}>
                  <th>
                    {name}
                    <small>{i === 1 ? 'Codex' : 'Antigravity'}</small>
                  </th>
                  {[1, 2].map((m) => (
                    <td key={m}>
                      {group
                        .filter((s) => s.mode === m)
                        .map((s) => s.id)
                        .join(', ')}
                    </td>
                  ))}
                  <td>{group.length}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
        <External
          href={
            repo + '/blob/main/skills/cns-figure-skill/README.md#multi-model-zero-context-showcase-gallery'
          }
        >
          {t('Read the audit notes', '查看审计记录')}
        </External>
      </section>
    </section>
  )
}
export type View = { list: Study[]; s: Study; i: number }
export function Viewer({ view, t, close, open }: { view: View; close: () => void } & Props) {
  const { list, s, i } = view
  const ref = useRef<HTMLDialogElement>(null),
    stage = useRef<HTMLDivElement>(null)
  const [zoom, setZoom] = useState(1)
  const file = s.files[i]
  const drag = useRef<{ x: number; y: number; left: number; top: number } | null>(null)
  const moved = useRef(false)
  const go = (delta: number) => {
    const next = list[(list.indexOf(s) + delta + list.length) % list.length]
    open(list, next, next.files.length - 1)
  }
  useLayoutEffect(() => {
    const d = ref.current!
    const origin = document.activeElement as HTMLElement
    d.showModal()
    return () => {
      d.close()
      origin.focus({ preventScroll: true })
    }
  }, [])
  useLayoutEffect(() => {
    const el = stage.current!
    el.scrollTo((el.scrollWidth - el.clientWidth) / 2, (el.scrollHeight - el.clientHeight) / 2)
  }, [zoom, file])
  useLayoutEffect(() => {
    setZoom(1)
  }, [file])
  const palette =
    s.palette ||
    (s.id === '11'
      ? t('Natural anatomical colors', '自然解剖色')
      : s.id === '12'
        ? t('Copper and silver', '铜银金属色')
        : t('Unrecorded', '未记录'))
  return (
    <dialog
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
      aria-label={t(s.en, s.zh)}
      onKeyDown={(e) => {
        if (e.key === 'ArrowRight') go(1)
        if (e.key === 'ArrowLeft') go(-1)
      }}
    >
      <div className="viewer">
        <div className="toolbar">
          <button
            disabled={list.length === 1}
            aria-label={t('Previous case', '上一组')}
            onClick={() => go(-1)}
          >
            <ArrowLeft />
          </button>
          <button disabled={list.length === 1} aria-label={t('Next case', '下一组')} onClick={() => go(1)}>
            <ArrowRight />
          </button>
          <span>
            {' '}
            {s.label} / {s.journal}
          </span>
          <button
            disabled={zoom <= 1}
            aria-label={t('Zoom out', '缩小')}
            onClick={() => setZoom(zoom - 0.5)}
          >
            <Minus />
          </button>
          <button aria-label={t('Fit image', '适应窗口')} onClick={() => setZoom(1)}>
            {zoom * 100}%
          </button>
          <button
            disabled={zoom >= 5}
            aria-label={t('Zoom in', '放大')}
            onClick={() => setZoom(zoom + 0.5)}
          >
            <Plus />
          </button>
          <button aria-label={t('Close', '关闭')} onClick={close}>
            <X />
          </button>
        </div>
        <div className="stage" ref={stage} tabIndex={0} aria-label={t('Figure preview', '图版预览')}>
          <img
            key={file.stem}
            src={'./images/' + file.stem + '.png'}
            width={file.width}
            height={file.height}
            alt={t(s.en, s.zh) + ' · ' + variant(s, i, t)}
            style={{
              width: zoom * 100 + '%',
              height: zoom * 100 + '%',
              cursor: zoom === 1 ? 'zoom-in' : 'grab',
            }}
            draggable={false}
            onPointerDown={(e) => {
              moved.current = false
              if (zoom === 1 || e.pointerType === 'touch' || e.button !== 0) return
              const el = stage.current!
              drag.current = { x: e.clientX, y: e.clientY, left: el.scrollLeft, top: el.scrollTop }
              e.currentTarget.setPointerCapture(e.pointerId)
            }}
            onLostPointerCapture={() => {
              drag.current = null
            }}
            onPointerMove={(e) => {
              const origin = drag.current
              if (!origin || !e.currentTarget.hasPointerCapture(e.pointerId)) return
              const dx = e.clientX - origin.x,
                dy = e.clientY - origin.y
              if (Math.hypot(dx, dy) > 3) moved.current = true
              if (moved.current) stage.current!.scrollTo(origin.left - dx, origin.top - dy)
            }}
            onClick={() => {
              if (!moved.current) setZoom(zoom === 1 ? 2 : 1)
            }}
          />
        </div>
        <aside key={s.id}>
          <p className="kicker">
            Mode {s.mode} / {s.label}
          </p>
          <h2>{t(s.en, s.zh)}</h2>
          {s.files.length > 1 && (
            <div className="variants">
              {s.files.map((f, j) => (
                <button key={j} aria-pressed={i === j} onClick={() => open(list, s, j)}>
                  {variant(s, j, t)}
                </button>
              ))}
            </div>
          )}
          {s.citation && <Citation t={t} s={s} />}
          {s.mode === 2 && <p className="note">{synthetic(t)}</p>}
          {s.id === 'R4' && (
            <p>
              {t(
                'Fig. 1 locks coral_slate. Fig. 2 reuses it unchanged and leaves out the missing 128k OOM point.',
                '图 1 锁定 coral_slate，图 2 原样继承，128k 处显存溢出，保留缺失值。',
              )}
            </p>
          )}
          <dl>
            {[
              [t('Output model', '出图模型'), models[s.model]],
              [t('Column width', '出图栏宽'), s.width ? s.width + ' mm' : t('Unrecorded', '未记录')],
              [t('Locked palette', '锁定配色'), palette],
            ].map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          {s.colors.length > 0 && (
            <div className="swatches">
              {s.colors.map((c) => (
                <span key={c} title={c} style={{ backgroundColor: c }} />
              ))}
            </div>
          )}
          <details className="prompt">
            <summary>{t('Full original prompt', '完整原始提示词')}</summary>
            <CopyBox value={s.prompt} t={t} small />
            <pre lang="en">{s.prompt}</pre>
          </details>
          <External href={'./images/' + file.stem + '.png'}>
            {t('Open PNG', '查看 PNG')} · {file.width} × {file.height}
          </External>
        </aside>
      </div>
    </dialog>
  )
}
