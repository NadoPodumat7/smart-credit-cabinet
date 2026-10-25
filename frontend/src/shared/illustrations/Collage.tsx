import { useId, type ReactNode } from 'react'

/*
 * Иллюстрации в стиле редакционного коллажа: бумажные вырезки с рваным краем, газетный растр,
 * красные формы и плакатный шрифт. Всё — SVG в коде: без картинок и внешних файлов.
 * Сцены декоративные: aria-hidden, без data-testid и без бесконечных анимаций.
 */

export type CollageScene =
  | 'growth'
  | 'document'
  | 'question'
  | 'signature'
  | 'pause'
  | 'empty'
  | 'target'
  | 'boardroom'
  | 'desk'

const INK = '#171615'
const RED = '#ef3124'
const PAPER = '#f4ede1'
const PAPER_DARK = '#e3d8c6'
const SKIN = '#d9c7ad'
const SUIT_2 = '#3b3631'

// Офисные сцены шире остальных
const VIEWBOX: Partial<Record<CollageScene, string>> = { boardroom: '0 0 640 400' }

/** Общие фильтры и растр одной сцены; id уникальны, чтобы сцены не конфликтовали на странице */
function Defs({ id }: { id: string }) {
  return (
    <defs>
      {/* Рваный край бумаги: шум сдвигает контур на пару пикселей */}
      <filter id={`${id}-torn`} x="-5%" y="-5%" width="110%" height="110%">
        <feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="2" seed="7" />
        <feDisplacementMap in="SourceGraphic" scale="5" />
      </filter>
      {/* Неровная заливка краски: пятна и зерно на красном и чёрном */}
      <filter id={`${id}-ink`} x="0" y="0" width="100%" height="100%">
        <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3" result="noise" />
        <feColorMatrix in="noise" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.1 1.55" result="spots" />
        <feComposite in="SourceGraphic" in2="spots" operator="in" />
      </filter>
      <pattern id={`${id}-dots`} width="6" height="6" patternUnits="userSpaceOnUse">
        <circle cx="3" cy="3" r="1.55" fill={INK} />
      </pattern>
      <pattern id={`${id}-dots-fine`} width="4" height="4" patternUnits="userSpaceOnUse">
        <circle cx="2" cy="2" r="0.9" fill={INK} />
      </pattern>
    </defs>
  )
}

/** Газетные строки: серые полосы разной длины */
function Lines({ x, y, w, rows, gap = 7, color = INK, opacity = 0.35 }: { x: number; y: number; w: number; rows: number; gap?: number; color?: string; opacity?: number }) {
  const widths = [1, 0.92, 0.97, 0.8, 0.95, 0.6, 0.9, 0.85, 0.7, 0.98]
  return (
    <g opacity={opacity}>
      {Array.from({ length: rows }, (_, i) => (
        <rect key={i} x={x} y={y + i * gap} width={w * widths[i % widths.length]} height={2.2} fill={color} />
      ))}
    </g>
  )
}

/** Круглая печать с текстом по кругу */
function Stamp({ id, cx, cy, r, text, rotate = -14, color = RED }: { id: string; cx: number; cy: number; r: number; text: string; rotate?: number; color?: string }) {
  const path = `${id}-stamp-${cx}-${cy}`
  return (
    <g transform={`rotate(${rotate} ${cx} ${cy})`} filter={`url(#${id}-ink)`}>
      <circle cx={cx} cy={cy} r={r} fill="none" stroke={color} strokeWidth={4.5} />
      <circle cx={cx} cy={cy} r={r - 7} fill="none" stroke={color} strokeWidth={1.4} />
      <path id={path} d={`M ${cx - r + 15} ${cy} a ${r - 15} ${r - 15} 0 0 1 ${2 * (r - 15)} 0`} fill="none" />
      <text fill={color} fontFamily="Oswald, 'Arial Narrow', sans-serif" fontSize={r * 0.34} fontWeight={700} letterSpacing={1.5}>
        <textPath href={`#${path}`} startOffset="50%" textAnchor="middle">
          {text}
        </textPath>
      </text>
      <path d={`M ${cx - r * 0.35} ${cy + 2} l ${r * 0.22} ${r * 0.22} l ${r * 0.46} -${r * 0.46}`} fill="none" stroke={color} strokeWidth={4} strokeLinecap="square" />
    </g>
  )
}

