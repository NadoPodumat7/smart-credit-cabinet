/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Базовый путь API, по умолчанию /api */
  readonly VITE_API_BASE_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
