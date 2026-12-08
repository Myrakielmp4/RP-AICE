"""Optional host-only RedLine editorial checks."""
import argparse,json
from pathlib import Path
from native import audit,strict_load
from review_metrics import scorecard
from information_retention import audit as conservation
from editorial_revision import apply_revision

VERSION=(Path(__file__).resolve().parent/'VERSION.txt').read_text(encoding='utf-8').splitlines()[0].removeprefix('V ')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest='command',required=True)
    subs.add_parser('version')
    for command in ('audit','scorecard','conservation','revise'):
        q=subs.add_parser(command);q.add_argument('input',type=Path)
        if command=='audit':q.add_argument('--counts',type=Path)
    a=p.parse_args()
    def read(path):
        if path.stat().st_size>8*1024*1024:raise ValueError('Local input bound: 8 MiB')
        return strict_load(path.read_text(encoding='utf-8-sig'))
    try:
        if a.command=='version':r={'version':VERSION,'platform':'RedLine'}
        else:
            data=read(a.input)
            if a.command=='audit':r=audit(data,read(a.counts) if a.counts else None)
            elif a.command=='scorecard':r=scorecard(**data)
            elif a.command=='conservation':r=conservation(data)
            else:r=apply_revision(data)
        print(json.dumps(r,ensure_ascii=True,indent=2,allow_nan=False))
        return 1 if a.command=='audit' and (not r['structure_valid'] or any(x['status']=='over' for x in r['token_budgets'].values())) else 0
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError) as e:
        print(json.dumps({'error':str(e),'native_verified':False}));return 1
if __name__=='__main__':raise SystemExit(main())
