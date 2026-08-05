export const Theme = {
  // ============================================================
  // Institutional Color Palette
  // ============================================================

  bg: "#050A14",
  // legacy keys are unused; keep only cardBody/cardHeader/skeletonCard below
  border: "#1E293B",

  // used throughout many components
  card: "rounded-[16px] bg-[#0B1220]/60 border border-[#1E293B] shadow-sm", 

  success: "#10B981",
  danger: "#F43F5E",
  warning: "#F59E0B",
  info: "#3B82F6",

  textPrimary: "#E2E8F0",
  textSecondary: "#94A3B8",

  // ============================================================
  // Global Dashboard Layout
  // ============================================================

  dashboardGap: 20,

  topCardHeight: 320,

  pipelineHeight: 120,

  tableHeight: 500,

  chartHeight: 320,

  sidebarWidth: 340,

  headerHeight: 60,

  radius: 16,

  cardPadding: 24,

  // Backward compatibility
  gap: 20,

  // ============================================================
  // Typography
  // ============================================================

  dashboardTitle:
    "text-[24px] leading-none font-extrabold tracking-[0.06em] text-slate-100",

  cardTitle:
    "text-[16px] font-bold tracking-[0.04em] uppercase text-slate-200",

  metricLarge:
    "text-[32px] leading-none font-extrabold",

  metricMedium:
    "text-[20px] leading-none font-extrabold",

  metricValue:
    "text-[16px] font-bold text-slate-100",

  metricValuePos:
    "text-[16px] font-bold text-emerald-300",

  metricValueNeg:
    "text-[16px] font-bold text-rose-300",

  metricLabel:
    "text-[12px] uppercase tracking-[0.12em] text-slate-400 font-semibold",

  label:
    "text-[12px] font-semibold uppercase tracking-[0.12em] text-slate-400",

  muted:
    "text-slate-400",

  // ============================================================
  // Card Styles
  // ============================================================



  cardBody:
    "p-6 bg-[#0B1220]/60 border border-[#1E293B] rounded-[16px]",

  cardHeader:
    "pb-2 mb-4 border-b border-[#1E293B] flex items-center justify-between",

  skeletonCard:
    "rounded-[16px] bg-[#0B1220]/60 border border-[#1E293B] p-6 animate-pulse",

  // ============================================================
  // Badges
  // ============================================================

  badgeGreen:
    "inline-flex items-center rounded-full px-2 py-0.5 text-[12px] font-bold bg-emerald-500/15 text-emerald-300 border border-emerald-500/20",

  badgeYellow:
    "inline-flex items-center rounded-full px-2 py-0.5 text-[12px] font-bold bg-amber-500/15 text-amber-300 border border-amber-500/20",

  badgeRed:
    "inline-flex items-center rounded-full px-2 py-0.5 text-[12px] font-bold bg-rose-500/15 text-rose-300 border border-rose-500/20",

  // Generic badge for custom colors
  badge:
    "inline-flex items-center rounded-full px-2 py-0.5 text-[12px] font-bold border",

  // ============================================================
  // Status Colors
  // ============================================================

  checkGreen: "text-emerald-300",

  checkRed: "text-rose-300",

  successText: "text-emerald-300",

  warningText: "text-amber-300",

  dangerText: "text-rose-300",

  infoText: "text-blue-300",

  // ============================================================
  // Common Section Heights
  // ============================================================

  heights: {
    header: 60,

    topCards: 320,

    pipeline: 120,

    table: 500,

    chart: 320,

    sidebar: 320,
  },

  // ============================================================
  // Grid Templates
  // ============================================================

  grids: {
    topCards: "grid grid-cols-1 xl:grid-cols-3 gap-5",

    twoColumn: "grid grid-cols-1 xl:grid-cols-2 gap-5",

    fullWidth: "w-full",

    sidebarLayout: "grid grid-cols-[1fr_340px] gap-5",
  },
};