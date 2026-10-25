import { ClockCircleOutlined } from '@ant-design/icons'
import { Tag } from 'antd'
import dayjs from 'dayjs'
import type { SlaState } from '@/api/generated/model'
import { t } from '@/copy'
import './bank.css'

const SLA_COLOR: Record<SlaState, string> = { OK: 'success', WARNING: 'warning', BREACHED: 'error' }

/** Сколько осталось до SLA: «02:15», «2 дн.» или «−00:40» при просрочке */
function slaLeft(dueAt: string) {
  const minutes = dayjs(dueAt).diff(dayjs(), 'minute')
  const abs = Math.abs(minutes)
  const text = abs >= 48 * 60 ? `${Math.round(abs / 1440)} дн.` : `${String(Math.floor(abs / 60)).padStart(2, '0')}:${String(abs % 60).padStart(2, '0')}`
  return minutes < 0 ? `−${text}` : text
}

/** SLA: цвет по состоянию, подпись из ru.json и остаток времени */
export function SlaTag({ sla, dueAt }: { sla?: SlaState; dueAt?: string }) {
  if (!sla) return null
  return (
    <Tag color={SLA_COLOR[sla]} icon={<ClockCircleOutlined />} title={t(`sla.${sla}`)}>
      {dueAt ? <span className="num">{slaLeft(dueAt)}</span> : t(`sla.${sla}`)}
    </Tag>
  )
}

/** Рейтинг A–E буквой в квадрате: A–B графит, C янтарь, D–E красный */
export function GradeBadge({ grade, size = 28 }: { grade?: string | null; size?: number }) {
  if (!grade) return <span className="grade grade-none">—</span>
  return (
    <span className={`grade grade-${grade}`} style={{ width: size, height: size, fontSize: size * 0.55 }}>
      {grade}
    </span>
  )
}