/** Лист бумаги с рваным краем и газетным текстом */
function Sheet({ id, x, y, w, h, rotate = 0, rows = 8, children }: { id: string; x: number; y: number; w: number; h: number; rotate?: number; rows?: number; children?: ReactNode }) {
  return (
    <g transform={`rotate(${rotate} ${x + w / 2} ${y + h / 2})`}>
      <rect x={x + 4} y={y + 5} width={w} height={h} fill={INK} opacity={0.18} filter={`url(#${id}-torn)`} />
      <rect x={x} y={y} width={w} height={h} fill={PAPER} filter={`url(#${id}-torn)`} />
      <Lines x={x + 14} y={y + 18} w={w - 28} rows={rows} gap={Math.max(7, (h - 40) / rows)} />
      {children}
    </g>
  )
}

/** Жирная стрелка — вырезка из чёрной или красной бумаги */
function Arrow({ id, d, color }: { id: string; d: string; color: string }) {
  return (
    <g filter={`url(#${id}-torn)`}>
      <path d={d} fill={color} />
    </g>
  )
}

/** Человек в костюме, как вырезка из чёрно-белого журнального фото: лицо в растре, галстук красный.
 * (x, y) — макушка, s — масштаб (рост около 100 при s = 1) */
function Person({ id, x, y, s = 1, back = false, suit = INK, tie = RED }: { id: string; x: number; y: number; s?: number; back?: boolean; suit?: string; tie?: string }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <path d="M-44 104 C-44 64 -31 51 -15 47 L15 47 C31 51 44 64 44 104 Z" fill={suit} />
      {back ? (
        <>
          <rect x={-7} y={33} width={14} height={15} fill={SKIN} />
          <path d="M-9 46 h18 l-3 5 h-12 z" fill={PAPER} />
          <ellipse cx={0} cy={20} rx={13.5} ry={16} fill={INK} />
        </>
      ) : (
        <>
          <path d="M-12 47 L0 74 L12 47 Z" fill={PAPER} />
          <path d="M-3.5 50 h7 l2.5 20 l-6 9 l-6 -9 z" fill={tie} />
          <path d="M-15 47 L-4 80 M15 47 L4 80" stroke={PAPER} strokeOpacity={0.25} strokeWidth={1.5} />
          <rect x={-6} y={33} width={12} height={15} fill={SKIN} />
          <ellipse cx={0} cy={20} rx={13} ry={16} fill={SKIN} />
          <ellipse cx={0} cy={20} rx={13} ry={16} fill={`url(#${id}-dots-fine)`} opacity={0.45} />
          <path d="M-13.5 19 C-15 1 15 1 13.5 19 C11 9 -11 9 -13.5 19 Z" fill={INK} />
        </>
      )}
    </g>
  )
}

/** Панорама небоскрёбов в окне: дальние дома светлее, у ближних — сетка окон */
function Skyline({ id, x, y, w, h }: { id: string; x: number; y: number; w: number; h: number }) {
  const far = [0.08, 0.17, 0.3, 0.44, 0.58, 0.71, 0.86]
  const near = [
    [0.02, 0.45, 0.1], [0.14, 0.2, 0.08], [0.24, 0.55, 0.11], [0.38, 0.1, 0.09],
    [0.5, 0.35, 0.12], [0.64, 0.05, 0.1], [0.77, 0.4, 0.09], [0.88, 0.25, 0.1],
  ]
  return (
    <g>
      <rect x={x} y={y} width={w} height={h} fill="#efe5d3" />
      {far.map((fx, i) => (
        <rect key={i} x={x + fx * w} y={y + h * (0.25 + (i % 3) * 0.08)} width={w * 0.07} height={h} fill="#ddd0ba" />
      ))}
      {near.map(([fx, fy, fw], i) => (
        <g key={i}>
          <rect x={x + fx * w} y={y + fy * h} width={fw * w} height={h} fill="#c9b89c" />
          <rect x={x + fx * w} y={y + fy * h} width={fw * w} height={h} fill={`url(#${id}-dots-fine)`} opacity={0.35} />
        </g>
      ))}
      <rect x={x} y={y + h * 0.82} width={w} height={h * 0.18} fill="#e8dcc8" opacity={0.7} />
    </g>
  )
}

