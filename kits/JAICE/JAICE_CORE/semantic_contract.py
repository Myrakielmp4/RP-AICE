"""Vendor-neutral semantic audit handoff. No external LLM is run by JAICE.

An LLM may propose findings; this validator requires exact evidence from an
accessible source and keeps JAICE's deterministic findings authoritative.
"""
import json
import hashlib


def source_sha256(content):
    """Stable UTF-8 source binding; the source bytes must be exactly those audited."""
    return hashlib.sha256(content.encode('utf-8')).hexdigest()
from .audit import analyze_text
from .common import linecol

ALLOWED_SEVERITY={'blocking','important','warning','info'}
ALLOWED_METHOD={'semantic','hypothesis','manual_review'}
REQUIRED={'code','severity','category','source_field','source_line','evidence','explanation','detection_method','confidence','suggested_fix'}


def audit_packet(filename,content):
    result=analyze_text(filename,content)
    try:
        parsed=json.loads(content) if filename.lower().endswith('.json') else None
    except ValueError:parsed=None
    source_fields={}
    if isinstance(parsed,dict):
        for k,v in parsed.items():
            if isinstance(v,str):source_fields[k]=v
            elif isinstance(v,list):
                for i,x in enumerate(v):
                    if isinstance(x,str):source_fields[f'{k}[{i}]']=x
    else:source_fields={'text':content}
    return {
        'schema':'jaice.hybrid-audit-request/v1',
        'source_fields':source_fields,
        'file':filename,
        'source_sha256':source_sha256(content),
        'source_bytes':len(content.encode('utf-8')),
        'source':content,
        'deterministic_findings':result['findings'],
        'deterministic_score':result['objective_score'],
        'semantic_contract':{
            'task':'Provide a JSON object with findings[], not a rewritten bot. Analyze only supported textual evidence.',
            'fields':sorted(REQUIRED),
            'source_binding':'Echo source_sha256 unchanged at the root of the report.',
            'allowed_severity':sorted(ALLOWED_SEVERITY),
            'allowed_detection_method':sorted(ALLOWED_METHOD),
            'providers':'GPT, Claude, Gemini or local compatible model; no provider-specific function calling required',
            'grounding':'Every finding cites an exact unchanged excerpt and an existing source line. Distinguish fact, interpretation and hypothesis.',
            'safety':'Never claim runtime execution, observed dialogue loops, unknown official platform requirements or real LLM interoperability without testing.',
            'confidence':'Semantic and hypotheses must be below 1.0. A style choice is not automatically a defect.',
            'hierarchy':'Do not rewrite, suppress or override deterministic results. Report disputes separately with evidence.',
            'priority':'Avoid false positives. Treat context-dependent tension as an open question.',
        },
        'external_llm_called':False,
    }


def validate_semantic_report(content,report):
    if isinstance(report,str):report=json.loads(report)
    if not isinstance(report,dict) or not isinstance(report.get('findings'),list):
        raise ValueError('Rapport sémantique : objet JSON avec findings[] attendu')
    try:
        parsed=json.loads(content)
    except ValueError:parsed=None
    field_sources={}
    if isinstance(parsed,dict):
        for k,v in parsed.items():
            if isinstance(v,str):field_sources[k]=v
            elif isinstance(v,list):
                for i,x in enumerate(v):
                    if isinstance(x,str):field_sources[f'{k}[{i}]']=x
    field_sources['text']=content
    accepted=[];rejected=[]
    reported_hash=report.get('source_sha256')
    expected_hash=source_sha256(content)
    bound=reported_hash==expected_hash
    validation_errors=[]
    if reported_hash is not None and not bound:
        validation_errors.append('SOURCE_SHA256_MISMATCH')
    for idx,item in enumerate(report['findings']):
        errors=validation_errors.copy()
        if not isinstance(item,dict):rejected.append({'index':idx,'errors':['Objet attendu']});continue
        missing=REQUIRED-set(item)
        if missing:errors.append('Champs manquants : '+', '.join(sorted(missing)))
        severity=item.get('severity')
        if severity not in ALLOWED_SEVERITY:errors.append('Gravité invalide')
        if item.get('detection_method') not in ALLOWED_METHOD:errors.append('Méthode non sémantique')
        confidence=item.get('confidence')
        if isinstance(confidence,bool) or not isinstance(confidence,(int,float)) or not 0<=confidence<1:
            errors.append('Confiance sémantique doit être dans [0,1[')
        ln=item.get('source_line');evidence=item.get('evidence')
        source_field=item.get('source_field','text')
        lines=field_sources.get(source_field,'').splitlines()
        if source_field not in field_sources:errors.append('Champ source introuvable')
        elif not isinstance(ln,int) or isinstance(ln,bool) or not 1<=ln<=len(lines):errors.append('Ligne source introuvable')
        elif not isinstance(evidence,str) or not evidence.strip() or evidence not in lines[ln-1]:errors.append('Preuve absente de la ligne source')
        for key in ('code','category','source_field','explanation','suggested_fix'):
            if not isinstance(item.get(key),str) or not item[key].strip():errors.append('Texte requis : '+key)
        if errors:rejected.append({'index':idx,'code':item.get('code'),'errors':errors})
        else:accepted.append(item)
    return {'schema':'jaice.hybrid-audit-validation/v1','accepted':accepted,'rejected':rejected,
            'accepted_count':len(accepted),'rejected_count':len(rejected),
            'provider_not_verified':True,'deterministic_findings_unmodified':True,
            'semantic_evidence_verified_only':'exact evidence presence; no truth or reasoning guarantee',
            'source_sha256':expected_hash, 'source_bound':bound,
            'validation_errors':validation_errors,
            'source_binding_note':'Legacy reports without a source_sha256 are accepted for compatibility but cannot establish cross-provider consensus.'}



