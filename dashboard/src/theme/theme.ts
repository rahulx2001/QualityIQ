import { tokens } from "./tokens";

const cssVariables = {
  "--vui-blue": tokens.color.blue,
  "--vui-cyan": tokens.color.cyan,
  "--vui-green": tokens.color.green,
  "--vui-violet": tokens.color.violet,
  "--vui-red": tokens.color.red,
  "--vui-orange": tokens.color.orange,
  "--vui-bg": tokens.color.bodyGradient,
  "--vui-card": tokens.color.cardGradient,
  "--vui-border": tokens.color.border,
  "--vui-card-border": tokens.color.cardBorder,
  "--vui-text-primary": tokens.color.textPrimary,
  "--vui-text-secondary": tokens.color.textSecondary,
  "--vui-text-muted": tokens.color.textMuted,
  "--vui-font": tokens.typography.fontFamily,
  "--vui-sidebar-width": tokens.spacing.sidebarWidth,
  "--vui-shadow": tokens.shadow.card,
  "--vui-icon-shadow": tokens.shadow.icon,
  "--vui-radius": tokens.radius.card,
  "--vui-radius-sm": tokens.radius.small,
  "--vui-radius-xs": tokens.radius.icon,
  "--vui-topbar-bg": tokens.color.topbarBg,
  "--vui-topbar-border": tokens.color.topbarBorder,
  "--vui-sidebar-bg": tokens.color.sidebarBg,
  "--vui-topbar-blur": tokens.blur.topbar,
  "--vui-sidebar-blur": tokens.blur.sidebar,
  "--vui-card-blur": tokens.blur.card,
  "--vui-page-title-size": tokens.typography.pageTitle,
  "--vui-panel-title-size": tokens.typography.panelTitle,
  "--vui-section-title-size": tokens.typography.sectionTitle,
  "--vui-kpi-value-size": tokens.typography.kpiValue,
  "--vui-nav-label-size": tokens.typography.navLabel,
  "--vui-country-value-size": tokens.typography.countryValue,
  "--vui-topbar-title-size": tokens.typography.topbarTitle,
  "--vui-metric-value-size": tokens.typography.metricValue,
  "--vui-shell-padding": tokens.spacing.shellPadding,
  "--vui-shell-gap": tokens.spacing.shellGap,
  "--vui-panel-padding": tokens.spacing.panelPadding,
  "--vui-kpi-padding": tokens.spacing.kpiPadding,
  "--vui-country-row-height": tokens.spacing.countryRowMinHeight,
  "--vui-active-chart-height": tokens.spacing.activeChartHeight,
  "--vui-sales-chart-height": tokens.spacing.salesChartHeight,
  "--vui-globe-width": tokens.globe.width,
  "--vui-globe-height": tokens.globe.height,
  "--vui-globe-top": tokens.globe.top,
  "--vui-globe-right": tokens.globe.right,
  "--vui-globe-opacity": String(tokens.globe.opacity),
  "--vui-globe-shadow": tokens.globe.dropShadow,
};

export const theme = {
  tokens,
  cssVariables,
};

export function applyVisionTheme(target: HTMLElement = document.documentElement) {
  Object.entries(cssVariables).forEach(([name, value]) => {
    target.style.setProperty(name, value);
  });
}
