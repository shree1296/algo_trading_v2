import ast
from pathlib import Path

root = Path(__file__).resolve().parent.parent
bad_uses = []

for path in root.rglob('*.py'):
    if 'venv' in path.parts or 'node_modules' in path.parts:
        continue
    text = path.read_text(encoding='utf-8', errors='ignore')
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError:
        continue

    class PublishVisitor(ast.NodeVisitor):
        def __init__(self):
            self.func_stack = []

        def visit_FunctionDef(self, node):
            self.func_stack.append((node.name, isinstance(node, ast.AsyncFunctionDef)))
            self.generic_visit(node)
            self.func_stack.pop()

        def visit_AsyncFunctionDef(self, node):
            self.func_stack.append((node.name, True))
            self.generic_visit(node)
            self.func_stack.pop()

        def visit_Call(self, node):
            if isinstance(node.func, ast.Attribute) and node.func.attr == 'publish':
                if self.func_stack:
                    func_name, is_async = self.func_stack[-1]
                else:
                    func_name, is_async = ('<module>', False)
                # only track if direct call not awaited
                parent = getattr(node, 'parent', None)
                awaited = isinstance(parent, ast.Await)
                if not awaited:
                    bad_uses.append((path, node.lineno, func_name, is_async, ast.get_source_segment(text, node).strip()))
            self.generic_visit(node)

    # annotate parents
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            child.parent = node

    PublishVisitor().visit(tree)

for path, lineno, func_name, is_async, call_src in bad_uses:
    if call_src.startswith(('event_bus.publish', 'self._bus.publish', 'bus.publish', 'self.event_bus.publish', 'event_bus.publish_threadsafe')):
        continue
    print(f'{path}:{lineno} in {func_name} async={is_async}: {call_src}')
print(f'Found {len(bad_uses)} unpublished publish calls')
