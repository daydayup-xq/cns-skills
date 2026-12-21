import type { Translate } from './data'
export function Knot({ t, select }: { t: Translate; select: (n: number) => void }) {
  return (
    <figure
      className="knot"
      aria-label={t('Skill index, illustrated as a trefoil knot', '以三叶结为插图的技能索引')}
    >
      <svg viewBox="0 0 620 520" aria-hidden="true">
        <g fill="none" stroke="#71948f" strokeWidth=".75">
          <circle cx="310" cy="260" r="241" strokeDasharray="2 5" />
          <circle cx="310" cy="260" r="197" opacity=".54" />
          <path d="M12 260H608M310 1V519" strokeDasharray="3 5" opacity=".8" />
          <ellipse
            cx="310"
            cy="260"
            rx="302"
            ry="124"
            transform="rotate(-26 310 260)"
            stroke="#be8829"
            strokeWidth="1.25"
          />
          {Array.from({ length: 72 }, (_, i) => (
            <path
              key={i}
              transform={'rotate(' + i * 5 + ' 310 260)'}
              d={i % 3 ? 'M310 18v4' : 'M310 14v11'}
            />
          ))}
          {[20, 600].flatMap((x) =>
            [19, 501].map((y) => <path key={x + '-' + y} d={'M' + (x - 6) + ' ' + y + 'h12m-6 -6v12'} />),
          )}
        </g>
      </svg>
      <img
        src="./knot-960.webp"
        srcSet="./knot-480.webp 480w, ./knot-960.webp 960w, ./knot-1600.webp 1600w"
        sizes="(max-width: 760px) 84vw, 45vw"
        width="620"
        height="520"
        alt=""
        fetchPriority="high"
      />
      <svg viewBox="0 0 620 520" aria-hidden="true">
        <g transform="rotate(-26 310 260)">
          <path d="M8 260a302 124 0 0 0 604 0" fill="none" stroke="#d79a28" strokeWidth="1.8" />
          <circle cx="310" cy="384" r="5.5" fill="#d79a28" />
        </g>
        {['M177 152 104 87H21', 'M391 129 469 87H599', 'M486 351 540 444H599', 'M172 394 112 451H21'].map(
          (d, i) => (
            <g key={d} className={'leader l' + i}>
              <path d={d} stroke="#527471" strokeWidth="1" fill="none" />
              <circle
                cx={[177, 391, 486, 172][i]}
                cy={[152, 129, 351, 394][i]}
                r="5.2"
                fill="#d69626"
                stroke="#faf8f1"
                strokeWidth="2"
              />
            </g>
          ),
        )}
      </svg>
      {[
        t('Research', '科研实验'),
        t('Figure', '科学制图'),
        t('Writing', '论文写作'),
        t('Evolve', '技能维护'),
      ].map((name, i) => (
        <a href="#skills" key={i} className={'pin p' + i} onClick={() => select(i)}>
          <sup>0{i + 1}</sup>
          {name}
        </a>
      ))}
    </figure>
  )
}
