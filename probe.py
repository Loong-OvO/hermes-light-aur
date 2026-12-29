import os, json, tempfile
from pathlib import Path
from check import metadata, render, compare, run, AUR, pkgver

data, _ = metadata()
new = render(data)
with tempfile.TemporaryDirectory() as wd:
    run('git', 'clone', '--depth=1', '--branch=master', AUR, wd)
    old = (Path(wd)/'PKGBUILD').read_text()
    compare(old, new)
    tip = run('git', 'rev-parse', 'HEAD', cwd=wd)
last = Path('reports/latest.json')
prior = json.loads(last.read_text()) if last.exists() else {}
full = (os.getenv('PERIODIC') != '37 2,8,14,20 * * *' or
        prior.get('aur_commit') != tip or prior.get('version') != pkgver(new) or
        any(prior.get(k) != v for k,v in data.items()) or
        'Verification failed' in Path('README.md').read_text())
print('full=yes' if full else 'full=no')
