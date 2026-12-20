"""Restore selected upstream Codex skills without overwriting existing folders."""
from pathlib import Path
import json, os, subprocess, sys
root=Path(__file__).resolve().parent/'Skills'
items=json.loads((root/'upstream.json').read_text())
installer=Path(os.getenv('CODEX_HOME',Path.home()/'.codex'))/'skills/.system/skill-installer/scripts/install-skill-from-github.py'
if sys.argv[1:] in ([],['--list']):
 for key,v in items.items(): print(key,v['repo'],v['ref'][:10])
 sys.exit()
for key in sys.argv[1:]:
 if key not in items: sys.exit('Unknown skill: '+key)
 if os.path.lexists(root/key): print('Already exists:',key);continue
 v=items[key]
 subprocess.run([sys.executable,str(installer),'--repo',v['repo'],'--ref',v['ref'],'--path',v['path'],'--name',key,'--dest',str(root),'--method','download'],check=True)
