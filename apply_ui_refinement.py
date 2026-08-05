"""UI Refinement — pixel-perfect layout pass for the Dashboard hero.

Layout-only changes. No business logic / hooks / providers / data / hierarchy.
Applies spacing, sizing, and typography reductions to match the approved
institutional trading layout.
"""
import re
import os

BASE = os.path.join(os.path.dirname(__file__), 'frontend', 'src', 'Dashboard')
CSS = os.path.join(BASE, 'styles', 'dashboard.css')
COMP = os.path.join(BASE, 'app', 'components')


def read(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def write(path, content):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)


def replace_once(path, old, new, required=True):
    content = read(path)
    if old not in content:
        if required:
            raise SystemExit(f"PATTERN NOT FOUND in {path}:\n{old}")
        return
    content = content.replace(old, new, 1)
    write(path, content)


# ============================================================
# 1. GLOBAL CSS — dashboard.css
# ============================================================
css = read(CSS)

# Border radius 14px -> 12px
css = css.replace('--radius-lg: 14px;', '--radius-lg: 12px;')

# Hero / inner gaps
css = css.replace('padding: 12px;\n  display: flex;\n  flex-direction: column;\n  gap: 12px;',
                  'padding: 10px;\n  display: flex;\n  flex-direction: column;\n  gap: 10px;')

# text-2xs 10px -> 9px, line-height 1.3 -> 1.2
css = css.replace('.text-2xs {\n  font-size: 10px;\n  line-height: 1.3;\n}',
                  '.text-2xs {\n  font-size: 9px;\n  line-height: 1.2;\n}')

# live-badge — compact
css = css.replace('padding: 2px 8px;', 'padding: 1px 6px;')
css = css.replace('font-size: 10px;\n  font-weight: 700;\n  letter-spacing: 0.08em;\n  color: var(--live-green, #22c55e);',
                  'font-size: 9px;\n  font-weight: 700;\n  letter-spacing: 0.06em;\n  color: var(--live-green, #22c55e);')

# stat-mini-card target height ~74px
css = css.replace('padding: 8px 10px;\n  min-height: 62px;',
                  'padding: 6px 8px;\n  min-height: 56px;')

# section-card radius
css = css.replace('border-radius: var(--radius-lg, 14px);', 'border-radius: var(--radius-lg, 12px);')

# hero header compact
css = css.replace('padding: 14px 20px;', 'padding: 8px 14px;')

# hero title 14 -> 12
css = css.replace('.dashboard-hero-title {\n  font-size: 14px;', '.dashboard-hero-title {\n  font-size: 12px;')

write(CSS, css)

# ============================================================
# 2. TradingObjectiveSection — header compact
# ============================================================
f = os.path.join(COMP, 'TradingObjectiveSection.tsx')
replace_once(f, '<div className="flex items-center gap-3 px-4 py-2 border-b border-border">',
             '<div className="flex items-center gap-2 px-3 py-1.5 border-b border-border">')
replace_once(f, '<svg width="16" height="16"', '<svg width="14" height="14"')
replace_once(f, '<span className="pulse-dot inline-block w-[6px] h-[6px] rounded-full bg-live-green" />',
             '<span className="pulse-dot inline-block w-[5px] h-[5px] rounded-full bg-live-green" />')

# ============================================================
# 3. LeftContextPanel — tighter rows
# ============================================================
f = os.path.join(COMP, 'LeftContextPanel.tsx')
replace_once(f, '<div className="px-4 py-2.5 space-y-2">', '<div className="px-3 py-1.5 space-y-1">')
replace_once(f, '<div key={row?.id} className="flex flex-col gap-0.5">',
             '<div key={row?.id} className="flex flex-col gap-0">')

# ============================================================
# 4. KeyObjectives — tighter
# ============================================================
f = os.path.join(COMP, 'KeyObjectives.tsx')
replace_once(f, '<div className="px-4 py-2.5">', '<div className="px-3 py-1.5">')
replace_once(f, 'className="text-2xs text-muted-foreground tracking-widest uppercase font-600 mb-2 leading-tight">',
             'className="text-2xs text-muted-foreground tracking-widest uppercase font-600 mb-1 leading-tight">')
replace_once(f, '<div className="space-y-1.5">', '<div className="space-y-0.5">')
replace_once(f, 'width="12"\n              height="12"', 'width="10"\n              height="10"')

