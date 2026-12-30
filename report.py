"""Only publish bounded, validated data from the two unprivileged test jobs."""
import datetime as dt
import os, re, json, sys, hashlib
from pathlib import Path
from check import metadata, render, pkgver, require, ARCHES, HOST, AUR, NAME, run

report = Path('reports')
report.mkdir(exist_ok=True)
readme = Path('README.md')
marker = '<!-- status -->'
start, _, end = readme.read_text().split(marker)
now = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
url = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
last = report/'latest.json'
old = json.loads(last.read_text()) if last.exists() else {}
if '--failed' in sys.argv:
    status = f'**Verification failed** | [{now}]({url}). Last successful results below are historical.'
    (report/'attempt.md').write_text(status+'\n')
else:
    data, files = metadata()
    recipe = render(data)
    version = pkgver(recipe)
    a, b = [Path('input')/x for x in ARCHES]
    for f in ['PKGBUILD','.SRCINFO','report.json']:
        require((a/f).read_bytes()==(b/f).read_bytes(), f'different results: {f}')
    require((a/'PKGBUILD').read_text()==recipe, 'stale or modified recipe')
    r = json.loads((a/'report.json').read_text())
    require(all(r[k]==v for k,v in data.items()),'metadata changed')
    tip = run('git','ls-remote',AUR,'refs/heads/master').split()[0]
    published = os.getenv('PUBLISHED')
    require((published or r['prior'])==tip and re.fullmatch('[a-f0-9]{40}', tip),'AUR moved')
    previous = r['previous']
    require(re.fullmatch(r'[0-9.]+\.r\d{14}',previous),'bad version')
    state = 'already on AUR' if previous==version else 'verified candidate, not published'
    if published:
        state = 'published and verified on AUR'
        previous = version
    status = f'**{version}-1** | {state} | [tested {now}]({url})'
    out = Path('packages')/NAME
    out.mkdir(exist_ok=True)
    (out/'PKGBUILD').write_text(recipe)
    info=(a/'.SRCINFO').read_text()
    require(len(info)<16000 and info.startswith('pkgbase = '+NAME) and f'pkgver = {version}\n' in info,'bad .SRCINFO')
    (out/'.SRCINFO').write_text(info)
    summary = dict(data,version=version,aur=previous,aur_commit=tip,checked=now,run=url,state=state,platforms={})
    lines = ['# Latest successful Canary test',status, f'AUR at check: `{previous}-1` | `{tip}`',
             f"[Upstream source](https://github.com/NousResearch/hermes-agent/commit/{data['commit']}) | `{data['commit']}`",
             'Both targets passed checksum, ELF, stamp, repack, installation, launcher, desktop, icon, library and Xvfb frame checks. This does not test a live Gateway.']
    for arch, (path, _, _) in files.items():
        src=Path('input')/arch
        image=(src/'window.webp').read_bytes()
        require(image[:4]==b'RIFF' and image[8:12]==b'WEBP' and len(image)<2000000,'bad screenshot')
        versions=(src/'versions.txt').read_text().strip()
        require(len(versions)<1024 and re.fullmatch(r'[a-zA-Z0-9 .:_+@~\n-]+',versions),'bad package list')
        (report/(arch+'.webp')).write_bytes(image)
        summary['platforms'][arch]=dict(url=HOST+path,packages=versions.splitlines(),image_sha256=hashlib.sha256(image).hexdigest())
        lines += [f'## {arch}',f'[AppImage]({HOST+path}) | SHA-512: `{data["sha_"+arch]}`',f'```text\n{versions}\n```',f'![{arch}]({arch}.webp)']
    last.write_text(json.dumps(summary,indent=2)+'\n')
    (report/'latest.md').write_text('\n\n'.join(lines)+'\n')
    (report/'attempt.md').write_text(status+'\n')
    old=summary
if old:
    status+='\n\n[Latest passing report](reports/latest.md) | [JSON](reports/latest.json) | [ARM screenshot](reports/aarch64.webp)\n\n![Last passing x86_64 smoke test](reports/x86_64.webp)'
readme.write_text(start+marker+'\n'+status+'\n'+marker+end)
