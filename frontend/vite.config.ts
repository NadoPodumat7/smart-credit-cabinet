import { defineConfig, loadEnv, searchForWorkspaceRoot } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'node:path'

// Фронт всегда ходит в API по относительному /api: в dev его проксирует Vite,
// в compose — nginx. Так в сборке нет адресов окружения.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const apiTarget = env.API_PROXY_TARGET ?? 'http://localhost:8000'

  return {
    plugins: [react()],
    resolve: {
      alias: {
        '@': path.resolve(__dirname, 'src'),
        '@copy': path.resolve(__dirname, '../copy'),
      },
    },
    build: {
      rollupOptions: {
        output: {
          // Библиотеки меняются реже кода — отдельные чанки дольше живут в кэше браузера
          manualChunks: {
            react: ['react', 'react-dom', 'react-router-dom'],
            antd: ['antd', '@ant-design/icons'],
            query: ['@tanstack/react-query', 'axios', 'dayjs'],
          },
        },
      },
      chunkSizeWarningLimit: 800,
    },
    server: {
      // Явно IPv4: на Windows localhost может уйти в ::1, и браузер получает ERR_CONNECTION_REFUSED
      host: '127.0.0.1',
      port: 5173,
      strictPort: true,
      proxy: {
        '/api': {
          target: apiTarget,
          changeOrigin: true,
          // Префикс /api снимаем, пока Backend Core не зафиксирует его в OpenAPI
          rewrite: (p) => p.replace(/^\/api/, ''),
        },
      },
      // Тексты лежат в copy/ru.json в корне репозитория
      fs: { allow: [searchForWorkspaceRoot(process.cwd()), path.resolve(__dirname, '../copy')] },
    },
  }
})