function Scene({ scene, id, stamp }: { scene: CollageScene; id: string; stamp: string }) {
  switch (scene) {
    // Рост: стрелка вверх сквозь растровый круг и газету — одобрение и выдача
    case 'growth':
      return (
        <>
          <circle cx={205} cy={128} r={92} fill={`url(#${id}-dots)`} opacity={0.75} />
          <rect x={46} y={52} width={150} height={170} fill={RED} filter={`url(#${id}-ink)`} />
          <Sheet id={id} x={150} y={150} w={140} h={92} rotate={6} rows={7} />
          <Arrow id={id} color={INK} d="M70 238 L170 120 L148 106 L236 54 L222 156 L201 139 L104 262 Z" />
          <circle cx={268} cy={66} r={13} fill={RED} />
        </>
      )
    // Документ с печатью — предложение банка
    case 'document':
      return (
        <>
          <rect x={196} y={34} width={100} height={100} fill={RED} filter={`url(#${id}-ink)`} />
          <circle cx={88} cy={196} r={58} fill={`url(#${id}-dots)`} opacity={0.6} />
          <Sheet id={id} x={78} y={44} w={150} h={196} rotate={-5} rows={14}>
            <rect x={92} y={60} width={70} height={8} fill={INK} />
          </Sheet>
          <Stamp id={id} cx={212} cy={184} r={50} text={stamp} />
        </>
      )
    // Вопрос банка: лист со скрепкой и большой красный вопросительный знак
    case 'question':
      return (
        <>
          <circle cx={226} cy={110} r={78} fill={RED} filter={`url(#${id}-ink)`} />
          <Sheet id={id} x={60} y={60} w={140} h={176} rotate={4} rows={12} />
          <path d="M120 52 v-18 a12 12 0 0 1 24 0 v52 a8 8 0 0 1 -16 0 v-40" fill="none" stroke={INK} strokeWidth={4} />
          <text x={226} y={150} textAnchor="middle" fontFamily="Oswald, 'Arial Narrow', sans-serif" fontWeight={700} fontSize={130} fill={PAPER}>
            ?
          </text>
        </>
      )
    // Подпись: перо над строкой договора
    case 'signature':
      return (
        <>
          <rect x={40} y={40} width={240} height={150} fill={`url(#${id}-dots-fine)`} opacity={0.5} />
          <Sheet id={id} x={60} y={70} w={210} h={150} rotate={-3} rows={9}>
            <path d="M92 196 c18 -24 30 -8 40 -18 s16 -22 30 -6 s22 10 40 -6" fill="none" stroke={RED} strokeWidth={3} strokeLinecap="round" />
            <rect x={84} y={204} width={150} height={1.6} fill={INK} />
          </Sheet>
          <g transform="rotate(38 236 106)" filter={`url(#${id}-torn)`}>
            <rect x={226} y={10} width={22} height={150} fill={INK} />
            <path d="M226 160 h22 l-11 34 z" fill={RED} />
          </g>
        </>
      )
    // Пауза: спокойная сцена отказа — закрытая папка и календарь «вернуться позже», без драмы
    case 'pause':
      return (
        <>
          <rect x={160} y={46} width={120} height={120} fill={`url(#${id}-dots)`} opacity={0.55} />
          <g filter={`url(#${id}-torn)`}>
            <path d="M54 102 h70 l14 -16 h96 v150 h-180 z" fill={INK} />
          </g>
          <Sheet id={id} x={80} y={60} w={120} h={70} rotate={-8} rows={4} />
          <rect x={190} y={150} width={88} height={84} fill={PAPER} filter={`url(#${id}-torn)`} />
          <rect x={190} y={150} width={88} height={20} fill={RED} />
          <text x={234} y={218} textAnchor="middle" fontFamily="Oswald, 'Arial Narrow', sans-serif" fontWeight={700} fontSize={42} fill={INK}>
            90
          </text>
        </>
      )
    // Пусто: стопка чистых листов и красный квадрат — начало пути
    case 'empty':
      return (
        <>
          <rect x={176} y={44} width={96} height={96} fill={RED} filter={`url(#${id}-ink)`} />
          <Sheet id={id} x={84} y={96} w={150} h={120} rotate={8} rows={0} />
          <Sheet id={id} x={74} y={84} w={150} h={120} rotate={-4} rows={6} />
          <circle cx={84} cy={70} r={30} fill={`url(#${id}-dots)`} opacity={0.7} />
        </>
      )
    // Переговорная: длинный красный стол, во главе — председатель, за окнами город
    case 'boardroom':
      return (
        <>
          <rect x={0} y={0} width={640} height={400} fill={PAPER} />
          <Skyline id={id} x={40} y={18} w={560} h={250} />
          {[40, 226, 413, 592].map((mx) => (
            <rect key={mx} x={mx} y={18} width={8} height={250} fill={INK} />
          ))}
          <rect x={40} y={14} width={560} height={8} fill={INK} />
          <Person id={id} x={320} y={150} s={0.95} />
          <path d="M262 246 L378 246 L560 400 L80 400 Z" fill={RED} filter={`url(#${id}-ink)`} />
          <path d="M262 246 L378 246" stroke={INK} strokeWidth={3} />
          <rect x={300} y={300} width={46} height={30} fill={PAPER} transform="rotate(-8 323 315)" />
          <rect x={255} y={350} width={52} height={34} fill={PAPER} transform="rotate(6 281 367)" />
          <rect x={360} y={340} width={50} height={32} fill={PAPER_DARK} transform="rotate(-4 385 356)" />
          <circle cx={290} cy={272} r={7} fill={PAPER} opacity={0.8} />
          <circle cx={352} cy={276} r={7} fill={PAPER} opacity={0.8} />
          <Person id={id} x={198} y={208} s={1.05} back suit={SUIT_2} />
          <Person id={id} x={140} y={262} s={1.35} back />
          <Person id={id} x={66} y={322} s={1.7} back suit={SUIT_2} />
          <Person id={id} x={442} y={208} s={1.05} back />
          <Person id={id} x={500} y={262} s={1.35} back suit={SUIT_2} />
          <Person id={id} x={574} y={322} s={1.7} back />
        </>
      )
    // Специалист за столом: телефон у уха, стопки бумаг, за окном город — заявку изучает человек
    case 'desk':
      return (
        <>
          <Skyline id={id} x={28} y={18} w={264} h={170} />
          <rect x={156} y={18} width={7} height={170} fill={INK} />
          <rect x={24} y={14} width={272} height={6} fill={INK} />
          <Person id={id} x={196} y={78} s={1.05} />
          {/* рука с трубкой */}
          <path d="M232 152 C250 128 238 108 218 104" fill="none" stroke={SUIT_2} strokeWidth={13} strokeLinecap="round" />
          <rect x={206} y={84} width={9} height={32} rx={4} fill={INK} transform="rotate(-10 210 100)" />
          <circle cx={216} cy={103} r={6} fill={SKIN} />
          <path d="M212 116 C224 150 150 150 120 186" fill="none" stroke={INK} strokeWidth={1.6} strokeDasharray="3 2" />
          <rect x={16} y={186} width={288} height={94} fill={INK} filter={`url(#${id}-torn)`} />
          <rect x={98} y={170} width={44} height={20} fill={PAPER_DARK} />
          <rect x={104} y={174} width={32} height={8} fill={INK} opacity={0.6} />
          {[0, 1, 2, 3, 4].map((i) => (
            <rect key={i} x={30 + (i % 2) * 3} y={176 - i * 8} width={58} height={9} fill={i % 2 ? PAPER_DARK : PAPER} />
          ))}
          {[0, 1, 2, 3].map((i) => (
            <rect key={i} x={238 - (i % 2) * 4} y={178 - i * 9} width={56} height={10} fill={i === 1 ? RED : i % 2 ? PAPER_DARK : PAPER} />
          ))}
          <rect x={40} y={220} width={70} height={46} fill={PAPER} transform="rotate(-6 75 243)" />
          <Lines x={48} y={228} w={52} rows={4} gap={8} />
        </>
      )
    // Цель: стрелка попадает в красный круг — подбор продукта
    case 'target':
      return (
        <>
          <circle cx={190} cy={130} r={96} fill={`url(#${id}-dots)`} opacity={0.45} />
          <circle cx={190} cy={130} r={70} fill={RED} filter={`url(#${id}-ink)`} />
          <circle cx={190} cy={130} r={42} fill={PAPER} filter={`url(#${id}-torn)`} />
          <circle cx={190} cy={130} r={16} fill={INK} />
          <g transform="rotate(-32 120 210)" filter={`url(#${id}-torn)`}>
            <rect x={40} y={204} width={150} height={10} fill={INK} />
            <path d="M190 194 l30 15 l-30 15 z" fill={INK} />
            <path d="M40 196 l-18 -12 h22 l14 12 z M40 222 l-18 12 h22 l14 -12 z" fill={RED} />
          </g>
          <rect x={44} y={40} width={64} height={64} fill={PAPER_DARK} filter={`url(#${id}-torn)`} />
        </>
      )
  }
}

/** Иллюстрация-коллаж. Размер задаёт родитель: по умолчанию тянется по ширине, пропорции 4:3 */
export function Collage({
  scene,
  stamp = 'ОДОБРЕНО',
  backdrop = false,
  className,
  style,
}: {
  scene: CollageScene
  /** Надпись на печати в сцене document */
  stamp?: string
  /** Подложка из рваной бумаги — для тёмных панелей, где чёрные детали иначе теряются */
  backdrop?: boolean
  className?: string
  style?: React.CSSProperties
}) {
  const id = useId().replace(/:/g, '')
  return (
    <svg viewBox={VIEWBOX[scene] ?? '0 0 320 280'} className={className} style={{ display: 'block', width: '100%', height: 'auto', ...style }} aria-hidden focusable="false">
      <Defs id={id} />
      {backdrop && <rect x={18} y={16} width={290} height={252} fill={PAPER_DARK} filter={`url(#${id}-torn)`} transform="rotate(-2 160 140)" />}
      <Scene scene={scene} id={id} stamp={stamp} />
    </svg>
  )
}
