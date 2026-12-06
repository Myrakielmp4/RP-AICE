"""Character review and manual editor handoff; not a native importer or LLM."""
import json
from copy import deepcopy
from .editor import audit, report, issue, TEXT, ARRAY, EXTRA, OPTIONS, SCHEMA, LIMITS
from .narrative_semantics import detect_player_agency
from opening_similarity import compare_openings

LABELS = {'name':'Name','chat_name':'Chat name','gender':'Gender','age':'Age','bio':'Bio',
          'tags':'Tags','chat_style':'Chat style','scenario':'Scenario','first_messages':'First message',
          'control':'Control','appearance':'Appearance','background':'Background','psychology':'Psychology',
          'behavior':'Behavior','relationships':'Relationships','voice':'Voice','ai_guidance':'AI Guidance',
          'sexuality':'Sexuality','intimacy':'Intimacy','system_override':'System Override',
          'personality':'Personality','post_history_instructions':'Post-history instructions','character_note':'Character note',
          'example_dialogue':'Example dialogue','content_rating':'Content rating','visibility':'Visibility','soundcloud_url':'SoundCloud',
          'voice_description':'Voice description','chat_background':'Chat background','gallery':'Gallery','story_visuals':'Story visuals',
          'visitor_persona_locked':'Lock visitor persona','automatic_controls':'Let AI decide','story_director':'Story Director (design plan)',
          'bio_image_spacing':'Bio image spacing'}
KNOWN = set(TEXT['character']+ARRAY['character']+EXTRA['character'])
REVIEW_FIELDS = ('bio','scenario','first_messages','appearance','background','psychology','behavior','relationships','voice','ai_guidance')
IDENTITY = {'name','chat_name','gender','age'}
PLACEHOLDERS = {'[Name]', '[Chat name]', '[Describe external situation and NPC initiative; leave player response open.]'}

def _valid_shape(p):
    return isinstance(p,dict) and p.get('schema')==SCHEMA and p.get('kind')=='character' and isinstance(p.get('fields'),dict)

def _norm(s): return ' '.join(s.split()).casefold()

def _present(v):
    if isinstance(v,str): return bool(v.strip())
    if isinstance(v,list): return any((isinstance(x,str) and x.strip()) or (isinstance(x,dict) and isinstance(x.get('text'),str) and x['text'].strip()) for x in v)
    return v is not None

def _placeholder(v):
    return isinstance(v,str) and v.strip() in PLACEHOLDERS

def review_character(p):
    if not _valid_shape(p):
        return {**report([issue('character_plan','kind','blocking','Expected internal character plan.')]),'inventory':{},'review_gaps':[],'openings':[]}
    d=p['fields']; f=audit(p)['findings']
    # Audit paths may refer to supplied text; keep the review report free of quotations.
    f=[{**x,'message':'Inspect this opening for imposed player agency; heuristic only.'} if x['code']=='agency' else x for x in f]
    inv={}; gaps=[]; openings=[]; seen={}; variants={}
    for key in LABELS:
        v=d.get(key); entry={'presence':'missing' if key not in d else 'populated' if _present(v) else 'empty'}
        if isinstance(v,str):
            entry['code_points']=len(v)
            if key in LIMITS['character']: entry['historical_limit']=LIMITS['character'][key]
            if _placeholder(v): f.append(issue('template_placeholder','fields.'+key,'blocking','Replace the template placeholder.'))
            if key not in IDENTITY and len(_norm(v))>=80:
                norm=_norm(v)
                if norm in seen: f.append(issue('repeated_field','fields.'+key,message='Review exact normalized repetition with '+seen[norm]+'; intentional repetition may be useful.'))
                else: seen[norm]=key
        if isinstance(v,list): entry['items']=len(v)
        inv[key]=entry
    for k in REVIEW_FIELDS:
        if not _present(d.get(k)):
            gaps.append(k);f.append(issue('review_gap','fields.'+k,message='Check whether this information is needed or already supplied elsewhere; not a native requirement.'))
    matrix_rows=[]
    msgs=d.get('first_messages')
    if isinstance(msgs,list):
        for i,v in enumerate(msgs):
            setup=v.get('setup','') if isinstance(v,dict) else ''
            v=v.get('text') if isinstance(v,dict) else v
            if not isinstance(v,str): continue
            path=f'fields.first_messages.{i}'
            matrix_rows.append((path,'character',v))
            n=_norm(v)
            if _placeholder(v): f.append(issue('template_placeholder',path,'blocking','Replace the template placeholder.'))
            if n and n in variants: f.append(issue('duplicate_opening',path,message=f'Review normalized duplicate of opening {variants[n]+1}.'))
            elif n: variants[n]=i
            openings.append({'index':i,'code_points':len(v),'agency_candidates':len(detect_player_agency(v,'first_message'))+(len(detect_player_agency(setup,'first_message')) if isinstance(setup,str) else 0)})
    return {**report(f),'inventory':inv,'review_gaps':gaps,'openings':openings,'opening_matrix':compare_openings(matrix_rows,complete=isinstance(msgs,list) and len(msgs)==len(matrix_rows)),'semantic_review_required':True}

