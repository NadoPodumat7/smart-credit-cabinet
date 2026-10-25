import { UploadOutlined } from '@ant-design/icons'
import { Alert, Button, Card, Input, Space, Typography, Upload } from 'antd'
import type { UploadFile } from 'antd'
import { useState } from 'react'
import { useApplicationCommand } from '@/api/applicationCommands'
import { respondInfoRequest } from '@/api/generated/endpoints/info-requests/info-requests'
import { uploadDocument } from '@/api/generated/endpoints/documents/documents'
import type { Application, DocumentKind, InfoRequest } from '@/api/generated/model'
import { hasCopy, t } from '@/copy'
import { infoRequestText } from '@/copy/status'
import { formatDate } from '@/shared/format'

const MAX_TEXT = 2000
const MAX_FILE_BYTES = 10 * 1024 * 1024
const ALLOWED_TYPES = ['application/pdf', 'image/jpeg', 'image/png']

// Код дозапроса → тип документа, под которым банк его ждёт
const KIND_BY_WHAT: Record<string, DocumentKind> = {
  BANK_STATEMENT_6M: 'BANK_STATEMENT',
  VEHICLE_PASSPORT: 'COLLATERAL_DOC',
}

function InfoRequestForm({ application, request }: { application: Application; request: InfoRequest }) {
  const [text, setText] = useState('')
  const [files, setFiles] = useState<UploadFile[]>([])
  const [fileError, setFileError] = useState<string | null>(null)
  const [emptyError, setEmptyError] = useState(false)

  // Сначала файлы с привязкой к дозапросу, затем ответ со списком их id
  const respond = useApplicationCommand(application.id, async () => {
    const kind = KIND_BY_WHAT[request.what] ?? 'OTHER'
    const documentIds: string[] = []
    for (const file of files) {
      const document = await uploadDocument(application.id, {
        file: file.originFileObj as File,
        kind,
        info_request_id: request.id,
      })
      documentIds.push(document.id)
    }
    return respondInfoRequest(application.id, request.id, {
      version: application.version,
      text: text.trim() || undefined,
      document_ids: documentIds.length ? documentIds : undefined,
    })
  })

  const submit = () => {
    if (!text.trim() && files.length === 0) {
      setEmptyError(true)
      return
    }
    respond.mutate(undefined)
  }

  return (
    <Space direction="vertical" size="middle" style={{ width: '100%' }}>
      <Upload
        multiple
        accept=".pdf,.jpg,.jpeg,.png"
        fileList={files}
        // Не грузим сразу: файлы уходят вместе с ответом
        beforeUpload={(file) => {
          if (!ALLOWED_TYPES.includes(file.type)) {
            setFileError(t('errors.FILE_TYPE_NOT_ALLOWED'))
          } else if (file.size > MAX_FILE_BYTES) {
            setFileError(t('errors.PAYLOAD_TOO_LARGE'))
          } else {
            setFileError(null)
            setEmptyError(false)
            setFiles((current) => [...current, { uid: file.uid, name: file.name, originFileObj: file }])
          }
          return false
        }}
        onRemove={(file) => setFiles((current) => current.filter((f) => f.uid !== file.uid))}
      >
        <Button icon={<UploadOutlined />} size="large">
          {t('info_request.upload')}
        </Button>
      </Upload>
      <Typography.Text type="secondary">PDF, JPG или PNG до 10 МБ</Typography.Text>
      {fileError && <Typography.Text type="danger">{fileError}</Typography.Text>}

      <div>
        <Typography.Text>{t('info_request.answer_text')}</Typography.Text>
        <Input.TextArea
          value={text}
          onChange={(e) => {
            setText(e.target.value)
            setEmptyError(false)
          }}
          maxLength={MAX_TEXT}
          showCount
          autoSize={{ minRows: 3, maxRows: 8 }}
          style={{ marginTop: 8 }}
          data-testid="info-answer-text"
        />
      </div>
      {emptyError && <Typography.Text type="danger">{t('errors.INFO_REQUEST_EMPTY')}</Typography.Text>}

      <Button type="primary" size="large" loading={respond.isPending} onClick={submit} data-testid="info-answer-send">
        {t('info_request.send')}
      </Button>
    </Space>
  )
}

/** Открытые дозапросы банка: что нужно, до какого числа, и форма ответа */
export function InfoRequestSection({ application }: { application: Application }) {
  const requests = (application.open_info_requests ?? []).filter((r) => r.status === 'OPEN')
  if (requests.length === 0) return null
  const canAnswer = application.available_actions?.includes('ANSWER_INFO_REQUEST') ?? false

  return (
    <Card className="hud" title={t('info_request.title')} data-testid="info-request">
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        {requests.map((request) => (
          <div key={request.id}>
            <Typography.Title level={4} style={{ marginTop: 0 }}>
              {infoRequestText(request)}
            </Typography.Title>
            {request.comment && hasCopy(`info_request.what.${request.what}`) && (
              <Typography.Paragraph type="secondary">Комментарий специалиста: {request.comment}</Typography.Paragraph>
            )}
            <Alert
              type="warning"
              showIcon
              style={{ marginBottom: 16 }}
              message={t('info_request.due', { due_date: formatDate(request.due_at) })}
            />
            {canAnswer && <InfoRequestForm application={application} request={request} />}
          </div>
        ))}
      </Space>
    </Card>
  )
}
