#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
from STAICE_CORE import __version__
from STAICE_CORE.native import load_json,inspect,card,world,migrate_v1
from STAICE_CORE.pngcard import embed,extract
from STAICE_CORE.cards import card_v3,convert,opening_matrix
from STAICE_CORE.worldinfo import embed_book,extract_book,audit_world,preview,preview_stack
from STAICE_CORE.review_metrics import scorecard,context_budget
from STAICE_CORE.evidence_review import checklist,evidence_review
from STAICE_CORE.narrative_semantics import detect_player_agency
from STAICE_CORE.dialogue_naturalness import check_dialogue_revision
from STAICE_CORE.trace_audit import audit_trace,read_long_trace,read_long_comparison
from STAICE_CORE.memory import audit_chat,make_checkpoint,check_checkpoint
from STAICE_CORE.regex_tools import build_regex,audit_regex,audit_pipeline,preview_regex
from STAICE_CORE.mechanics import audit_design,audit_case
from STAICE_CORE.prompts import audit_preset,audit_prompt_plan
from STAICE_CORE.batch import audit_batch
from STAICE_CORE.acceptance import audit_acceptance,compare_native
from STAICE_CORE.automation import build_qr,audit_qr,inspect_script,audit_links

def read(p):return load_json(Path(p).read_text(encoding='utf-8-sig'))
def write(p,b):
    with Path(p).open('xb') as f:f.write(b)
def output(obj,p=None):
    s=json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if p:write(p,s.encode())
    else:print(s,end='')
