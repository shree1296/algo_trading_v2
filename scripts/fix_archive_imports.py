"""Fix internal imports inside archive/backend_legacy/ to use archive.backend_legacy. prefix."""
import os
import re

ARCHIVE_DIR = r"c:\Users\Romala\algo_trading_v2\archive\backend_legacy"

# Pattern: "from backend." or "import backend." -> "from archive.backend_legacy." / "import archive.backend_legacy."
# But NOT "from backend_v2." or other things
pattern_from = re.compile(r'from backend\.')
pattern_import = re.compile(r'^import backend\.', re.MULTILINE)
pattern_import_standalone = re.compile(r'^import backend\s', re.MULTILINE)
pattern_from_standalone = re.compile(r'from backend import')
pattern_backend_str = re.compile(r'"backend"')
pattern_backend_path = re.compile(r'backend/')

count = 0
for root, dirs, files in os.walk(ARCHIVE_DIR):
    for fname in files:
        if not fname.endswith('.py'):
            continue
        fpath = os.path.join(root, fname)
        with open(fpath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original = content
        
        # Replace "from backend." -> "from archive.backend_legacy."
        content = pattern_from.sub('from archive.backend_legacy.', content)
        # Replace "import backend." (standalone at line start) -> "import archive.backend_legacy."
        content = pattern_import.sub('import archive.backend_legacy.', content)
        # Replace "import backend" (standalone) -> "import archive.backend_legacy"
        content = pattern_import_standalone.sub('import archive.backend_legacy ', content)
        # Replace "from backend import" -> "from archive.backend_legacy import"
        content = pattern_from_standalone.sub('from archive.backend_legacy import', content)
        # Replace "\"backend\"" but NOT "\"backend_v2\"" - be careful
        content = content.replace('"backend.core"', '"archive.backend_legacy.core"')
        content = content.replace('"backend.storage"', '"archive.backend_legacy.storage"')
        content = content.replace('"backend.broker"', '"archive.backend_legacy.broker"')
        # Fix path references like "backend/" 
        content = content.replace('"backend/', '"archive/backend_legacy/')
        
        if content != original:
            with open(fpath, 'w', encoding='utf-8') as f:
                f.write(content)
            count += 1
            rel = os.path.relpath(fpath)
            print(f"Fixed: {rel}")

print(f"\nFixed {count} files in archive/backend_legacy/")
