import argparse
from pathlib import Path
from knowledge_base.build import build
from knowledge_base.retrieve import search, project_facts

p=argparse.ArgumentParser()
s=p.add_subparsers(dest="cmd",required=True)
b=s.add_parser("build"); b.add_argument("--data-dir",required=True); b.add_argument("--db-path",default="database/urbannest.db"); b.add_argument("--qdrant-dir",default="database/qdrant")
q=s.add_parser("search"); q.add_argument("--qdrant-dir",default="database/qdrant"); q.add_argument("--query",required=True); q.add_argument("--limit",type=int,default=5)
f=s.add_parser("property"); f.add_argument("--db-path",default="database/urbannest.db"); f.add_argument("--project",required=True)
a=p.parse_args()
if a.cmd=="build": print(build(Path(a.data_dir),Path(a.db_path),Path(a.qdrant_dir)))
elif a.cmd=="search":
    for h in search(Path(a.qdrant_dir),a.query,a.limit): print(f"\\n{h['score']:.3f} | {h['source_file']} p.{h['page']}\\n{h['text']}")
else: print(project_facts(Path(a.db_path),a.project))
