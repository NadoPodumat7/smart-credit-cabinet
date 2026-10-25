import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { Link } from 'react-router-dom'
import './Logo.css'

// Знак E1 рисуется в 108 px; в шапке он 40 px
const HEADER_SCALE = 40 / 108
const REPLAY_AFTER_MS = 2600

/** Логотип в шапке: при загрузке собирается анимацией E1 один раз, на наведении — повторяет */
export function Logo({ to, inverted = false }: { to: string; inverted?: boolean }) {
  const [run, setRun] = useState(0)
  const startedAt = useRef(0)

  useEffect(() => {
    startedAt.current = performance.now()
  }, [run])

  return (
    <Link
      to={to}
      viewTransition
      className={inverted ? 'lg lg--inverted' : 'lg'}
      aria-label="Fidens, на главную"
      onMouseEnter={() => {
        if (performance.now() - startedAt.current > REPLAY_AFTER_MS) setRun((n) => n + 1)
      }}
      style={{ width: 290 * HEADER_SCALE, height: 40, flex: 'none' }}
    >
      <MoneyRainLogo key={run} scale={HEADER_SCALE} once />
    </Link>
  )
}

// Траектории купюр из макета E1: откуда падает, куда ложится и как крутится по пути
const BILLS = [
  { sx: 30, ex: -10, ey: 8, r: [-40, 30, -20, 8], delay: 0.1 },
  { sx: -40, ex: 8, ey: 2, r: [60, -25, 35, -12], delay: 0.25 },
  { sx: 50, ex: -4, ey: -6, r: [-80, 40, -10, 20], delay: 0.4 },
  { sx: -25, ex: 12, ey: 10, r: [20, -50, 25, -6], delay: 0.55 },
  { sx: 35, ex: -12, ey: -2, r: [-10, 45, -30, 14], delay: 0.7 },
  { sx: -50, ex: 2, ey: 6, r: [70, -35, 15, -18], delay: 0.85 },
  { sx: 20, ex: 0, ey: 0, r: [-50, 20, -40, 4], delay: 1 },
]

/**
 * E1 «Денежный дождь»: купюры падают в знак, f вспыхивает красным, выезжает «idens».
 * once — собраться один раз и остаться (шапка), иначе цикл 6 с (вход)
 */
export function MoneyRainLogo({ scale = 1, once = false }: { scale?: number; once?: boolean }) {
  return (
    <div aria-label="Fidens" role="img" style={{ transform: `scale(${scale})`, transformOrigin: '0 50%' }}>
      <div className={once ? 'e1 e1--once' : 'e1'}>
        <div className="e1mark">
          {BILLS.map((bill, i) => (
            <div
              key={i}
              className="e1b"
              style={
                {
                  '--sx': `${bill.sx}px`,
                  '--ex': `${bill.ex}px`,
                  '--ey': `${bill.ey}px`,
                  '--r0': `${bill.r[0]}deg`,
                  '--r1': `${bill.r[1]}deg`,
                  '--r2': `${bill.r[2]}deg`,
                  '--r3': `${bill.r[3]}deg`,
                  animationDelay: `${once ? bill.delay / 2 : bill.delay}s`,
                } as CSSProperties
              }
            >
              ₽
            </div>
          ))}
          <div className="e1c e1tl" />
          <div className="e1c e1tr" />
          <div className="e1c e1bl" />
          <div className="e1c e1br" />
          <span className="e1f">f</span>
        </div>
        <div className="e1word">idens</div>
      </div>
    </div>
  )
}
