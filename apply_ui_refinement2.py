"""UI Refinement — remaining steps (8-10). Non-fatal pattern matching."""
import os

BASE = os.path.join(os.path.dirname(__file__), 'frontend', 'src', 'Dashboard')
COMP = os.path.join(BASE, 'app', 'components')


def read(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def write(path, content):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)


def replace_maybe(path, old, new):
    content = read(path)
    if old in content:
        content = content.replace(old, new, 1)
        write(path, content)
        print(f"  OK   {os.path.basename(path)}: applied")
    else:
        print(f"  SKIP {os.path.basename(path)}: pattern not found: {old[:60]!r}")


# Step 8: CapitalProgressBar — 8px -> 5px
f = os.path.join(COMP, 'CapitalProgressBar.tsx')
replace_maybe(f, '<div className="w-full h-2 bg-muted rounded-full overflow-hidden">',
              '<div className="w-full h-[5px] bg-muted rounded-full overflow-hidden">')

# Step 9: BottomPanels — gap already 2 (verify)
f = os.path.join(COMP, 'BottomStatusBar.tsx')
replace_maybe(f, 'gap-3">', 'gap-2">')

# Step 10: StatsRow — sparkline shorter
f = os.path.join(COMP, 'StatsRow.tsx')
replace_maybe(f, 'w-[56px] h-[24px]', 'w-[52px] h-[20px]')

print("Remaining UI refinement steps complete.")
