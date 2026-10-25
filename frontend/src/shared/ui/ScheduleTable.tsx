import { Table } from 'antd'
import type { ScheduleItem } from '@/api/generated/model'
import { formatDate, formatRub } from '@/shared/format'

/** График платежей: одна и та же строка в калькуляторе, оферте и договоре */
export function ScheduleTable({ schedule }: { schedule: ScheduleItem[] }) {
  const money = (value: number) => formatRub(value)
  return (
    <Table<ScheduleItem>
      rowKey="n"
      size="small"
      dataSource={schedule}
      pagination={schedule.length > 12 ? { pageSize: 12, showSizeChanger: false } : false}
      scroll={{ x: 'max-content' }}
      columns={[
        { title: '№', dataIndex: 'n', width: 48 },
        { title: 'Дата', dataIndex: 'date', render: (value: string) => formatDate(value) },
        { title: 'Платёж', dataIndex: 'payment_rub', align: 'right', render: money },
        { title: 'Основной долг', dataIndex: 'principal_rub', align: 'right', render: money },
        { title: 'Проценты', dataIndex: 'interest_rub', align: 'right', render: money },
        { title: 'Остаток', dataIndex: 'balance_rub', align: 'right', render: money },
      ]}
    />
  )
}
