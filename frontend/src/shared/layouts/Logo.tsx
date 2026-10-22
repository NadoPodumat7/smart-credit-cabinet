import { Link } from 'react-router-dom'
import { brand } from '@/app/theme'

export function Logo({ to, inverted = false }: { to: string; inverted?: boolean }) {
  return (
    <Link to={to} style={{ display: 'flex', alignItems: 'center', gap: 10, textDecoration: 'none' }}>
      <span
        aria-hidden
        style={{
          width: 32,
          height: 32,
          borderRadius: 8,
          background: brand.red,
          color: '#fff',
          display: 'grid',
          placeItems: 'center',
          fontWeight: 700,
          fontSize: 18,
        }}
      >
        А
      </span>
      <span
        style={{
          color: inverted ? '#fff' : brand.graphite,
          fontWeight: 600,
          fontSize: 16,
          whiteSpace: 'nowrap',
        }}
      >
        Кредитный кабинет
      </span>
    </Link>
  )
}
