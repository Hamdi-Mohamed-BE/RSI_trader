"""Rebuild only the Current14 Checksums + embedded payload of current14_orb05.bat (Build-Package.py's own payload code), keeping the committed
Install-Portfolio.ps1 / Installer-Helpers.ps1 (weekend flat, stop-first wiring). Needed because Build-Package regenerates the installer without the later wiring."""
import hashlib, json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent / 'Current14 Plus ORB05 Portfolio 2026-10-08'
src = (R / 'Build-Package.py').read_text(encoding='utf-8')
ns = {'__file__': str(R / 'Build-Package.py')}; exec(src.split('def main():')[0].replace("if __name__=='__main__':main()", ''), ns)
body = src.split("    save(R/'Checksums.json',hashes)\n", 1)[1].split("\nif __name__", 1)[0]
p = json.loads((R / 'Package.json').read_text(encoding='utf-8-sig')); ck = json.loads((R / 'Checksums.json').read_text(encoding='utf-8-sig'))
hashes = {k: ns['sha'](R / k) for k in ck}; ns['save'](R / 'Checksums.json', hashes)
ns.update(hashes=hashes, original=p['original_hashes'], count=len(p['entries']), orbs=p['orb_keys'], args=type('A', (), {'no_compile': True})())
exec('\n'.join(l[4:] for l in body.splitlines()), ns)
