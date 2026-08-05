# tools/root_cause_publish_inside_sync_method.py

from pathlib import Path
import ast

class PublishVisitor(ast.NodeVisitor):

    def __init__(self, file):

        self.file = file

    def visit_FunctionDef(self, node):

        for child in ast.walk(node):

            if isinstance(child, ast.Call):

                if hasattr(child.func, "attr"):

                    if child.func.attr == "publish":

                        print(
                            f"{self.file}"
                        )
                        print(
                            f"Sync Function: {node.name}"
                        )
                        print()

for file in Path("backend").rglob("*.py"):

    try:

        tree = ast.parse(
            file.read_text(
                encoding="utf-8",
                errors="ignore"
            )
        )

        PublishVisitor(file).visit(tree)

    except:
        pass