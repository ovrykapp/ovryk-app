"""Contrôle statique de index.html : fonctions appelées mais jamais définies, et identifiants getElementById sans HTML.
Référence attendue : ['File', 'IntersectionObserver', 'TextEncoder'] (globaux du navigateur) puis « ids JS sans HTML: [] ».
Usage : python3 undef.py   (depuis la racine du dépôt)"""
import os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import re,sys
s=open('index.html',encoding='utf-8').read()
js=max(re.findall(r'<script>(.*?)</script>',s,re.S),key=len)
js=re.sub(r'/\*.*?\*/','',js,flags=re.S)
js=re.sub(r'(?m)^\s*//.*$','',js)
js=re.sub(r"'(?:\\.|[^'\\\n])*'",'""',js)
js=re.sub(r'"(?:\\.|[^"\\\n])*"','""',js)
defined=set(re.findall(r'\bfunction\s+([A-Za-z_$][\w$]*)',js))|set(re.findall(r'\bvar\s+([A-Za-z_$][\w$]*)',js))|set(re.findall(r'\b(?:let|const)\s+([A-Za-z_$][\w$]*)',js))
for m in re.finditer(r'\bvar\s+([^;=]+?)\s*(?:=|;)',js): pass
params=set()
for m in re.finditer(r'function\s*[\w$]*\s*\(([^)]*)\)',js):
    for x in m.group(1).split(','): params.add(x.strip())
kw={'if','for','while','switch','catch','function','return','typeof','new','else','do','throw','in','of','void','delete','try'}
builtin={'Math','Object','Array','Date','JSON','String','Number','Boolean','parseInt','parseFloat','isNaN','isFinite','setTimeout','clearTimeout','setInterval','clearInterval','requestAnimationFrame','cancelAnimationFrame','Error','Promise','Event','Blob','URL','Request','Set','Map','encodeURIComponent','decodeURIComponent','fetch','Intl','RegExp','TypeError','confirm','alert','AbortController','FileReader','Uint8Array','getComputedStyle','matchMedia','structuredClone','navigator','indexedDB','escape','unescape','Symbol'}
called=set(re.findall(r'(?<![.\w$])([A-Za-z_$][\w$]*)\s*\(',js))
unk=sorted(c for c in called if c not in defined and c not in params and c not in kw and c not in builtin)
print(unk)
# ids référencés dans le JS mais absents du HTML
html=s
ids_html=set(re.findall(r'\bid="([^"]+)"',html))
ids_js=set(re.findall(r"getElementById\('([^']+)'\)",js))
print("ids JS sans HTML:",sorted(i for i in ids_js if i not in ids_html))
import sys as _sys
_ids_missing = sorted(i for i in ids_js if i not in ids_html)
if unk == ['File', 'IntersectionObserver', 'TextEncoder'] and not _ids_missing:
    print('UNDEF_OK')
else:
    print('UNDEF_FAIL'); _sys.exit(1)
