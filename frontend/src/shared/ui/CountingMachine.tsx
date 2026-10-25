import './CountingMachine.css'

const DIGITS = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9']
// Разряды крутятся с разной скоростью: младший быстрее, как в механическом счётчике
const SPEEDS = [0.9, 0.6, 0.45, 0.3, 0.2]

/** E2 «Счётная машинка»: банк считает. Декоративная, без текста — смысл несёт блок статуса рядом */
export function CountingMachine({ scale = 1 }: { scale?: number }) {
  return (
    <div className="e2" aria-hidden style={{ transform: `scale(${scale})` }}>
      <div className="e2mark">
        <span className="e2c tl" />
        <span className="e2c tr" />
        <span className="e2c bl" />
        <span className="e2c br" />
        <div className="e2bill" style={{ top: 44 }}>₽</div>
        <div className="e2bill" style={{ top: 40 }}>₽</div>
        <div className="e2bill" style={{ top: 36 }}>₽</div>
        <div className="e2bill e2flip" style={{ top: 32 }}>₽</div>
      </div>
      <div className="e2digits">
        {SPEEDS.map((speed) => (
          <div className="e2win" key={speed}>
            <div className="e2col" style={{ animationDuration: `${speed}s` }}>
              {DIGITS.map((d) => (
                <span key={d}>{d}</span>
              ))}
            </div>
          </div>
        ))}
        <span style={{ lineHeight: '24px', color: '#ef3124', paddingLeft: 6 }}>₽</span>
      </div>
    </div>
  )
}