def main():
    a=argparse.ArgumentParser(description='STAICE optional host tools');a.add_argument('--version',action='version',version=__version__);sp=a.add_subparsers(dest='cmd',required=True)
    for name in ('inspect','build-card','build-card-v3','convert-card','build-world','migrate-v1','agency','opening-matrix','score','budget','trace','trace-long','trace-long-compare','extract-png','embed-png','dialogue','embed-world','extract-world','audit-world','preview-world','build-qr','audit-qr','audit-script','audit-automation','audit-chat','make-checkpoint','check-checkpoint','build-regex','audit-regex','audit-regex-pipeline','preview-regex','audit-mechanics','check-mechanic-case','audit-preset','audit-prompt-plan','audit-batch','audit-acceptance','compare-native','evidence-review','review-checklist'):
        p=sp.add_parser(name);p.add_argument('source')
        if name in ('build-card','build-card-v3','convert-card','build-world','migrate-v1','extract-png','embed-world','extract-world','build-qr','build-regex'):p.add_argument('output')
        if name=='embed-png':p.add_argument('card');p.add_argument('output');p.add_argument('--dual',action='store_true')
        if name=='convert-card':p.add_argument('--target',type=int,choices=(2,3),required=True);p.add_argument('--allow-loss',action='store_true')
        if name=='build-regex':p.add_argument('--allow-enable',action='store_true')
        if name=='check-mechanic-case':p.add_argument('observed');p.add_argument('--index',type=int,required=True)
        if name=='preview-regex':p.add_argument('text_file')
        if name=='build-qr':p.add_argument('--allow-auto',action='store_true')
        if name=='make-checkpoint':p.add_argument('state');p.add_argument('output')
        if name=='check-checkpoint':p.add_argument('chat');p.add_argument('--game',required=True);p.add_argument('--branch',required=True)
        if name=='dialogue':p.add_argument('revised')
        if name=='evidence-review':p.add_argument('--previous')
        if name=='compare-native':p.add_argument('after')
        if name=='embed-world':p.add_argument('--name',required=True);p.add_argument('--portable',action='store_true')
        if name=='preview-world':
            p.add_argument('messages');p.add_argument('--scan-depth',type=int,required=True);p.add_argument('--case-sensitive',action='store_true');p.add_argument('--whole-words',action='store_true')
            p.add_argument('--volume',action='store_true',help='Include original content character and UTF-8 byte counts')
            p.add_argument('--also-world',action='append',default=[],help='Explicit additional World Info source; repeat to compare attached scope')
    q=a.parse_args();c=q.cmd
    try:
        if c=='review-checklist':output(checklist(q.source))
        elif c=='inspect':
            path=Path(q.source)
            o=extract(path.read_bytes()) if path.suffix.lower()=='.png' else read(q.source)
            r=inspect(o);output(r);return 0 if r['valid'] else 2
        elif c=='embed-png':write(q.output,embed(Path(q.source).read_bytes(),read(q.card),dual=q.dual))
        elif c=='extract-png':output(extract(Path(q.source).read_bytes()),q.output)
        elif c=='dialogue':output(check_dialogue_revision(Path(q.source).read_text(),Path(q.revised).read_text()))
        elif c=='trace-long':output(read_long_trace(q.source))
        elif c=='trace-long-compare':output(read_long_comparison(q.source))
        elif c=='audit-chat':
            r=audit_chat(Path(q.source).read_text(encoding='utf-8-sig'));output(r);return 0 if r['valid'] else 2
        elif c=='make-checkpoint':output(make_checkpoint(Path(q.source).read_text(encoding='utf-8-sig'),**read(q.state)),q.output)
        elif c=='check-checkpoint':
            r=check_checkpoint(read(q.source),Path(q.chat).read_text(encoding='utf-8-sig'),game=q.game,branch=q.branch);output(r);return 0 if r['ready_for_review'] else 2
        elif c=='audit-script':output(inspect_script(Path(q.source).read_text(encoding='utf-8-sig')))
        else:
            o=read(q.source)
            if c=='audit-acceptance':
                r=audit_acceptance(o);output(r);return 0 if r['status']=='reported_complete' else 2
            if c=='compare-native':
                r=compare_native(o,read(q.after));output(r);return 0 if r['status']=='identical' else 2
            if c=='audit-batch':
                r=audit_batch(o);output(r);return 0 if r['valid'] else 2
            if c in ('audit-preset','audit-prompt-plan'):
                r=audit_preset(o) if c=='audit-preset' else audit_prompt_plan(o);output(r);return 0 if r['valid'] and r.get('status')!='overflow' else 2
            if c=='audit-mechanics':
                r=audit_design(o);output(r);return 0 if r['valid'] else 2
            if c=='check-mechanic-case':
                r=audit_case(o,q.index,read(q.observed));output(r);return 0 if r['match'] else 2
            if c=='build-regex':output(build_regex(o,allow_enable=q.allow_enable),q.output)
            if c in ('audit-regex','audit-regex-pipeline'):
                r=audit_regex(o) if c=='audit-regex' else audit_pipeline(o);output(r);return 0 if r['valid'] else 2
            if c=='preview-regex':output(preview_regex(o,Path(q.text_file).read_text(encoding='utf-8-sig')))
            if c=='build-qr':output(build_qr(o['name'],o['rows'],allow_auto=q.allow_auto),q.output)
            if c=='audit-qr':
                r=audit_qr(o);output(r);return 0 if r['valid'] else 2
            if c=='audit-automation':
                r=audit_links(o['sets'],o['worlds']);output(r);return 0 if r['valid'] else 2
            if c=='build-card':output(card(o),q.output)
            if c=='build-card-v3':output(card_v3(o),q.output)
            if c=='convert-card':
                r=convert(o,q.target,q.allow_loss);output(r['card'],q.output)
                for warning in r['warnings']:print(warning,file=sys.stderr)
            if c=='build-world':output(world(o),q.output)
            if c in ('embed-world','extract-world'):
                if c=='embed-world':r=embed_book(o,q.name,q.portable)
                else:
                    if isinstance(o,dict) and ('spec' in o or 'spec_version' in o or 'data' in o):
                        report=inspect(o)
                        if not report['valid'] or report['kind'] not in ('card-v2','card-v3'):
                            raise ValueError('Expected valid V2/V3 card before extracting its lorebook')
                        if 'character_book' not in o['data']:raise ValueError('Card has no embedded lorebook')
                        o=o['data']['character_book']
                    r=extract_book(o)
                output(r['book' if c=='embed-world' else 'world'],q.output)
                for warning in r['warnings']:print(warning,file=sys.stderr)
            if c=='audit-world':output(audit_world(o))
            if c=='preview-world':
                messages=read(q.messages)
                settings=dict(scan_depth=q.scan_depth,case_sensitive=q.case_sensitive,whole_words=q.whole_words)
                if q.volume or q.also_world:
                    paths=[q.source,*q.also_world]
                    if len(paths)>128 or len({Path(p).resolve() for p in paths})!=len(paths):
                        raise ValueError('Expected at most 128 distinct source paths; review duplicate attachments explicitly')
                    books={q.source:o}
                    books.update({p:read(p) for p in q.also_world})
                    output(preview_stack(books,messages,**settings))
                else:output(preview(o,messages,**settings))
            if c=='migrate-v1':output(migrate_v1(o),q.output)
            if c=='opening-matrix':output(opening_matrix(o))
            if c=='agency':
                report=inspect(o)
                if not report['valid'] or report['kind'] not in ('card-v1','card-v2','card-v3'):raise ValueError('Expected valid native character card')
                d=o['data'] if o.get('spec') in ('chara_card_v2','chara_card_v3') else o
                greetings=[('first_mes',d['first_mes'])]
                fields=['alternate_greetings']
                if report['kind']=='card-v3':fields.append('group_only_greetings')
                for field in fields:
                    values=d.get(field,[])
                    if not isinstance(values,list) or any(not isinstance(value,str) for value in values):
                        raise ValueError(f'{field}: expected string array before agency review')
                    greetings.extend((f'{field}[{i}]',value) for i,value in enumerate(values))
                output({key:detect_player_agency(value,'first_mes') for key,value in greetings})
            if c=='evidence-review':output(evidence_review(o,read(q.previous) if q.previous else None))
            if c=='score':output(scorecard(**o))
            if c=='budget':
                if 'budget' not in o:raise ValueError('Supply explicit total context budget for your model (including response reserve)')
                output(context_budget(**o))
            if c=='trace':output(audit_trace(o))
        return 0
    except (ValueError,TypeError,KeyError,OSError) as exc:print(str(exc),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
