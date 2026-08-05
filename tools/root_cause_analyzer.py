import ast
import hashlib
import re
from pathlib import Path
from collections import defaultdict

ROOT = Path(".")


class RootCauseAnalyzer:

    def __init__(self):
        self.py_files = list(ROOT.rglob("*.py"))

    # -------------------------------------------------
    # Duplicate Classes
    # -------------------------------------------------

    def find_duplicate_classes(self):

        classes = defaultdict(list)

        for file in self.py_files:

            try:

                tree = ast.parse(
                    file.read_text(
                        encoding="utf-8"
                    )
                )

                for node in ast.walk(tree):

                    if isinstance(
                        node,
                        ast.ClassDef
                    ):

                        classes[
                            node.name
                        ].append(
                            str(file)
                        )

            except:
                pass

        print("\n")
        print("=" * 80)
        print("DUPLICATE CLASSES")
        print("=" * 80)

        for cls, files in classes.items():

            if len(files) > 1:

                print(f"\nCLASS: {cls}")

                for f in files:
                    print(
                        f"   {f}"
                    )

    # -------------------------------------------------
    # Duplicate Step Numbers
    # -------------------------------------------------

    def find_duplicate_steps(self):

        layers = defaultdict(dict)

        print("\n")
        print("=" * 80)
        print("DUPLICATE STEP NUMBERS")
        print("=" * 80)

        for file in self.py_files:

            layer_match = re.search(
                r"layer(\d+)",
                str(file).lower()
            )

            step_match = re.search(
                r"step_(\d+)",
                file.name.lower()
            )

            if (
                layer_match
                and step_match
            ):

                layer = layer_match.group(1)
                step = step_match.group(1)

                if step in layers[layer]:

                    print(
                        f"\nLayer {layer}"
                    )

                    print(
                        f"Duplicate Step {step}"
                    )

                    print(
                        layers[layer][step]
                    )

                    print(file)

                else:

                    layers[layer][step] = file

    # -------------------------------------------------
    # sys.exit
    # -------------------------------------------------

    def find_sys_exit(self):

        print("\n")
        print("=" * 80)
        print("SYS.EXIT USAGE")
        print("=" * 80)

        for file in self.py_files:

            try:

                lines = file.read_text(
                    encoding="utf-8"
                ).splitlines()

                for idx, line in enumerate(
                    lines,
                    1
                ):

                    if "sys.exit(" in line:

                        print(
                            f"\n{file}:{idx}"
                        )

                        print(
                            line.strip()
                        )

            except:
                pass

    # -------------------------------------------------
    # EventBus publish
    # -------------------------------------------------

    def find_unawaited_publish(self):

        print("\n")
        print("=" * 80)
        print("UNAWAITED EVENTBUS PUBLISH")
        print("=" * 80)

        pattern = re.compile(
            r'(?<!await\s)\.publish\('
        )

        for file in self.py_files:

            try:

                lines = file.read_text(
                    encoding="utf-8"
                ).splitlines()

                for idx, line in enumerate(
                    lines,
                    1
                ):

                    if (
                        ".publish("
                        in line
                        and "await"
                        not in line
                    ):

                        print(
                            f"\n{file}:{idx}"
                        )

                        print(
                            line.strip()
                        )

            except:
                pass

    # -------------------------------------------------
    # Duplicate Content
    # -------------------------------------------------

    def find_duplicate_content(self):

        hashes = defaultdict(list)

        for file in self.py_files:

            try:

                if (
                    file.name
                    == "__init__.py"
                ):
                    continue

                digest = hashlib.md5(
                    file.read_bytes()
                ).hexdigest()

                hashes[
                    digest
                ].append(
                    str(file)
                )

            except:
                pass

        print("\n")
        print("=" * 80)
        print("IDENTICAL FILES")
        print("=" * 80)

        for _, files in hashes.items():

            if len(files) > 1:

                print("\n")

                for f in files:
                    print(f)

    # -------------------------------------------------
    # Missing Tables
    # -------------------------------------------------

    def find_table_references(self):

        print("\n")
        print("=" * 80)
        print("LAYER14 TABLE REFERENCES")
        print("=" * 80)

        targets = [
            "FEATURE_WEIGHTS",
            "REGIME_WEIGHT_MATRIX",
            "DRIFT_REPORT"
        ]

        for file in self.py_files:

            try:

                content = file.read_text(
                    encoding="utf-8"
                )

                for table in targets:

                    if table in content:

                        print(
                            f"{table}"
                            f" -> "
                            f"{file}"
                        )

            except:
                pass

    # -------------------------------------------------

    def run(self):

        self.find_duplicate_classes()

        self.find_duplicate_steps()

        self.find_sys_exit()

        self.find_unawaited_publish()

        self.find_duplicate_content()

        self.find_table_references()


if __name__ == "__main__":

    RootCauseAnalyzer().run()