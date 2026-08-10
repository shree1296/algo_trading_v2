
#!/usr/bin/env python3
from __future__ import annotations
import ast,json,os,sys
from pathlib import Path
from collections import defaultdict
IGNORE={'.git','__pycache__','node_modules','venv','.venv','.pytest_cache','.mypy_cache','dist','build'}
TODOS=('TODO','FIXME','HACK','XXX','PLACEHOLDER')
class Auditor:
    def __init__(self,root):
        self.root=Path(root);self.py=[];self.ts=[];self.md=[];self.todos=[];self.large=[];self.bare=[];self.globals=[];self.classes=defaultdict(list);self.funcs=defaultdict(list)
    def walk(self):
        for dp,dn,fn in os.walk(self.root):
            dn[:]=[d for d in dn if d not in IGNORE]
            for f in fn:
                p=Path(dp)/f
                if p.suffix=='.py': self.py.append(p)
                elif p.suffix in('.ts','.tsx'): self.ts.append(p)
                elif p.suffix=='.md': self.md.append(p)
    def scan(self):
        for p in self.py:
            try: txt=p.read_text(encoding='utf-8',errors='ignore');tree=ast.parse(txt)
            except: continue
            if len(txt.splitlines())>500:self.large.append(str(p.relative_to(self.root)))
            for i,l in enumerate(txt.splitlines(),1):
                if any(w in l for w in TODOS): self.todos.append((str(p.relative_to(self.root)),i,l.strip()))
            for parent in ast.walk(tree):
                for c in ast.iter_child_nodes(parent): c.parent=parent
            for n in ast.walk(tree):
                if isinstance(n,ast.ClassDef): self.classes[n.name].append(str(p.relative_to(self.root)))
                elif isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)): self.funcs[n.name].append(str(p.relative_to(self.root)))
                elif isinstance(n,ast.ExceptHandler) and n.type is None: self.bare.append(str(p.relative_to(self.root)))
                elif isinstance(n,ast.Assign) and isinstance(getattr(n,'parent',None),ast.Module):
                    for t in n.targets:
                        if isinstance(t,ast.Name) and isinstance(n.value,(ast.List,ast.Dict,ast.Set)):
                            self.globals.append((str(p.relative_to(self.root)),t.id))
    def report(self):
        r=self.root/'reports';r.mkdir(exist_ok=True)
        data={
            'python_files':len(self.py),
            'typescript_files':len(self.ts),
            'markdown_files':len(self.md),
            'todos':self.todos,
            'bare_except':self.bare,
            'mutable_globals':self.globals,
            'duplicate_classes':{k:v for k,v in self.classes.items() if len(v)>1},
            'duplicate_functions':{k:v for k,v in self.funcs.items() if len(v)>1},
            'large_files':self.large
        }
        (r/'stabilization.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
        score=max(0,100-len(self.todos)//10-len(self.bare)-len(self.globals))
        md=f"# Repository Stabilization Report\n\nScore: **{score}/100**\n\nPython Files: {len(self.py)}\nTypeScript Files: {len(self.ts)}\nMarkdown Files: {len(self.md)}\n\n## Large Files\n"
        md+="\n".join("- "+x for x in self.large)
        md+="\n\n## TODO Inventory\n"
        md+="\n".join(f"- {f}:{ln} {t}" for f,ln,t in self.todos[:500])
        (r/'REPOSITORY_STABILIZATION_REPORT.md').write_text(md,encoding='utf-8')
        print('Done:',r)
if __name__=='__main__':
    root=sys.argv[1] if len(sys.argv)>1 else os.getcwd()
    a=Auditor(root);a.walk();a.scan();a.report()
