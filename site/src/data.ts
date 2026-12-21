import archive from '../.generated/archive.json'
export type Translate = (en: string, zh: string) => string
export const repo = 'https://github.com/daydayup-xq/cns-skills'
export const papers = 'https://daydayup-xq.github.io/cns-paper-figure-gallery/'
export const install = (t: Translate) =>
  t(
    'Install the CNS Skills from ' +
      repo +
      ' on this machine, run its self-check, and tell me which skills are available.',
    '把 ' + repo + ' 里的 CNS Skills 安装到这台机器上，跑一遍自检，然后告诉我哪些技能可用。',
  )
export const models = ['claude-opus-5-5-high', 'gpt-6.3-astra', 'gemini-4-neon-high', 'gemini-helium-high']
export const venues = ['Nature', 'Science', 'Cell', 'NeurIPS · ICLR']
const widths = [183, 180, 174, 170]
type Citation = { title: string; ref: string; url: string; fig: number }
const arxiv = (title: string, id: string, venue: string, fig: number): Citation => ({
  title,
  ref: [venue, 'arXiv:' + id].filter(Boolean).join(' · '),
  url: 'https://arxiv.org/abs/' + id,
  fig,
})
const cites: Record<string, Citation> = {
  1: arxiv(
    'Gated Attention for Large Language Models: Non-linearity, Sparsity, and Attention-Sink-Free',
    '2505.06708',
    'NeurIPS 2025 Best Paper',
    1,
  ),
  2: arxiv('Diffusion Language Models Know the Answer Before Decoding', '2508.19982', 'ICLR 2026 Oral', 3),
  3: arxiv(
    'Q-RAG: Long Context Multi-Step Retrieval via Value-Based Embedder Training',
    '2511.07328',
    'ICLR 2026 Oral',
    1,
  ),
  4: arxiv('Spatially-Grounded Long Video Generation with Self Geometry Forcing', '2612.21014', '', 2),
  5: {
    title: 'Bridge RNAs direct programmable recombination of target and donor DNA',
    ref: 'Nature (2024) · 10.1038/s41586-024-07552-4 · CC BY',
    url: 'https://doi.org/10.1038/s41586-024-07552-4',
    fig: 1,
  },
}
type Id = keyof typeof archive.files
const paletteMap: Record<string, string[]> = archive.colors
function entry(id: Id, en: string, zh: string, model: number, venue: number, palette = '') {
  const mode = id.startsWith('R') ? 2 : 1
  return {
    id,
    en,
    zh,
    model,
    venue,
    mode,
    palette,
    colors: paletteMap[palette] || [],
    label: mode === 1 ? id.padStart(2, '0') : id,
    width: ['1', '2', '4'].includes(id) ? null : widths[venue],
    journal:
      venue !== 3
        ? venues[venue]
        : id === '1'
          ? 'NeurIPS'
          : id === '4'
            ? 'CVPR / ICLR'
            : id === '9'
              ? 'NeurIPS / ICML'
              : 'ICLR',
    citation: cites[id],
    files: archive.files[id],
    prompt: archive.prompts[id],
  }
}
export const cases = [
  entry('1', 'Gated attention in LLMs', '大语言模型的门控注意力', 2, 3),
  entry('2', 'Prophet · Diffusion decoding', 'Prophet 扩散解码', 2, 3),
  entry('3', 'Q-RAG · Multi-step retrieval', 'Q-RAG 多步检索', 2, 3),
  entry('4', 'Self Geometry Forcing', '空间一致的长视频生成', 2, 3),
  entry('5', 'Bridge RNA recombination', '桥接 RNA 重组机制', 3, 0),
  entry('6', 'Deep-ocean carbon pump', '深海生物碳泵', 2, 1),
  entry('7', 'Magic-angle bilayer graphene', '魔角双层石墨烯', 2, 0),
  entry('8', 'The gut–brain axis', '肠脑轴与神经炎症', 2, 2),
  entry('9', 'LSR-Search · Sparse routing', 'LSR-Search 稀疏路由', 2, 3),
  entry('10', 'Earth tipping cascade', '地球气候临界点级联', 3, 1, 'boreal_canopy'),
  entry('11', 'Gut–liver–brain vagal axis', '肠肝脑迷走神经轴', 3, 0),
  entry('12', 'Cu–Ag electrocatalysis', '铜银串联电催化', 3, 0),
  entry('13', 'Cryogenic quantum interconnect', '低温量子互联', 0, 0, 'cryo_slate_copper_teal'),
  entry('14', 'Artificial leaf reactor', '仿生叶片水凝胶反应器', 1, 1, 'chlorophyll_solar'),
  entry('R1', 'GeoDiff-3D · Crystal transfer', 'GeoDiff-3D 晶体跨家族迁移', 3, 0, 'sapphire_amber'),
  entry('R2', 'Anti-PD-1 response & survival', '抗 PD-1 应答与生存分析', 3, 2, 'moss_star_islet'),
  entry('R3', 'Ocean warming by basin', '多海盆增暖与深度异常', 3, 1, 'cobalt_flame'),
  entry('R4', 'SR-SSM · One palette, two figures', 'SR-SSM 跨图色板连续性', 3, 3, 'coral_slate'),
  entry('R5', 'Single-cell atlas', '单细胞图谱与点图', 0, 0, 'phylogeny_jewel'),
  entry('R6', 'Solid-state batteries', '固态电池电化学', 1, 1, 'harbor_olive'),
  entry('R7', 'Scaling laws & ablations', '缩放律、帕累托前沿与消融', 2, 3, 'okabe_ito_cns'),
  entry('R8', 'Neural dynamics & decoding', '神经动力学与跨时解码', 0, 2, 'dusk_plum_peach'),
  entry('R9', 'Protein DMS & enzyme kinetics', '蛋白质 DMS 与酶动力学', 1, 0, 'abyssal_teal'),
  entry('R10', 'Spatial proteomics', '空间蛋白组与多组学', 2, 2, 'cobalt_flame'),
  entry('R11', 'Quantum phase diagram', '量子相图与隧道谱', 1, 1, 'iris_rose'),
  entry('R12', 'Microbiome meta-analysis', '多队列微生物组 Meta 分析', 2, 0, 'twilight_terracotta'),
]
export type Study = (typeof cases)[number]
export const skills = (t: Translate) => [
  {
    name: 'Research',
    zh: '科研实验',
    version: '1.1.0',
    headline: t('Find the run behind a result.', '找到结果对应的那次实验。'),
    body: t(
      'Index the scripts and outputs you trust in .cns/TRUTH_MAP.json. A launch snapshot preserves the code behind each run. Compare runs within the same study, dataset, tier and evaluation hash.',
      '用 .cns/TRUTH_MAP.json 索引可信脚本和结果。每次启动实验都保存代码快照，按子课题、数据集、层级与评测哈希分组比较。',
    ),
    extra: t(
      'A new success criterion can start a separate track. A joint test can cite two parent hypotheses.',
      '新问题有独立的成功标准时，可以另开子课题。联合实验可以同时记录两个父假设。',
    ),
    prompt: t(
      'Use $cns-research-skill to inspect our lineage, diagnose baseline bottlenecks and propose three hypotheses, including a wildcard.',
      '用 $cns-research-skill 检查实验谱系，诊断基线瓶颈，提出三个假设，其中一个挑战基本假设。',
    ),
  },
  {
    name: 'Figure',
    zh: '科学制图',
    version: '2.5.0',
    headline: t('Keep one palette across the paper.', '让整篇论文沿用同一套配色。'),
    body: t(
      'Mode 1 builds conceptual figures in HTML and SVG, checks the print PDF and packages vector artwork for PowerPoint. Mode 2 reads Source_Data/ and plots results in Matplotlib at the journal’s physical column width.',
      'Mode 1 用 HTML 和 SVG 绘制概念主图，检查印刷 PDF，并将矢量图封装进 PowerPoint。Mode 2 读取 Source_Data/，用 Matplotlib 按期刊物理栏宽绘制结果图。',
    ),
    extra: t(
      'Both modes share palette.json. Each figure leaves four sections of notes in FigX/README.md for the writer.',
      '两种模式共用 palette.json。每张图都为写作者留下四段式的 FigX/README.md 说明。',
    ),
    prompt: t(
      'Use $cns-figure-skill to build Nature Fig. 2 from analysis/results.csv.',
      '用 $cns-figure-skill 根据 analysis/results.csv 画一张 Nature 风格的 Fig. 2。',
    ),
  },
  {
    name: 'Writing',
    zh: '论文写作',
    version: '2.3.0',
    headline: t('Trace each claim back to a figure.', '让每项论断都能追溯到图表。'),
    body: t(
      'Study recent papers from the target journal, agree on a single manuscript blueprint and draft from figure notes. Check numbers and citations as sections change.',
      '先看目标期刊近期论文的写法，确定一份持续更新的论文蓝图，再根据图表说明起草。每次改稿都核查数字与引用。',
    ),
    extra: t(
      'An independent review reads for clarity and editorial rigor without the drafting conversation.',
      '独立盲审不读取起草时的对话，从表述清晰度和期刊编辑的角度检查稿件。',
    ),
    prompt: t(
      'Use $cns-writing-skill on ./figures_final targeting Nature. Agree on a blueprint first, then draft Results.',
      '用 $cns-writing-skill 读取 ./figures_final 里的图表说明，按 Nature 风格先定蓝图再写 Results。',
    ),
  },
  {
    name: 'Evolve',
    zh: '技能维护',
    version: '1.1.0',
    headline: t('Retire rules that no longer help.', '删掉不再起作用的规则。'),
    body: t(
      'Audit installed skills. Try deleting a rule before merging, moving or adding one. New rules face a 14-day shadow trial against real work.',
      '体检已安装的技能。先尝试删除，再考虑合并、移动或新增。新规则要经过 14 天的真实使用影子试验。',
    ),
    extra: t(
      'Keep one-off preferences local. Review a scrubbed issue draft before anything is submitted upstream.',
      '单次偏好留在本地。通用问题先生成脱敏的 Issue 草稿，经人工确认后才提交上游。',
    ),
    prompt: t(
      'Use $cns-evolve-skill to audit our installed skills and identify redundant rules.',
      '用 $cns-evolve-skill 体检本地已安装的技能，找出冗余规则。',
    ),
  },
]