def _fingerprint(v): return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':'))

def compare_character(before,after):
    if not _valid_shape(before) or not _valid_shape(after): return report([issue('character_plan','kind','blocking')])
    a,b=before['fields'],after['fields']; ak,bk=set(a),set(b)
    changed=sorted(k for k in ak&bk if _fingerprint(a[k])!=_fingerprint(b[k]))
    added=sorted(bk-ak);removed=sorted(ak-bk); touched=set(changed+added+removed)
    ident=sorted(touched&IDENTITY); unknown=sorted(touched-KNOWN)
    top_a={k:v for k,v in before.items() if k not in ('schema','kind','fields')};top_b={k:v for k,v in after.items() if k not in ('schema','kind','fields')}
    top_changes=sorted(k for k in set(top_a)|set(top_b) if k not in top_a or k not in top_b or _fingerprint(top_a[k])!=_fingerprint(top_b[k]))
    findings=[issue('identity_change','fields.'+k,message='Confirm that the identity change is authorized.') for k in ident]
    findings += [issue('removed_field','fields.'+k,message='Confirm intent and preserve relevant source information.') for k in removed]
    findings += [issue('unknown_change','fields.'+k,message='Check preservation of unmapped source metadata.') for k in unknown]
    findings += [issue('unknown_change',k,message='Check preservation of envelope metadata.') for k in top_changes]
    # The candidate's own structural errors must not be hidden by a successful diff.
    findings += [{**x,'path':'after.'+x['path']} for x in review_character(after)['findings'] if x['severity']=='blocking']
    return {**report(findings),'changes':{'added':added,'removed':removed,'modified':changed},'identity_changes':ident,'unknown_changes':unknown,'envelope_changes':top_changes,'semantic_equivalence_verified':False}

def editor_fields(p):
    review=review_character(p)
    if not _valid_shape(p): return {**review,'fields':[],'unmapped_fields':[],'unmapped_values':[],'manual_mapping_required':False}
    d=p['fields']; out=[]; extras=[]
    extras.extend((k,d[k]) for k in sorted(set(d)-set(LABELS)))
    if isinstance(d.get('control'),dict):
        extras.extend(('control.'+k,d['control'][k]) for k in sorted(set(d['control'])-set(OPTIONS)))
    if isinstance(d.get('first_messages'),list):
        for i,opening in enumerate(d['first_messages']):
            if isinstance(opening,dict):
                extras.extend((f'first_messages.{i}.'+k,opening[k]) for k in sorted(set(opening)-{'text','setup'}))
    if review['status']!='blocked':
        for k,label in LABELS.items():
            if k not in d: continue
            v=d[k]
            if k=='first_messages':
                for i,s in enumerate(v):
                    if isinstance(s,dict):
                        out.append({'label':f'{label} {i+1}','value':s['text']})
                        if 'setup' in s:out.append({'label':f'{label} setup {i+1}','value':s['setup']})
                    else:out.append({'label':f'{label} {i+1}','value':s})
            elif k=='control': out.extend({'label':{'player_agency':'Player agency','initiative':'Initiative','reply_size':'Reply size'}[key],'value':deepcopy(v[key])} for key in OPTIONS if key in v)
            else: out.append({'label':label,'value':deepcopy(v)})
    return {'status':review['status'],'native_validated':False,'scope':'manual editor handoff with historical labels; verify current UI; not an import payload','fields':out,'unmapped_fields':[path for path,_ in extras],'unmapped_values':[{'path':'fields.'+path,'value':deepcopy(value)} for path,value in extras],'manual_mapping_required':bool(extras),'findings':review['findings']}
