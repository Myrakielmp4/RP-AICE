"""Versioned technical-debt tracking without Desloppify data files."""
from collections import Counter
from .audit import scan_workspace,strict_json
from .common import sha,SEVERITY_ORDER
from .workspace import WorkspaceError
import json


def snapshot(ws):
    scan=scan_workspace(ws)
    records=[]
    for f in scan['files']:
        for item in f['findings']:
            records.append({'file':f['file'],'rule':item['rule'],'severity':item['severity'],'message':item['message'],
                            'line':item['line'],'confidence':item['confidence']})
    return {'schema':'JAICE.debt.1','files_checked':scan['files_checked'],'counts':scan['counts'],
            'findings':records,'scope':'Audit mécanique, non jugement narratif'}

def _key(x):return (x['file'],x['rule'],x['message'])

def compare(ws,base):
    data,duplicate=strict_json(ws.read(base))
    if duplicate or not isinstance(data,dict) or data.get('schema')!='JAICE.debt.1':raise WorkspaceError('Baseline JAICE invalide')
    now=snapshot(ws)
    old=Counter(_key(x) for x in data['findings']);cur=Counter(_key(x) for x in now['findings'])
    new_counts=cur-old;resolved_counts=old-cur
    new=[];resolved=[]
    for f in now['findings']:
        key=_key(f)
        if new_counts[key]>0:new.append(f);new_counts[key]-=1
    for f in data['findings']:
        key=_key(f)
        if resolved_counts[key]>0:resolved.append(f);resolved_counts[key]-=1
    new.sort(key=lambda d:SEVERITY_ORDER[d['severity']]);resolved.sort(key=lambda d:SEVERITY_ORDER[d['severity']])
    return {'new_findings':new,'resolved_findings':resolved,'new_blockers':[x for x in new if x['severity']=='blocking'],
            'counts_now':now['counts'],'baseline_file':base,'summary':'Résolution heuristique par règle+message+fichier ; vérifier tout changement de ligne / contexte.'}

def priorities(ws,max_items=35):
    snap=snapshot(ws)
    findings=sorted(snap['findings'],key=lambda x:(SEVERITY_ORDER[x['severity']],x['file'],x['line']))
    return {'priorities':findings[:max_items],'remaining':max(0,len(findings)-max_items),'counts':snap['counts'],
            'next_action':'Résoudre blocking d’abord, puis important, comparer avec baseline et tester après chaque modification.'}
