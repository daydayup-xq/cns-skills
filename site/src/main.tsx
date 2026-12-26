import { useState, useLayoutEffect, useRef, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowDown,
  ArrowRight,
  ArrowUp,
  ArrowUpRight,
  GalleryHorizontalEnd,
  Menu,
  X,
  Star,
} from 'lucide-react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useGSAP } from '@gsap/react'
import { skills, repo, papers, install, type Translate } from './data'
import { CopyBox, External } from './common'
import { Knot } from './Knot'
import { Gallery, Selected, Viewer, type View, type Open } from './Gallery'
import './style.css'

declare const __COMPANION__: boolean
gsap.registerPlugin(useGSAP, ScrollTrigger)
const companion =
  __COMPANION__ && ['localhost', '127.0.0.1'].includes(location.hostname) ? './companion/' : papers

function Philosophy({ t }: { t: Translate }) {
  const points = [
    [
      t('Start with the task.', '从眼前的任务开始。'),
      t(
        'A paragraph edit can stay a paragraph edit. Add structure when the project needs it.',
        '改一段话就直接改。面对散落的实验记录或研究转向时，再梳理结构。',
      ),
    ],
    [
      t('Keep the record on disk.', '把记录留在磁盘上。'),
      t(
        'Another agent can pick up the same files after a context reset.',
        '即使清空上下文或换一个模型，也能从同一组文件接着做。',
      ),
    ],
    [
      t('Check what can be measured.', '把能量化的交给工具检查。'),
      t(
        'Verify evaluation hashes, column widths and citations. Leave scientific judgment to the author and model.',
        '工具核查评测哈希、栏宽和引用。科学判断留给作者与模型。',
      ),
    ],
    [
      t('Justify each addition.', '每一处新增都要有理由。'),
      t(
        'Before adding a loss term or a panel, ask what the simpler version missed.',
        '多加一项损失函数或一张子图前，先说清简单方案遗漏了什么。',
      ),
    ],
    [
      t('Get a fresh reading.', '让陌生读者先看。'),
      t(
        'Review a draft or composite figure without the conversation that produced it.',
        '脱离起草时的对话，独立审读论文初稿和组合图。',
      ),
    ],
  ]
  return (
    <section className="dark" id="philosophy">
      <div className="wrap block-section">
        <p className="kicker">{t('01 / Philosophy', '01 / 设计理念')}</p>
        <div className="principles">
          <div>
            <h2>{t('Five principles', '五条原则')}</h2>
            <ol>
              {points.map(([a, b], i) => (
                <li key={i}>
                  <span>0{i + 1}</span>
                  <div>
                    <h3>{a}</h3>
                    <p>{b}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
          <figure className="flow">
            <svg viewBox="0 0 420 404" role="img" aria-labelledby="flow-title flow-desc">
              <title id="flow-title">{t('Four independent skills', '四套独立技能')}</title>
              <desc id="flow-desc">
                {t(
                  'Research hands source data to Figure. Figure hands notes to Writing. Evolve audits installed skills.',
                  '研究交付源数据，制图交付图表说明，写作读取说明。Evolve 负责审计已安装的技能。',
                )}
              </desc>
              <defs>
                <marker id="head" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
                  <path d="M0 0 6 3.5 0 7" fill="none" stroke="#96c6ba" />
                </marker>
              </defs>
              <g stroke="#96c6ba" fill="none" strokeWidth="1.3" markerEnd="url(#head)">
                <path d="M120 98V166" />
                <path d="M120 236V304" />
                {[63, 201, 339].map((y) => (
                  <path
                    key={y}
                    strokeDasharray="4 4"
                    d={
                      y === 201
                        ? 'M307 201H224'
                        : 'M307 201H286Q278 201 278 ' +
                          (y === 63 ? 193 : 209) +
                          'V' +
                          (y === 63 ? 71 : y === 339 ? 331 : 209) +
                          'Q278 ' +
                          y +
                          ' 270 ' +
                          y +
                          'H224'
                    }
                  />
                ))}
              </g>
              {[t('Research', '科研实验'), t('Figure', '科学制图'), t('Writing', '论文写作')].map(
                (name, i) => (
                  <g key={i} transform={'translate(15 ' + (28 + 138 * i) + ')'}>
                    <rect width="208" height="70" fill={i === 1 ? '#b9ded0' : '#0d2b2e'} stroke="#8fb3ad" />
                    <text x="16" y="42" fontSize="19" fill={i === 1 ? '#0d2b2e' : '#f7f6ee'}>
                      {name}
                    </text>
                    <text x="166" y="40" fontSize="12" fill={i === 1 ? '#0d2b2e' : '#b9ded0'}>
                      0{i + 1}
                    </text>
                  </g>
                ),
              )}
              <g fontFamily="var(--mono)" fontSize="12" fill="#c1d9d3">
                <text x="132" y="136">
                  Source_Data/
                </text>
                <text x="132" y="274">
                  FigX/README.md
                </text>
              </g>
              <rect x="307" y="166" width="105" height="70" stroke="#e7b467" fill="none" />
              <text x="359" y="207" textAnchor="middle" fill="#efc484" fontSize="18">
                {t('Evolve', '技能维护')}
              </text>
            </svg>
            <figcaption>
              {t(
                'Each skill works on its own. Solid arrows pass files on disk. Dashed arrows mark the skills Evolve can audit.',
                '每套技能均可独立使用。实线表示磁盘文件交接，虚线表示 Evolve 可审计的技能。',
              )}
            </figcaption>
          </figure>
        </div>
      </div>
    </section>
  )
}
function Guide({ t, active, select }: { t: Translate; active: number; select: (n: number) => void }) {
  const all = skills(t),
    s = all[active]
  const slug = 'cns-' + s.name.toLowerCase() + '-skill'
  return (
    <section id="skills" className="wrap block-section">
      <p className="kicker">{t('02 / Skill guide', '02 / 技能导览')}</p>
      <div className="guide">
        <div>
          {all.map((a, i) => (
            <button key={i} aria-pressed={active === i} onClick={() => select(i)}>
              <span>0{i + 1}</span>
              {t(a.name, a.zh)} <small>v{a.version}-beta</small>
              <ArrowRight />
            </button>
          ))}
        </div>
        <article aria-live="polite">
          <code>{slug}</code>
          <h2>{s.headline}</h2>
          <p>{s.body}</p>
          <p>{s.extra}</p>
          <CopyBox value={s.prompt} t={t} />
          <External href={repo + '/tree/main/skills/' + slug}>
            {t('Skill documentation', '技能文档')}
          </External>
        </article>
      </div>
      <div className="companion">
        <GalleryHorizontalEnd />
        <div>
          <h3>CNS Paper Figure Gallery</h3>
          <p>
            {t(
              'Study published figures by discipline, palette or layout. Each entry links back to its DOI.',
              '按学科、色板和版式检索已发表的论文图，每条记录都可回溯 DOI。',
            )}
          </p>
        </div>
        <div>
          <a href={companion}>
            {t('Browse papers', '浏览论文图库')} <ArrowRight size={16} />
          </a>
          {companion !== papers && <External href={papers}>{t('Live site', '线上图库')}</External>}
        </div>
      </div>
    </section>
  )
}
function Start({ t }: { t: Translate }) {
  const [tab, set] = useState(0)
  const commands = [
    install(t),
    'git clone ' + repo + '.git\ncd cns-skills\npython3 install.py',
    t(
      'Use $cns-research-skill to adopt this repo. Scan first, show me duplicate versions and orphan results, and do not modify anything until I approve.',
      '用 $cns-research-skill 接管这个仓库。先只做扫描，告诉我重复版本和孤儿结果，在我确认之前不要改动任何文件。',
    ),
  ]
  const notes = [
    t(
      'Paste this into your agent. The installer detects Claude Code, Codex, Antigravity, Cursor and ~/.agents/skills.',
      '粘贴到你的 Agent，安装器可自动探测 Claude Code、Codex、Antigravity、Cursor 和 ~/.agents/skills。',
    ),
    t(
      'Run from a terminal. To limit the installation, choose one of the options below.',
      '在终端执行。如需限定安装范围，可使用下方参数。',
    ),
    t(
      'Adoption starts with a read-only scan. --apply writes the truth map and .rgignore. Archiving with --tidy requires explicit approval.',
      '接管默认只读。--apply 写入真源索引和 .rgignore。只有明确同意后才用 --tidy 归档文件。',
    ),
  ]
  return (
    <section id="start" className="dark">
      <div className="wrap block-section">
        <p className="kicker">{t('04 / Installation', '04 / 安装')}</p>
        <div className="start">
          <div>
            <h2>{t('Quick start', '快速上手')}</h2>
            <p>
              {t(
                'Keep one research harness in charge of .cns/ and the run ledger. Check existing skills for overlapping responsibilities first.',
                '先盘点已有技能，让一套科研管理工具负责 .cns/ 和实验记录，避免重复管理。',
              )}
            </p>
            <p>
              {t(
                'All four skills are in beta. Pin a commit or tag for stable use.',
                '四套技能均在 Beta 阶段。需要稳定复现时，请固定提交或标签。',
              )}
            </p>
          </div>
          <div>
            <div className="variants">
              {[
                t('Ask your agent', '一句话安装'),
                t('Terminal', '命令行'),
                t('Existing project', '接管老项目'),
              ].map((x, i) => (
                <button key={i} aria-pressed={i === tab} onClick={() => set(i)}>
                  {x}
                </button>
              ))}
            </div>
            <p>{notes[tab]}</p>
            <CopyBox t={t} value={commands[tab]} />
            <details>
              <summary>{t('Installer options', '安装参数')}</summary>
              <p>
                --target · codex / claude / antigravity / cursor / agents
                <br />
                --skill · research / figure / writing / evolve / all
              </p>
              {['--target codex', '--skill figure', '--workspace /path/to/repo', '--uninstall'].map(
                (flag) => (
                  <CopyBox key={flag} t={t} value={'python3 install.py ' + flag} />
                ),
              )}
            </details>
            <details>
              <summary>{t('Requirements', '运行环境')}</summary>
              <p>
                {t(
                  'Python 3.9+ is sufficient for Research, Writing and Evolve. Figure also needs the following packages.',
                  '科研、写作和维护只需 Python 3.9+ 标准库。制图还需安装以下依赖。',
                )}
              </p>
              <CopyBox value="pip install matplotlib numpy pillow" t={t} />
              <p>
                {t(
                  'Mode 1 vector export uses headless Chromium, Chrome or Edge. Add pymupdf for PDF audits, python-pptx for slides and LibreOffice for slide comparison.',
                  'Mode 1 矢量导出使用无头 Chromium、Chrome 或 Edge。PDF 审计需要 pymupdf，幻灯片生成需要 python-pptx，自动比对需要 LibreOffice。',
                )}
              </p>
            </details>
          </div>
        </div>
      </div>
    </section>
  )
}
function Footer({ t }: { t: Translate }) {
  return (
    <footer id="support" className="wrap block-section">
      <p className="kicker">{t('05 / Support', '05 / 支持项目')}</p>
      <h2>{t('Partners & support', '赞助与支持')}</h2>
      <div className="support-grid">
        <div>
          <h3>{t('Sponsor partner', '赞助伙伴')}</h3>
          <a href="https://xqai.top" target="_blank" rel="noreferrer">
            <img loading="lazy" src="./xqai-banner.svg" width="350" height="112" alt="XQAI" />
          </a>
          <p>
            {t(
              'See XQAI for current service terms and availability.',
              '服务条款和可用性以 XQAI 官网为准。',
            )}
          </p>
        </div>
        <div>
          <h3>{t('Sponsor an open slot', '赞助席位 · 虚位以待')}</h3>
          <p>
            {t(
              'Compute, API credits and maintenance funding help keep both projects available to researchers.',
              '欢迎提供算力、API 额度或维护经费，帮助维护科研技能与姊妹图库。',
            )}
          </p>
          <External href={papers + 'support.html'}>{t('Sponsorship page', '赞助页面')}</External>
        </div>
        <div>
          <h3>{t('Support the author', '支持作者')}</h3>
          <p>
            {t(
              'If CNS Skills helped your research, open the repository and click Star to help other researchers find it.',
              '如果 CNS Skills 帮到了你的研究，欢迎到 GitHub 仓库右上角点一下 Star，让更多同行发现它。',
            )}
          </p>
          <External href={repo}>
            <Star size={16} aria-hidden="true" />
            {t('Star CNS Skills on GitHub', '去 GitHub 点 Star')}
          </External>
          <details>
            <summary>{t('WeChat Pay', '微信收款码')}</summary>
            <a href="./wechat-pay.jpg" target="_blank" rel="noreferrer">
              <img
                src="./wechat-pay.jpg"
                alt={t('WeChat Pay QR code', '微信收款码')}
                loading="lazy"
                width="210"
                height="280"
              />
            </a>
          </details>
        </div>
      </div>
      <div className="license">
        <External href={repo + '/blob/main/LICENSE'}>MIT License</External>
        <p>
          {t(
            'Open source under the MIT License for personal, academic, and commercial use. Bundled Nimbus Sans fonts keep their AGPL-3.0 license with the Font Embedding Exception.',
            '采用 MIT 开源协议，可免费用于个人学习、学术研究、教学与商业场景。内置 Nimbus Sans 字体遵循 AGPL-3.0 及字体嵌入例外条款。',
          )}
        </p>
      </div>
      <div className="bottom">
        <a href="./logo.png" title={t('Project logo', '项目标志')}>
          CNS Skills
        </a>
        <External href={t('./banner_en.png', './banner_zh.png')}>
          {t('Project banner', '项目横幅')}
        </External>
        <External href={repo + '/blob/main/THIRD_PARTY.md'}>{t('Font notices', '字体许可')}</External>
        <a href="#home">
          {t('Back to top', '回到顶部')}
          <ArrowUp size={16} />
        </a>
      </div>
    </footer>
  )
}
function initial() {
  let lang = new URLSearchParams(location.search).get('lang')
  try {
    lang ||= localStorage.getItem('cns-language')
  } catch {
    /* Storage may be disabled. */
  }
  return lang ? lang === 'zh' : navigator.language.startsWith('zh')
}
function App() {
  const [zh, lang] = useState(initial),
    [menu, toggle] = useState(false),
    [active, select] = useState(1)
  const [view, show] = useState<View | null>(null)
  const open: Open = (list, s, i) => show({ list, s, i })
  const t: Translate = (en, cn) => (zh ? cn : en)
  const root = useRef<HTMLDivElement>(null)
  const nav = [
    ['philosophy', t('Philosophy', '理念')],
    ['skills', t('Skills', '技能')],
    ['gallery', t('Figure gallery', '实测图廊')],
    ['start', t('Quick start', '快速上手')],
    ['support', t('Support', '支持')],
  ]
  useLayoutEffect(() => {
    document.documentElement.lang = t('en', 'zh-CN')
    document.title =
      'CNS Skills · ' + t('Trust the model. Guard only what breaks.', '把上限留给 AI，只把下限锁死。')
    document
      .querySelector('meta[property="og:image"]')
      ?.setAttribute('content', new URL(t('./banner_en.png', './banner_zh.png'), document.baseURI).href)
    try {
      localStorage.setItem('cns-language', t('en', 'zh'))
    } catch {
      /* URL still preserves the language. */
    }
    ScrollTrigger.refresh()
  }, [zh])
  useEffect(() => {
    const el = document.getElementById(location.hash.slice(1))
    if (el) el.scrollIntoView({ behavior: 'instant' })
    const resize = new ResizeObserver(() => ScrollTrigger.refresh())
    resize.observe(root.current!)
    return () => resize.disconnect()
  }, [])
  useGSAP(
    () => {
      const mm = gsap.matchMedia()
      mm.add(
        '(prefers-reduced-motion: no-preference)',
        () => {
          gsap.from('.knot img', { rotation: -4, duration: 1.1, ease: 'power3.out' })
          gsap.from('.flow svg', {
            y: 18,
            opacity: 0.64,
            duration: 0.6,
            ease: 'power3.out',
            scrollTrigger: { trigger: '.flow', start: 'top 85%', once: true },
          })
        },
        root,
      )
      return () => mm.revert()
    },
    { scope: root },
  )
  function change(next: boolean) {
    const url = new URL(location.href)
    url.searchParams.set('lang', next ? 'zh' : 'en')
    history.replaceState(null, '', url)
    lang(next)
  }
  return (
    <div
      ref={root}
      id="home"
      onKeyDown={(e) => {
        if (e.key === 'Escape') toggle(false)
      }}
    >
      <header>
        <div className="wrap bar">
          <a href="#home" className="brand" onClick={() => toggle(false)}>
            <img width="42" height="42" src="./mark.webp" alt="" />
            CNS Skills
          </a>
          <nav className={menu ? 'visible' : ''} id="nav">
            {nav.map(([id, label]) => (
              <a key={id} href={'#' + id} onClick={() => toggle(false)}>
                {label}
              </a>
            ))}
            <a
              href={papers}
              target="_blank"
              rel="noreferrer"
              title="CNS Paper Figure Gallery"
              className="sister"
              onClick={() => toggle(false)}
            >
              {t('CNS Gallery', 'CNS 画廊')}
              <ArrowUpRight size={14} />
            </a>
          </nav>
          <div className="lang">
            <button aria-pressed={!zh} aria-label="English" onClick={() => change(false)}>
              EN
            </button>
            <span>/</span>
            <button aria-label="简体中文" aria-pressed={zh} onClick={() => change(true)}>
              中文
            </button>
          </div>
          <a
            className="git"
            href={repo}
            target="_blank"
            rel="noreferrer"
            aria-label={t('Star CNS Skills on GitHub', '去 GitHub 给 CNS Skills 点 Star')}
            title={t('Star CNS Skills on GitHub', '去 GitHub 给 CNS Skills 点 Star')}
          >
            <Star size={17} aria-hidden="true" />
            <span>{t('Star on GitHub', '去 GitHub 点 Star')}</span>
            <span className="short-star" aria-hidden="true">
              Star
            </span>
            <ArrowUpRight size={15} aria-hidden="true" />
          </a>
          <button
            aria-controls="nav"
            aria-expanded={menu}
            aria-label={t('Menu', '菜单')}
            className="menu"
            onClick={() => toggle(!menu)}
          >
            {menu ? <X /> : <Menu />}
          </button>
        </div>
      </header>
      <main onClick={() => toggle(false)}>
        <section className="hero wrap">
          <div className="hero-text">
            <div className="eyebrow">
              <i />
              {t('Scientific research skills', '科研智能体技能')}
              <span>/</span> Beta
            </div>
            <h1>
              {t('Trust the model.', '把上限留给 AI，')}
              {zh ? null : ' '}
              <br />
              <em>{t('Guard only what breaks.', '只把下限锁死。')}</em>
            </h1>
            <p>
              {t(
                'Four minimal skills for AI agents to run experiments, draw publication figures and write scientific papers.',
                '四套极简科研技能，让 AI 智能体帮你推进实验、绘制投稿级图表、撰写科学论文。',
              )}
            </p>
            <div className="actions">
              <a className="solid" href="#skills">
                {t('Explore skills', '探索四套技能')}
                <ArrowDown size={17} />
              </a>
              <a className="link" href="#gallery">
                {t('Figure gallery', '实测图廊')} <sup>26</sup>
                <ArrowRight size={17} />
              </a>
            </div>
            <div className="quick">
              <div>{t('Paste into your agent', '复制给你的智能体')}</div>
              <CopyBox t={t} value={install(t)} />
            </div>
          </div>
          <Knot t={t} select={select} />
        </section>
        <Selected t={t} open={open} />
        <Philosophy t={t} />
        <Guide t={t} active={active} select={select} />
        <Gallery t={t} open={open} />
        <Start t={t} />
      </main>
      <Footer t={t} />
      {view && <Viewer view={view} t={t} open={open} close={() => show(null)} />}
    </div>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
