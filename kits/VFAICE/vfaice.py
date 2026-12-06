#!/usr/bin/env python3
"""Optional offline workbench. Never accesses vFlip or executes supplied scripts."""
import argparse,json,math,sys
from pathlib import Path
from VFAICE_CORE.native_acceptance import audit_acceptance
from VFAICE_CORE.canon import audit_canon
from VFAICE_CORE import __version__
from VFAICE_CORE.editor import audit,inspect_bundle
from VFAICE_CORE.native import audit_native
from VFAICE_CORE.chapters import audit_chapter_plan
from VFAICE_CORE.world_workflow import review_world, compare_world
from VFAICE_CORE.lorebook_workflow import review_lorebook, compare_lorebook, probe_lorebook
from VFAICE_CORE.character_workflow import review_character, compare_character, editor_fields
from VFAICE_CORE.persona_workflow import review_persona,compare_persona,persona_fields
from VFAICE_CORE.review_metrics import scorecard,context_budget
from VFAICE_CORE.evidence_review import checklist,evidence_review
from VFAICE_CORE.trace_audit import audit_trace,read_long_trace,read_long_comparison
from VFAICE_CORE.script_lab import audit_script_trace,make_script_lab
from VFAICE_CORE.script_design import audit_script_design
from VFAICE_CORE.collection import audit_collection,load_collection_files
from VFAICE_CORE.revision import fingerprint,prepare_revision,verify_revision
from VFAICE_CORE.structure import prepare_structure,verify_structure
from VFAICE_CORE.merge import prepare_merge,verify_merge,load_merge_files
from VFAICE_CORE.batch import prepare_batch,verify_batch,write_batch,load_batch_files
from VFAICE_CORE.dialogue_naturalness import check_dialogue_revision

def load(p):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d: raise ValueError('Duplicate JSON object key')
            d[k]=v
        return d
    def number(x):
        v=float(x)
        if not math.isfinite(v):raise ValueError('Nonfinite number')
        return v
    def invalid(x):raise ValueError('Nonfinite number')
    return json.loads(Path(p).read_text(encoding='utf-8-sig'),object_pairs_hook=pairs,parse_float=number,parse_constant=invalid)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--version',action='version',version=__version__)
    sp=p.add_subparsers(dest='command',required=True)
    for name in ('audit','audit-native','audit-bundle','scorecard','context-budget','audit-trace','trace-long','trace-long-compare','check-dialogue','review-character','compare-character','editor-fields','review-persona','compare-persona','persona-fields','review-world','compare-world','review-lorebook','compare-lorebook','probe-lorebook','audit-chapter-plan','audit-script-trace','audit-script-design','audit-collection','evidence-review','audit-acceptance','audit-canon'):
        q=sp.add_parser(name);q.add_argument('file')
    q=sp.add_parser('review-checklist');q.add_argument('kind')
    sp.add_parser('script-lab',help='Emit a synthetic native lorebook for private testing')
    q=sp.add_parser('native-fingerprint');q.add_argument('file')
    for name in ('revise-native','verify-native-revision','restructure-lorebook','verify-lorebook-structure'):
        q=sp.add_parser(name);q.add_argument('file');q.add_argument('plan');q.add_argument('candidate')
    for name in ('merge-lorebooks','verify-lorebook-merge'):
        q=sp.add_parser(name);q.add_argument('file',help='Merge plan with explicit relative source paths');q.add_argument('candidate')
    for name in ('revise-batch','verify-batch'):
        q=sp.add_parser(name);q.add_argument('file',help='Native batch plan');q.add_argument('candidate',help='ZIP of native JSON only')
    a=p.parse_args(argv)
    try:
        if a.command=='review-checklist':
            print(json.dumps(checklist(a.kind),ensure_ascii=False,indent=2));return 0
        if a.command=='script-lab':
            print(json.dumps(make_script_lab(),ensure_ascii=False,indent=2,allow_nan=False));return 0
        if a.command in ('trace-long','trace-long-compare'):
            print(json.dumps((read_long_trace if a.command=='trace-long' else read_long_comparison)(a.file),ensure_ascii=False,indent=2,allow_nan=False));return 0
        d=load(a.file)
        if a.command in ('revise-batch','verify-batch'):
            batch=load_batch_files(d,a.file,load)
            if a.command=='revise-batch':
                r,candidates=prepare_batch(batch)
                if candidates is not None:write_batch(candidates,a.candidate)
            else:r=verify_batch(batch,a.candidate)
        elif a.command in ('merge-lorebooks','verify-lorebook-merge'):
            books=load_merge_files(d,a.file,load)
            if a.command=='merge-lorebooks':
                r,candidate=prepare_merge(books,d)
                if candidate is not None:
                    payload=json.dumps(candidate,ensure_ascii=True,indent=2,allow_nan=False)+'\n'
                    with Path(a.candidate).open('x',encoding='utf-8') as out:out.write(payload)
            else:r=verify_merge(books,d,load(a.candidate))
        elif a.command=='native-fingerprint': r={'status':'reviewable','source_sha256':fingerprint(d)}
        elif a.command in ('revise-native','restructure-lorebook'):
            prepare=prepare_revision if a.command=='revise-native' else prepare_structure
            r,candidate=prepare(d,load(a.plan))
            if candidate is not None:
                payload=json.dumps(candidate,ensure_ascii=True,indent=2,allow_nan=False)+'\n'
                with Path(a.candidate).open('x',encoding='utf-8') as out:out.write(payload)
        elif a.command=='verify-native-revision':r=verify_revision(d,load(a.plan),load(a.candidate))
        elif a.command=='verify-lorebook-structure':r=verify_structure(d,load(a.plan),load(a.candidate))
        elif a.command=='audit': r=audit(d)
        elif a.command=='audit-native':r=audit_native(d)
        elif a.command=='audit-chapter-plan':r=audit_chapter_plan(d)
        elif a.command=='review-lorebook':r=review_lorebook(d)
        elif a.command=='compare-lorebook':r=compare_lorebook(**d)
        elif a.command=='probe-lorebook':r=probe_lorebook(**d)
        elif a.command=='review-world':r=review_world(d)
        elif a.command=='compare-world':r=compare_world(**d)
        elif a.command=='review-character':r=review_character(d)
        elif a.command=='compare-character':r=compare_character(**d)
        elif a.command=='editor-fields':r=editor_fields(d)
        elif a.command=='review-persona':r=review_persona(d)
        elif a.command=='compare-persona':r=compare_persona(**d)
        elif a.command=='persona-fields':r=persona_fields(d)
        elif a.command=='audit-bundle': r=inspect_bundle(d)
        elif a.command=='audit-script-trace':r=audit_script_trace(d)
        elif a.command=='audit-script-design':r=audit_script_design(d)
        elif a.command=='audit-collection':r=audit_collection(load_collection_files(d,a.file,load))
        elif a.command=='audit-trace': r=audit_trace(d)
        elif a.command=='scorecard':r=scorecard(**d)
        elif a.command=='evidence-review':r=evidence_review(**d)
        elif a.command=='audit-acceptance':r=audit_acceptance(d)
        elif a.command=='audit-canon':r=audit_canon(d)
        elif a.command=='context-budget':r=context_budget(**d)
        else:r=check_dialogue_revision(**d)
        print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))
        return 2 if r.get('status')=='blocked' or r.get('valid') is False else 0
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError) as e:
        print(json.dumps({'status':'invalid','error_type':type(e).__name__}),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
