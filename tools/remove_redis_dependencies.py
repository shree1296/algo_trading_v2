import os
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

# Files/directories to check for Redis references
SEARCH_PATHS = [
    PROJECT_ROOT / "backend",
    PROJECT_ROOT / "frontend",
    PROJECT_ROOT / "tools",
    PROJECT_ROOT / "launch.py",
]

# Patterns to search for
REDIS_PATTERNS = [
    r"import redis",
    r"from redis",
    r"Redis\(",
    r"redis\.",
    r"redis-server",
    r"redis-cli",
    r"REDIS_",
    r"redis://",
    r"port.*6379",
    r"6379",
]

def find_redis_references():
    """Find all files containing Redis references"""
    redis_files = []

    for path in SEARCH_PATHS:
        if path.is_file():
            paths = [path]
        else:
            paths = path.rglob("*") if path.exists() else []

        for file_path in paths:
            if file_path.is_file() and file_path.suffix in [".py", ".js", ".json", ".yaml", ".yml", ".txt", ".html"]:
                try:
                    content = file_path.read_text()
                    for pattern in REDIS_PATTERNS:
                        if re.search(pattern, content, re.IGNORECASE):
                            redis_files.append(file_path)
                            break
                except:
                    continue

    return list(set(redis_files))

def remove_redis_from_file(file_path):
    """Remove Redis references from a file"""
    content = file_path.read_text()
    original_content = content
    modified = False

    # Remove import statements
    content = re.sub(r"^(\s*)import redis(\s|$)", r"\1# REMOVED: import redis", content, flags=re.MULTILINE)
    content = re.sub(r"^(\s*)from redis(\s|$)", r"\1# REMOVED: from redis", content, flags=re.MULTILINE)

    # Remove Redis usage
    content = re.sub(r"Redis\([^)]*\)", "# REMOVED: Redis()", content)
    content = re.sub(r"redis\.\w+", "# REMOVED: redis.method", content)

    # Remove Redis configuration
    content = re.sub(r"REDIS_\w+", "# REMOVED: REDIS_CONFIG", content)

    # Remove Redis URLs
    content = re.sub(r"redis://[^\s]+", "# REMOVED: redis://url", content)

    # Remove port 6379 references
    content = re.sub(r":6379\b", "# REMOVED: :6379", content)
    content = re.sub(r"\b6379\b", "# REMOVED: 6379", content)

    if content != original_content:
        file_path.write_text(content)
        return True
    return False

def replace_with_alternatives(file_path):
    """Replace Redis functionality with in-memory alternatives"""
    content = file_path.read_text()
    original_content = content
    modified = False

    # Replace Redis cache with in-memory cache
    replacements = [
        (r"redis\.Redis\([^)]*\)", "MemoryCache()"),
        (r"redis_client\.get\(([^)]+)\)", r"memory_cache.get(\1)"),
        (r"redis_client\.set\(([^,]+), ([^)]+)\)", r"memory_cache.set(\1, \2)"),
        (r"redis_client\.delete\(([^)]+)\)", r"memory_cache.delete(\1)"),
        (r"redis_client\.exists\(([^)]+)\)", r"memory_cache.exists(\1)"),
        (r"redis_client\.keys\(([^)]+)\)", r"memory_cache.keys(\1)"),
    ]

    for pattern, replacement in replacements:
        content = re.sub(pattern, replacement, content)

    if content != original_content:
        file_path.write_text(content)
        return True
    return False

def add_memory_cache_class(file_path):
    """Add a simple in-memory cache class if needed"""
    content = file_path.read_text()

    if "MemoryCache" not in content:
        memory_cache_class = """
class MemoryCache:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._cache = {}
        return cls._instance

    def get(self, key):
        return self._cache.get(key)

    def set(self, key, value, expire=None):
        self._cache[key] = value

    def delete(self, key):
        if key in self._cache:
            del self._cache[key]

    def exists(self, key):
        return key in self._cache

    def keys(self, pattern="*"):
        return list(self._cache.keys())

    def flush(self):
        self._cache.clear()
"""

        # Add the class at the top of the file after imports
        if "import" in content[:500]:
            insert_pos = content.rfind("import", 0, 500) + len("import")
            content = content[:insert_pos] + "\n\n" + memory_cache_class + content[insert_pos:]
            file_path.write_text(content)
            return True
    return False

def main():
    print("="*80)
    print("REDIS DEPENDENCY REMOVAL TOOL")
    print("="*80)

    # Find all files with Redis references
    print("\n🔍 Scanning for Redis references...")
    redis_files = find_redis_references()

    if not redis_files:
        print("✅ No Redis references found!")
        return

    print(f"\n⚠️  Found {len(redis_files)} files with Redis references:")
    for file in redis_files:
        print(f"  - {file.relative_to(PROJECT_ROOT)}")

    # Process each file
    print("\n🔧 Removing Redis dependencies...")
    for file_path in redis_files:
        print(f"\nProcessing: {file_path.relative_to(PROJECT_ROOT)}")

        # Remove Redis references
        if remove_redis_from_file(file_path):
            print("  ✅ Removed Redis references")

        # Replace with alternatives
        if replace_with_alternatives(file_path):
            print("  ✅ Replaced with in-memory alternatives")

        # Add memory cache class if needed
        if add_memory_cache_class(file_path):
            print("  ✅ Added MemoryCache class")

    print("\n" + "="*80)
    print("REDIS REMOVAL COMPLETE")
    print("="*80)
    print("\nNext steps:")
    print("1. Review all modified files for accuracy")
    print("2. Test your backend thoroughly")
    print("3. Update any configuration files that referenced Redis")
    print("4. Ensure all cache functionality works with in-memory alternatives")

if __name__ == "__main__":
    main()