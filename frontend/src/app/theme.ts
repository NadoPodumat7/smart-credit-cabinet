import { theme as antdTheme, type ThemeConfig } from 'antd'

// Стиль «Коллаж»: кремовая бумага, типографская чёрная краска и красный Альфы.
// Имена graphite/background оставлены, чтобы не трогать компоненты: graphite теперь — краска (ink)
export const brand = {
  red: '#ef3124',
  redHover: '#d42a1e',
  graphite: '#171615',
  background: '#ede6d9',
  paper: '#faf6ef',
} as const

/** Тёмная панель-плакат на бумаге (блок статуса, оценка движка): белый текст, красные акценты */
export const graphitePanel: ThemeConfig = {
  algorithm: antdTheme.darkAlgorithm,
  token: {
    colorPrimary: brand.red,
    colorBgContainer: brand.graphite,
    colorBgBase: brand.graphite,
    colorTextBase: '#f6f1e8',
    colorBorderSecondary: 'rgba(246, 241, 232, 0.14)',
    colorSuccess: '#2f8f4e',
    colorWarning: '#e0a020',
    colorError: '#ef3124',
    borderRadius: 2,
  },
}

export const theme: ThemeConfig = {
  token: {
    colorPrimary: brand.red,
    colorLink: brand.red,
    colorLinkHover: brand.redHover,
    colorTextBase: brand.graphite,
    colorBgLayout: brand.background,
    colorBgContainer: brand.paper,
    colorBgElevated: brand.paper,
    colorBorder: 'rgba(23, 22, 21, 0.22)',
    colorBorderSecondary: 'rgba(23, 22, 21, 0.12)',
    colorInfo: '#2a5bd7',
    colorSuccess: '#1f7a3e',
    colorWarning: '#c77d00',
    colorError: '#c4201a',
    // Плашки уведомлений — светлые тона, как цветная бумага, без серой мути
    colorSuccessBg: '#e4eedf',
    colorSuccessBorder: '#a8caa9',
    colorWarningBg: '#f6e9cf',
    colorWarningBorder: '#e0c07a',
    colorErrorBg: '#f7e0da',
    colorErrorBorder: '#e9b1a6',
    colorInfoBg: '#e3e8f3',
    colorInfoBorder: '#adbbdf',
    // Бумага режется ровно: почти без скруглений
    borderRadius: 2,
    borderRadiusLG: 3,
    fontFamily:
      "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif",
    fontSize: 15,
  },
  components: {
    Layout: {
      headerBg: brand.paper,
      headerHeight: 64,
      headerPadding: '0 24px',
      siderBg: brand.graphite,
    },
    Menu: {
      darkItemBg: brand.graphite,
      darkSubMenuItemBg: brand.graphite,
      darkItemSelectedBg: brand.red,
      itemBg: 'transparent',
    },
    Button: {
      controlHeightLG: 48,
      fontWeight: 600,
      primaryShadow: 'none',
      defaultShadow: 'none',
    },
    Card: {
      headerFontSize: 18,
    },
  },
}