def compare_semantic_reports(content,reports):
    """Adjudicate exact, source-bound evidence shared by independent named reviewers.

    This is agreement on identical textual claims, not a vote on their truth. It
    deliberately never runs an LLM or changes deterministic audit findings.
    """
    if not isinstance(reports,dict) or not reports:
        raise ValueError('Rapports : objet non vide {nom_fournisseur: rapport_json} attendu')
    if len(reports)>16:
        raise ValueError('Maximum local de 16 rapports pour une comparaison')
    provider_states={};grouped={};sites={}
    provider_ids=set()
    for provider,raw in sorted(reports.items()):
        if not isinstance(provider,str) or not provider.strip() or len(provider)>80:
            raise ValueError('Nom de fournisseur invalide')
        identity=provider.strip().casefold()
        if identity in provider_ids:
            raise ValueError('Fournisseur répété sous un nom équivalent')
        provider_ids.add(identity)
        if isinstance(raw,str): raw=json.loads(raw)
        validated=validate_semantic_report(content,raw)
        status=('source_mismatch' if 'SOURCE_SHA256_MISMATCH' in validated['validation_errors']
                else 'bound' if validated['source_bound'] else 'unbound')
        state={'status':status,'accepted':0,'rejected':validated['rejected_count'],
               'duplicates_ignored':0,'validation_errors':validated['validation_errors']}
        provider_states[provider]=state
        if status!='bound':continue
        unique=set()
        for f in validated['accepted']:
            key=(f['code'],f['source_field'],f['source_line'],f['evidence'])
            if key in unique:
                state['duplicates_ignored']+=1
                continue
            unique.add(key);state['accepted']+=1
            grouped.setdefault(key,[]).append((provider,f))
            site=(f['source_field'],f['source_line'],f['evidence'])
            sites.setdefault(site,set()).add(f['code'])
    consensus=[];single=[];severity_disagreements=[]
    for key,observations in sorted(grouped.items(),key=lambda kv:(kv[0][1],kv[0][2],kv[0][0])):
        codes,field,line,evidence=key
        severities={provider:item['severity'] for provider,item in observations}
        record={'code':codes,'source_field':field,'source_line':line,
                'evidence':evidence,'providers':sorted(severities),
                'report_count':len(observations),'severity_by_provider':severities,
                'confidence_by_provider':{provider:item['confidence'] for provider,item in observations}}
        (consensus if len(observations)>=2 else single).append(record)
        if len(set(severities.values()))>1:
            severity_disagreements.append({**record,'note':'Gravités distinctes ; aucun consensus sur la sévérité'})
    disputes=[{'source_field':f,'source_line':ln,'evidence':ev,'codes':sorted(codes),
               'note':'Interprétations distinctes du même extrait, à examiner manuellement.'}
              for (f,ln,ev),codes in sorted(sites.items()) if len(codes)>1]
    return {'schema':'jaice.semantic-consensus/v1','source_sha256':source_sha256(content),
            'providers':provider_states,'consensus_findings':consensus,
            'single_provider_findings':single,'severity_disagreements':severity_disagreements,
            'disputes':disputes,'consensus_definition':'Same code, field, line and exact evidence in at least two distinct source-bound reports',
            'external_llm_called':False,'semantic_truth_certified':False,
            'deterministic_findings_unchanged':True}
