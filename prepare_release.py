"""Reconstruct from trusted templates; never execute a recipe from CI artifacts."""
import os, json, subprocess as sp
from pathlib import Path
from check import metadata, render, compare, require, pkgver, run, ARCHES, AUR

work = Path(os.environ['RUNNER_TEMP'])/'candidate'
work.mkdir()
data, _ = metadata()
recipe = render(data)
(work/'PKGBUILD').write_text(recipe)
# This container has no network, credential, or writable mount.
info = sp.check_output(['docker','run','--rm','--network=none','--user','nobody',
    '-e','HOME=/tmp','-v',f'{work}:/pkg:ro','-w','/pkg','archlinux:base-devel',
    'bash','-ec','cd /tmp; cp /pkg/PKGBUILD .; makepkg --printsrcinfo'])
repo = work/'aur'
run('git','clone','--depth=1','--branch=master', AUR,repo)
def git(*args):
    return run('git',*args,cwd=repo)
require(set(git('ls-files').splitlines())=={'PKGBUILD','.SRCINFO'},'unexpected AUR files')
for name in ['PKGBUILD','.SRCINFO']:
    require(not (repo/name).is_symlink(),'unexpected symlink')
prior = git('rev-parse','HEAD')
for arch in ARCHES:
    src = Path('input')/arch
    report = json.loads((src/'report.json').read_text())
    require(report['prior']==prior and all(report[k]==v for k,v in data.items()),'stale verification')
    require((src/'PKGBUILD').read_bytes()==recipe.encode() and (src/'.SRCINFO').read_bytes()==info,'recipe mismatch')
changed = compare((repo/'PKGBUILD').read_text(), recipe)
if changed:
    (repo/'PKGBUILD').write_text(recipe)
    (repo/'.SRCINFO').write_bytes(info)
    git('add','--','PKGBUILD','.SRCINFO')
    git('diff','--cached','--check')
    git('-c','user.name=Loong-OvO','-c','user.email=112679489+Loong-OvO@users.noreply.github.com',
        'commit','-m','Update Hermes Light Canary to '+pkgver(recipe))
    print('Candidate prepared:',pkgver(recipe),git('rev-parse','HEAD'))
else:
    require((repo/'.SRCINFO').read_bytes()==info,'metadata drift')
with open(os.environ['GITHUB_OUTPUT'],'a') as out:
    print('changed='+str(bool(changed)).lower(),file=out)
