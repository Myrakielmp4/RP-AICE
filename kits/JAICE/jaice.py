"""Optional host-side access to JAICE verification tools. No installation needed."""
import argparse, json
from pathlib import Path
from JAICE_CORE import __version__
from JAICE_CORE.workspace import Workspace
from JAICE_CORE.tools import registry
from JAICE_CORE.doctor import doctor
from JAICE_CORE.chat_save import pack_request as chat_pack,unpack_request as chat_unpack
from JAICE_CORE.chat_adapter import adapter as chat_extra
from JAICE_CORE.game_save import create as save_create,restore as save_restore,strict_read as save_read
from JAICE_CORE.save_adapter import adapter as save_adapter

def main(argv=None):
    p=argparse.ArgumentParser(description="JAICE assistant-side content checks")
    p.add_argument("--workspace", default=None, help="Directory of content under review, not the JAICE package")
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("version","doctor","specs","benchmark","reference-parity","template-crash","scan","health","clones"):sub.add_parser(name)
    for name in ("inspect","read","find","hybrid-audit","trace-audit","trace-long","trace-long-compare"):
        c=sub.add_parser(name);c.add_argument("target")
    c=sub.add_parser("call");c.add_argument("name");c.add_argument("args",nargs="?",default="{}")
    for name in ("save-create","save-restore","save-adapter","save-chat-pack","save-chat-unpack","save-chat-adapter"):
        sub.add_parser(name).add_argument("input",type=Path)
    sub.add_parser("review-checklist").add_argument("kind")
    sub.add_parser("evidence-review").add_argument("input",type=Path)
    a=p.parse_args(argv)
    if a.command=="version":out={"version":__version__}
    elif a.command=="doctor":out=doctor()
    elif a.command in ("review-checklist","evidence-review"):
        from JAICE_CORE.evidence_review import checklist,evidence_review
        try:
            if a.command=="review-checklist":out=checklist(a.kind)
            else:
                if not a.input.is_file() or a.input.stat().st_size>16*1024*1024:raise ValueError("Expected a regular evidence worksheet up to 16 MiB")
                out=evidence_review(**save_read(a.input.read_text(encoding="utf-8-sig")))
        except (ValueError,TypeError,OSError) as e:out={"success":False,"error":str(e)}
    elif a.command in ("save-create","save-restore","save-adapter","save-chat-pack","save-chat-unpack","save-chat-adapter"):
        try:out={"save-create":save_create,"save-restore":save_restore,"save-adapter":save_adapter,"save-chat-pack":chat_pack,"save-chat-unpack":chat_unpack,"save-chat-adapter":chat_extra}[a.command](save_read(a.input.read_text(encoding="utf-8-sig")))
        except (ValueError,TypeError,OSError) as e:out={"success":False,"error":str(e)}
    else:
        reg=registry(Workspace(Path(a.workspace or Path.cwd())))
        if a.command=="specs":out=reg.specs()
        elif a.command=="call":out=reg.call(a.name,json.loads(a.args))
        else:
            mapping={"reference-parity":"reference_parity","template-crash":"template_crash_test","hybrid-audit":"hybrid_audit","trace-audit":"trace_audit","trace-long":"trace_long","trace-long-compare":"trace_long_compare"}
            args={"query" if a.command=="find" else "path":a.target} if hasattr(a,"target") else {}
            out=reg.call(mapping.get(a.command,a.command),args)
    print(json.dumps(out,ensure_ascii=False,indent=2))
    return 1 if isinstance(out,dict) and out.get("success") is False else 0

if __name__=="__main__":raise SystemExit(main())
