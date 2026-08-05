import hashlib
from pathlib import Path
from collections import defaultdict

hashes = defaultdict(list)

for file in Path("backend").rglob("*.py"):


    try:

        content = file.read_bytes()


        digest = hashlib.md5(
            content
        ).hexdigest()

        hashes[digest].append(str(file))

    except:
        pass

for digest, files in hashes.items():

    if len(files) > 1:

        print("\nIDENTICAL FILES")

        for f in files:
            print("   ", f)