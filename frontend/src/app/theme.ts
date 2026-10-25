import { theme as antdTheme, type ThemeConfig } from 'antd'

// Палитра в духе Альфы: красный акцент, графитовый текст, светло-серый фон
export const brand = {
  red: '#ef3124',
  redHover: '#d42a1e',
  graphite: '#0b1f35',
  background: '#f3f4f5',
} as const

/** Графитовая панель на светлой странице (блок статуса, как в макете 03): белый текст, красные акценты */
export const graphitePanel: ThemeConfig = {
  algorithm: antdTheme.darkAlgorithm,
  token: {
    colorPrimary: brand.red,
    colorBgContainer: brand.graphite,
    colorBgBase: brand.graphite,
    colorTextBase: '#ffffff',
    colorBorderSecondary: 'rgba(255, 255, 255, 0.12)',
    colorSuccess: '#0c7d3f',
    colorWarning: '#d98a00',
    colorError: '#c4201a',
  },
}

export const theme: ThemeConfig = {
  token: {
    colorPrimary: brand.red,
    colorLink: brand.red,
    colorLinkHover: brand.redHover,
    colorTextBase: brand.graphite,
    colorBgLayout: brand.background,
    colorInfo: '#2a6fdb',
    colorSuccess: '#0c7d3f',
    colorWarning: '#d98a00',
    colorError: '#c4201a',
    borderRadius: 8,
    fontFamily:
      "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif",
    fontSize: 15,
  },
  components: {
    Layout: {
      headerBg: '#ffffff',
      headerHeight: 64,
      headerPadding: '0 24px',
      siderBg: brand.graphite,
    },
    Menu: {
      darkItemBg: brand.graphite,
      darkSubMenuItemBg: brand.graphite,
      darkItemSelectedBg: brand.red,
    },
    Button: {
      controlHeightLG: 48,
      fontWeight: 500,
    },
  },
}
