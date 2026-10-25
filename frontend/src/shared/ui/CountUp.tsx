import { useEffect, useState } from 'react'

const DURATION_MS = 700

/** Сумма «докручивается» до значения, как табло счётной машинки. Без движения — сразу итог */
export function CountUp({ value, format }: { value: number; format: (value: number) => string }) {
  const [shown, setShown] = useState(() =>
    window.matchMedia('(prefers-reduced-motion: reduce)').matches ? value : 0,
  )

  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setShown(value)
      return
    }
    let frame = 0
    const start = performance.now()
    const tick = (now: number) => {
      const p = Math.min(1, (now - start) / DURATION_MS)
      // Быстрый разгон и мягкая остановка на последних разрядах
      const eased = 1 - Math.pow(1 - p, 4)
      setShown(p < 1 ? Math.round(value * eased) : value)
      if (p < 1) frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [value])

  return <span className="num">{format(shown)}</span>
}
