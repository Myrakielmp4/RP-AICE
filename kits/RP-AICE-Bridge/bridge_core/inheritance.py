#!/usr/bin/env python3
"""Read-only proof of rule placement in the personal inheritance tree.
A source title or occurrence is not evidence that a rule applies.
"""
TRUTH={'applies','excluded','unknown'}
def analyse(plan):
 nodes=plan['nodes'];rule=plan['rule']; proof=plan['coverage']
 if not isinstance(nodes,list) or not 1<=len(nodes)<=512 or not isinstance(proof,dict) or len(proof)>1024:raise ValueError('missing or oversized tree/coverage')
 if type(plan.get('personal_tree_complete')) is not bool:raise ValueError('declare complete personal scope')
 ids={}
 for n in nodes:
  k=n['id']
  if not isinstance(k,str) or not k or len(k)>256 or k in ids or n.get('audience')!='personal' or n.get('kind') not in {'generic','universe','sub_universe','group','bot'}:
   raise ValueError('duplicate/nonpersonal node')
  ids[k]=n
 roots=[k for k,n in ids.items() if n.get('parent') is None]
 if len(roots)!=1 or ids[roots[0]].get('kind')!='generic':raise ValueError('one personal root required')
 root=roots[0]
 children={k:[] for k in ids}
 for k,n in ids.items():
  p=n.get('parent')
  if p is not None:
   if p not in ids or p==k:raise ValueError('invalid parent')
   children[p].append(k)
 seen=set()
 def visit(n,depth=0):
  if depth>24:raise ValueError('inheritance depth exceeds local safety bound')
  if n in seen:raise ValueError('cycle')
  seen.add(n)
  if ids[n].get('has_unmodelled_children'):
   # Reserve a separate point for all coverage omitted under a partially inventoried branch.
   q=n+':coverage_pending'
   if q in ids:raise ValueError('reserved coverage id')
   return {q}.union(*(visit(k,depth+1) for k in children[n]))
  if not children[n]:return {n}
  return set().union(*(visit(k,depth+1) for k in children[n]))
 all_leaves=visit(root)
 if len(seen)!=len(ids):raise ValueError('disconnected nodes')
 if proof.keys()-all_leaves:raise ValueError('coverage rows do not resolve to actual leaves')
 statuses={}
 for k in all_leaves:
  row=proof.get(k,{})
  v=row.get('status','unknown')
  if v not in TRUTH:raise ValueError('invalid coverage status')
  if v!='unknown' and (not all(isinstance(row.get(x),str) and row[x].strip() and len(row[x])<=1000 for x in ('evidence','test')) or row.get('passed') is not True):
   raise ValueError(k+': applicability needs source, reproducible test and PASS')
  if k.endswith(':coverage_pending') and v!='unknown':raise ValueError('unmodelled scope cannot be promoted')
  statuses[k]=v
 def under(k):
  if not children[k] and not ids[k].get('has_unmodelled_children'):return {k}
  tail={k+':coverage_pending'} if ids[k].get('has_unmodelled_children') else set()
  return tail.union(*(under(x) for x in children[k]))
 coverage={k:under(k) for k in ids}
 placements=[]
 tree_complete=plan.get('personal_tree_complete') is True
 def walk(k):
  ls=coverage[k]
  u={statuses[l] for l in ls}
  if u=={'applies'} and (k!=root or tree_complete):
   placements.append(k);return
  for x in children[k]:walk(x)
 walk(root)
 active=rule.get('active_nodes',[])
 if not isinstance(active,list) or len(active)!=len(set(active)) or any(x not in ids for x in active):
  raise ValueError('invalid active placement')
 community=rule.get('community_links',[])
 if community:raise ValueError('whole community packages cannot be personal dependencies')
 collisions=[];leaks=[];missing=[]
 for l in sorted(all_leaves):
  owners=[n for n in active if l in coverage[n]]
  if len(owners)>1:collisions.append({'leaf':l,'owners':owners})
  if owners and statuses[l]=='excluded':leaks.append({'leaf':l,'owners':owners})
  if not owners and statuses[l]=='applies':missing.append(l)
 if root in active and (not tree_complete or any(v!='applies' for v in statuses.values())):
  leaks.append({'leaf':'generic_scope_not_proven','owners':[root]})
 return {'rule':rule['id'],'candidate_placements':placements,'promote_to_generic':placements==[root],
  'exclude_from_active':[v for v in active if v not in placements],
  'unknown':[k for k,v in sorted(statuses.items()) if v=='unknown'],'overlap':collisions,'leaks':leaks,'missing':missing,
  'safe_to_close':not (collisions or leaks or missing or set(active)!=set(placements) or 'unknown' in statuses.values()),
  'note':'Candidates are a recommendation, not automatic changes. Verify destinations before retiring the previous copy.'}
