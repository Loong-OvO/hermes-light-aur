#!/usr/bin/python
"""Validate both official Light artifacts. Never run the downloaded AppImages."""
import base64, datetime, hashlib, json, os, re, shutil, subprocess as sp, sys, tempfile
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
NAME = 'hermes-light-canary-bin'
AUR = f'https://aur.archlinux.org/{NAME}.git'
UP = 'https://github.com/NousResearch/hermes-agent.git'
HOST = 'https://hermes-assets.nousresearch.com'
LICENSE = '014b36185bae45ed5575d3c2b1eb0937d6bb8b647052bd2509a220242a39c56994d2c032b8924e3b81aab4475c15939e8247e9fff8233e33ccc289d953f2587b'
ARCHES = {'x86_64': ('x86_64', '', 62), 'aarch64': ('arm64', '-arm64', 183)}

def require(ok, why):
    if not ok:
        raise SystemExit('Stopped: ' + why)

def run(*args, cwd=None, timeout=180):
    return sp.check_output(args, cwd=cwd, timeout=timeout).decode().strip()

def get(url, limit, dest=None):
    args = ['curl', '-q', '--proto', '=https', '-fsSL', '--connect-timeout', '15',
            '--retry', '3', '--retry-max-time', '300', '--max-time', '240',
            '--max-filesize', str(limit), url]
    if dest:
        sp.run(args + ['-o', dest], check=True)
    else:
        return sp.check_output(args)

def metadata():
    files = {}
    data = {'license': LICENSE}
    for arch, (cpu, suffix, machine) in ARCHES.items():
        doc = yaml.safe_load(get(HOST + '/releases/linux/light/canary/canary-linux' + suffix + '.yml', 65536))
        version = doc['version']
        m = re.fullmatch(r'([0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4})\+canary\.([0-9]{8}T[0-9]{6}Z)', version)
        require(m, 'unknown version format')
        base, stamp = m.groups()
        datetime.datetime.strptime(stamp, '%Y%m%dT%H%M%SZ')
        require(data.setdefault('base', base) == base and data.setdefault('stamp', stamp) == stamp, 'release mismatch')
        tag = f'canary.{stamp}-v{base}'
        name = f'HermesLight-{base}_canary.{stamp}-linux-{cpu}.AppImage'
        path = f'/releases/tag/{tag}/{name}'
        f, = doc['files']
        require(doc['path'] == f['url'] == path and doc['sha512'] == f['sha512'], 'feed path/hash mismatch')
        digest = base64.b64decode(f['sha512'], validate=True)
        require(len(digest) == 64 and 30_000_000 < f['size'] < 450_000_000, 'invalid hash or size')
        files[arch] = (path, f['size'], machine)
        data['sha_' + arch] = digest.hex()
    ref = 'refs/tags/' + tag
    if '--api' in sys.argv:
        # Query only this ref from CI rather than advertising all upstream refs.
        api = 'https://api.github.com/repos/NousResearch/hermes-agent/git/'
        tagref = json.loads(get(api + 'ref/tags/' + tag, 65536))
        require(tagref['ref'] == ref, 'unexpected tag')
        obj = tagref['object']
        if obj['type'] == 'tag':
            require(re.fullmatch('[0-9a-f]{40}', obj['sha']), 'bad tag object')
            annotated = json.loads(get(api + 'tags/' + obj['sha'], 262144))
            require(annotated['tag'] == tag and annotated['sha'] == obj['sha'], 'bad annotated tag')
            obj = annotated['object']
        require(obj['type'] == 'commit', 'not a commit')
        data['commit'] = obj['sha']
    else:
        lines = run('git', 'ls-remote', '--exit-code', UP, ref, ref + '^{}').splitlines()
        refs = {r: h for h, r in (s.split() for s in lines)}
        data['commit'] = refs.get(ref + '^{}', refs[ref])
    require(re.fullmatch('[0-9a-f]{40}', data['commit']), 'bad upstream tag')
    data['date'] = stamp.replace('T', '').replace('Z', '')
    return data, files

def render(data):
    text = (ROOT / 'PKGBUILD.in').read_text()
    for k, v in data.items():
        text = text.replace('@' + k + '@', v)
    require(not re.search('@[a-z0-9_]+@', text), 'unresolved template')
    return text

def pkgver(text):
    return re.search(r'^pkgver=([0-9.]+\.r[0-9]{14})$', text, re.M)[1]

def compare(old, new):
    # These strictly numeric base versions always have three components.
    key = lambda s: tuple(map(int, re.findall('[0-9]+', pkgver(s))))
    cmp = (key(new) > key(old)) - (key(new) < key(old))
    require(cmp >= 0, 'upstream rollback')
    if cmp == 0:
        require(old == new, 'same version changed; review manually')
    else:
        clean = lambda s: re.sub(r'^(pkgver|_base|_stamp|_commit|sha512sums_x86_64|sha512sums_aarch64)=.*$', '', s, flags=re.M)
        require(clean(old) == clean(new), 'packaging changed; review manually')
    return cmp