# ============================================================
# 5. PipelineStatus — tighter circles, icons, connectors
# ============================================================
f = os.path.join(COMP, 'PipelineStatus.tsx')
replace_once(f, '<div className="px-4 py-2.5">', '<div className="px-3 py-1.5">')
replace_once(f, 'className="text-2xs text-muted-foreground tracking-widest uppercase font-600 mb-2 leading-tight">',
             'className="text-2xs text-muted-foreground tracking-widest uppercase font-600 mb-1 leading-tight">')
replace_once(f, '<div className="flex items-start gap-0.5 overflow-x-auto scrollbar-thin pb-1">',
             '<div className="flex items-start gap-0 overflow-x-auto scrollbar-thin pb-0.5">')
replace_once(f, '<div className="flex flex-col items-center min-w-[74px] max-w-[84px]">',
             '<div className="flex flex-col items-center min-w-[64px] max-w-[74px]">')
# circle 40 -> 32
replace_once(f, 'w-10 h-10 rounded-full flex items-center justify-center border-2 relative',
             'w-8 h-8 rounded-full flex items-center justify-center border-2 relative')
# icons 20 -> 16
css2 = read(f)
css2 = css2.replace('width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6"',
                    'width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6"')
write(f, css2)
# checkmark overlay 4 -> 3
replace_once(f, 'w-4 h-4 rounded-full bg-primary flex items-center justify-center',
             'w-3 h-3 rounded-full bg-primary flex items-center justify-center')
replace_once(f, 'w-4 h-4 rounded-full bg-orange-accent flex items-center justify-center',
             'w-3 h-3 rounded-full bg-orange-accent flex items-center justify-center')
# label spacing
replace_once(f, '<span className={`text-2xs font-700 mt-1.5 text-center tracking-wide leading-tight ${stage?.warning',
             '<span className={`text-2xs font-700 mt-1 text-center tracking-wide leading-tight ${stage?.warning')
replace_once(f, '<span className="text-2xs text-muted-foreground mt-0.5 text-center leading-tight">{stage?.status}</span>',
             '<span className="text-2xs text-muted-foreground text-center leading-tight">{stage?.status}</span>')
replace_once(f, '<span className={`text-sm font-700 font-mono-nums mt-0.5 leading-none ${stage?.warning',
             '<span className={`text-xs font-700 font-mono-nums leading-none ${stage?.warning')
replace_once(f, '<span className="text-2xs text-muted-foreground text-center leading-tight mt-0.5">{stage?.unit}</span>',
             '<span className="text-2xs text-muted-foreground text-center leading-tight">{stage?.unit}</span>')
# connector
replace_once(f, '<div className="flex items-center pt-4 flex-shrink-0">',
             '<div className="flex items-center pt-3 flex-shrink-0">')
replace_once(f, '<svg width="16" height="10" viewBox="0 0 20 12" fill="none">',
             '<svg width="13" height="8" viewBox="0 0 20 12" fill="none">')

# ============================================================
# 6. KpiCardsRow — gap tighter
# ============================================================
f = os.path.join(COMP, 'KpiCardsRow.tsx')
replace_once(f, 'gap-3">', 'gap-2">')

# ============================================================
# 7. KpiCard — compact
# ============================================================
f = os.path.join(COMP, 'KpiCard.tsx')
replace_once(f, "padding: '9px 12px',", "padding: '7px 10px',")
replace_once(f, 'minHeight: 72,', 'minHeight: 60,')
replace_once(f, 'width: 30,\n          height: 30,', 'width: 26,\n          height: 26,')
replace_once(f, 'fontSize: 16,', 'fontSize: 15,')

# ============================================================
# 8. CapitalProgressBar — 8px -> 5px
# ============================================================
f = os.path.join(COMP, 'CapitalProgressBar.tsx')
replace_once(f, '<div className="w-full h-2 bg-muted rounded-full overflow-hidden">',
             '<div className="w-full h-[5px] bg-muted rounded-full overflow-hidden">')

# ============================================================
# 9. BottomPanels — gap tighter
# ============================================================
f = os.path.join(COMP, 'BottomStatusBar.tsx')
replace_once(f, 'gap-2">', 'gap-2">')

# ============================================================
# 10. StatsRow — sparkline shorter
# ============================================================
f = os.path.join(COMP, 'StatsRow.tsx')
replace_once(f, 'w-[56px] h-[24px]', 'w-[52px] h-[20px]')

print("UI refinement applied successfully.")
