"""Restore MRV recovery assets without satellite acquisition."""
import argparse,hashlib,json,gzip,sqlite3,subprocess,shutil,tempfile,os,re
from pathlib import Path
from contextlib import closing
TAGS=('mrv-historical-recovery','mrv-native-recovery-2026-09-12','mrv-territorial-recovery')
def gh(*args):
    return subprocess.check_output(['gh',*args])
def restore(repo,dest,tags=TAGS):
    dest.mkdir(parents=True,exist_ok=True)
    for tag in tags:
        release=json.loads(gh('release','view',tag,'--repo',repo,'--json','assets'))
        names={a['name'] for a in release['assets']}
        for name in sorted(n for n in names if n.endswith('.json')):
            stem=name[:-5]
            parts=sorted(n for n in names if n.startswith(stem+'.sqlite.gz.part-') or n.startswith(stem+'.sql.gz.part-'))
            if not parts:
                parts=[n for n in (stem+'.sqlite.gz',stem+'.sql.gz',stem+'.gz') if n in names]
            if not parts: raise ValueError(f'No archive for {tag}/{name}')
            with tempfile.TemporaryDirectory(dir=dest) as tmp:
                d=Path(tmp)
                for asset in [name,*parts]:
                    subprocess.run(['gh','release','download',tag,'--repo',repo,'--pattern',asset,'--dir',tmp],check=True)
                manifest=json.loads((d/name).read_text())
                expected=manifest.get('SHA') or manifest.get('sha256') or manifest.get('sqlite_sha256') or manifest.get('raw_sha256')
                if not isinstance(expected,str) or not re.fullmatch('[a-f0-9]{64}',expected): raise ValueError(f'Unknown manifest hash: {name}')
                combined=d/'combined.gz'
                with combined.open('wb') as out:
                    for part in parts:
                        with (d/part).open('rb') as inp: shutil.copyfileobj(inp,out)
                        (d/part).unlink()
                p=d/'native.sqlite'
                with gzip.open(combined,'rb') as inp,p.open('wb') as out: shutil.copyfileobj(inp,out)
                with p.open('rb') as f: actual=hashlib.file_digest(f,'sha256').hexdigest()
                if actual!=expected: raise ValueError(f'Hash mismatch {name}')
                with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as db:
                    if db.execute('pragma integrity_check').fetchall()!=[('ok',)]: raise ValueError(name)
                target=dest/f'{tag}-{stem}.sqlite'
                if target.exists():
                    with target.open('rb') as f:
                        if hashlib.file_digest(f,'sha256').hexdigest()!=expected: raise ValueError(target)
                else: os.replace(p,target)
                print('VERIFIED',target,flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--repo',default='CarlosVargasM/DeltaX-MRV')
    ap.add_argument('--dest',type=Path,required=True)
    ap.add_argument('--tag',nargs='+',default=TAGS,help='releases to restore; the Copernicus variables are in mrv-copernicus-integral')
    a=ap.parse_args()
    restore(a.repo,a.dest.resolve(),a.tag)