def verify(data, files, tmp):
    commit = data['commit']
    license_data = get(f'https://raw.githubusercontent.com/NousResearch/hermes-agent/{commit}/LICENSE', 65536)
    require(hashlib.sha512(license_data).hexdigest() == LICENSE, 'license changed')
    (tmp / f'{NAME}-{commit}-LICENSE').write_bytes(license_data)
    for arch, (path, size, machine) in files.items():
        file = tmp / Path(path).name
        if not file.exists():
            get(HOST + path, size, file)
        require(file.stat().st_size == size, 'wrong artifact size')
        with file.open('rb') as fp:
            digest = hashlib.file_digest(fp, 'sha512').hexdigest()
            fp.seek(0)
            header = fp.read(24)
        require(digest == data['sha_' + arch], 'SHA512 mismatch')
        require(header[:6] == b'\x7fELF\x02\x01' and header[8:11] == b'AI\x02' and int.from_bytes(header[18:20],'little') == machine, 'wrong platform')
        stamp = json.loads(run('7z', 'x', '-so', file, 'resources/install-stamp.json'))
        tag = f"canary.{data['stamp']}-v{data['base']}"
        require(stamp['commit'] == commit and stamp['payload'] == 'light' and stamp['tag'] == tag and stamp['dirty'] is False and stamp['source'] == 'ci' and stamp['updateMechanism'] == 'electron-updater', 'unexpected build stamp')
        listing = run('7z', 'l', '-ba', file)
        require('agent-payload' not in listing and 'Hermes Light Canary' in listing, 'unexpected payload')
        print(arch, 'verified', digest, flush=True)

def srcinfo(folder):
    return sp.check_output(['makepkg', '--printsrcinfo'], cwd=folder)

def repack(arch, tmp, output):
    work = tmp / arch
    work.mkdir()
    shutil.copyfile(output / 'PKGBUILD', work / 'PKGBUILD')
    config = work / 'makepkg.conf'
    config.write_text(Path('/etc/makepkg.conf').read_text() + f'\nCARCH={arch}\nSRCDEST="{tmp}"\nPKGEXT=.pkg.tar.zst\n')
    cmd = ['makepkg', '--config', str(config), '--nodeps', '--noconfirm']
    sp.run(cmd, cwd=work, check=True, timeout=420)
    pkg, = work.glob('*.pkg.tar.zst')
    require(f'-{arch}.pkg.' in pkg.name, 'wrong package architecture')
    root = work / 'tree'
    root.mkdir()
    sp.run(['bsdtar', '-xf', pkg, '-C', root], check=True)
    exe = root / 'opt/hermes-light-canary/Hermes Light Canary'
    with exe.open('rb') as fp:
        require(int.from_bytes(fp.read(20)[18:20], 'little') == ARCHES[arch][2], 'invalid packaged ELF')
    require(os.access(exe, os.X_OK) and (root / 'usr/bin/hermes-light-canary').readlink().as_posix() == '/opt/hermes-light-canary/Hermes Light Canary', 'bad launcher')
    require(not (exe.parent / 'resources/app-update.yml').exists() and json.loads((exe.parent / 'resources/install-stamp.json').read_text())['updateMechanism'] == 'external', 'update ownership')
    sp.run(['desktop-file-validate', *list((root / 'usr/share/applications').glob('*.desktop'))], check=True)
    print('repacked', pkg.name, flush=True)

if __name__ == '__main__':
    data, files = metadata()
    candidate = render(data)
    output = ROOT / 'out'
    output.mkdir(exist_ok=True)
    arch = os.uname().machine
    with tempfile.TemporaryDirectory(dir=ROOT) as wd:
        tmp = Path(wd)
        run('git', 'clone', '--depth=1', '--branch=master', AUR, tmp / 'aur')
        old = (tmp / 'aur/PKGBUILD').read_text()
        changed = compare(old, candidate)
        (output / 'PKGBUILD').write_text(candidate)
        (output / '.SRCINFO').write_bytes(srcinfo(output))
        verify(data, {arch: files[arch]}, tmp)
        repack(arch, tmp, output)
        pkg, = (tmp / arch).glob('*.pkg.tar.zst')
        shutil.move(pkg, ROOT / 'test.pkg.tar.zst')
        report = dict(data, version=pkgver(candidate), changed=bool(changed), previous=pkgver(old),
                      prior=run('git','rev-parse','HEAD',cwd=tmp / 'aur'))
        (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
