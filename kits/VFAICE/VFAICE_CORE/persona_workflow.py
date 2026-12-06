"""Read-only Persona review/diff and manual editor handoff. No conversion or execution."""
import json
from copy import deepcopy
from .editor import SCHEMA, audit, issue, report
from .native import audit_native
from .persona_fields import PERSONA_CAPS, PERSONA_LABELS, PERSONA_SETTINGS

IDENTITY={'name','pronouns'}
PLACEHOLDERS={'[Name]','[Player-owned identity; never autonomous NPC instructions.]'}

def _shape(d):
    if not isinstance(d,dict):return None
    if d.get('schema')==SCHEMA and d.get('kind')=='persona' and isinstance(d.get('fields'),dict):return ('plan','fields')
    if d.get('schema')=='vflip_persona_v1' and type(d.get('schema_version')) is int and d['schema_version']==1 and isinstance(d.get('persona'),dict):return ('native','persona')
    return None

def _bad():return report([issue('persona_format','schema','blocking','Expected a vFlip Persona native v1 or internal Persona plan; no foreign conversion.')])
def _normalized(v):return ' '.join(v.split()).casefold() if isinstance(v,str) else ''
def _known(kind):return set(PERSONA_LABELS)| (set(PERSONA_SETTINGS) if kind=='plan' else set())
def _fingerprint(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':'))

def review_persona(p):
    shape=_shape(p)
    if shape is None:return {**_bad(),'inventory':{},'unmapped_fields':[]}
    kind,key=shape;d=p[key];prefix=key+'.'
    findings=list((audit(p) if kind=='plan' else audit_native(p))['findings']);inv={};seen={}
    for name in PERSONA_LABELS:
        v=d.get(name)
        presence='missing' if name not in d else 'empty' if v is None or isinstance(v,str) and not v.strip() else 'populated'
        entry={'presence':presence}
        if isinstance(v,str):
            entry.update(code_points=len(v),utf16_units=len(v.encode('utf-16-le',errors='surrogatepass'))//2,utf8_bytes=len(v.encode('utf-8',errors='surrogatepass')))
            if v.strip() in PLACEHOLDERS:findings.append(issue('template_placeholder',prefix+name,'blocking','Replace the template placeholder.'))
            n=_normalized(v)
            if name not in IDENTITY|{'image_url','likes','dislikes'} and len(n)>=80:
                if n in seen:findings.append(issue('repeated_field',prefix+name,message='Review exact normalized repetition with '+seen[n]+'.'))
                else:seen[n]=name
        if name in PERSONA_CAPS:entry['captured_editor_limit']=PERSONA_CAPS[name]
        inv[name]=entry
    if _normalized(d.get('likes')) and _normalized(d.get('likes'))==_normalized(d.get('dislikes')):
        findings.append(issue('preference_overlap',prefix+'dislikes',message='Exact normalized match with Likes; inspect possible intentional ambivalence.'))
    alias='description' if kind=='plan' else 'anythingElse'
    if _normalized(d.get(alias)):
        findings.append(issue('legacy_unmapped',prefix+alias,message='Preserve source text; reconcile into the appropriate fields only after editorial review. No automatic alias mapping.'))
    unknown=sorted(set(d)-_known(kind))
    if kind=='native':
        for name in unknown:
            if not any(f['path']==prefix+name for f in findings):findings.append(issue('unmapped_field',prefix+name,message='Not read by captured Persona importer; preserve and inspect.'))
    return {**report(findings),'scope':'offline Persona field inventory; no semantic or native certification','format':kind,'inventory':inv,'unmapped_fields':unknown,'semantic_review_required':True}

def compare_persona(before,after):
    shape=_shape(before)
    if shape is None or shape!=_shape(after):return _bad()
    kind,key=shape;a,b=before[key],after[key];ak,bk=set(a),set(b)
    changed=sorted(k for k in ak&bk if _fingerprint(a[k])!=_fingerprint(b[k]));added=sorted(bk-ak);removed=sorted(ak-bk);touched=set(changed+added+removed)
    identity=sorted(touched&IDENTITY);unknown=sorted(touched-_known(kind));settings=sorted(touched&(set(PERSONA_SETTINGS)|{'image_url'}))
    envelope=sorted(k for k in (set(before)|set(after))-{key} if k not in before or k not in after or _fingerprint(before[k])!=_fingerprint(after[k]))
    f=[issue('identity_change',key+'.'+k,message='Confirm that the player authorized this identity change.') for k in identity]
    f += [issue('removed_field',key+'.'+k,message='Confirm intent; retain relevant source data.') for k in removed]
    f += [issue('unknown_change',key+'.'+k,message='Review preservation of unmapped source data.') for k in unknown]
    f += [issue('unknown_change',k,message='Review envelope metadata.') for k in envelope]
    f += [issue('association_change',key+'.'+k,message='Confirm change to media or manual association.') for k in settings]
    f += [{**x,'path':'after.'+x['path']} for x in review_persona(after)['findings'] if x['severity']=='blocking']
    return {**report(f),'changes':{'added':added,'removed':removed,'modified':changed},'identity_changes':identity,'unknown_changes':unknown,'envelope_changes':envelope,'association_changes':settings,'semantic_equivalence_verified':False}

def persona_fields(p):
    if _shape(p)!=('plan','fields'):return {**_bad(),'fields':[],'unmapped_fields':[]}
    r=review_persona(p);d=p['fields'];out=[]
    if r['status']!='blocked':
        for name,label in {**PERSONA_LABELS,**PERSONA_SETTINGS}.items():
            if name in d:out.append({'label':label,'value':deepcopy(d[name])})
    return {'status':r['status'],'native_validated':False,'scope':'manual editor handoff; associations are separate from native JSON; verify UI','fields':out,'unmapped_fields':r['unmapped_fields'],'findings':r['findings']}
