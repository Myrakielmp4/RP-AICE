"""Build a disabled, native-shaped vFlip recurring preview from reviewed public inputs.
Never writes or reads state beyond passing through the existing state object.
"""
import json
from dynamic_state import simulate
from advanced_state import fields, integer, ident, mapping, LIMIT

def preview(p, viewer, elapsed):
    # Scope: one explicit public projection of the initial state, no automatic advancement.
    integer(elapsed,1); r=simulate(p)
    if p['events']: raise ValueError('Provide a fresh confirmed baseline, not a journal')
    view=p['dynamics']['views'].get(ident(viewer))
    if view is None: raise ValueError('Unknown viewer')
    selected=set(view['resources']); initial=p['initial']; now=initial['minute']; integer(now+elapsed)
    rules={k:v for k,v in p['dynamics']['recurring'].items() if v['resource'] in selected}
    if any(v.get('when',{}).get('resource') not in selected for v in rules.values() if 'when' in v): raise ValueError('Private recurrence dependency')
    # This port is deliberately bounded to recurrence only; no effect/stat/quest metadata included.
    balances={k:[initial['resources'][k]['value'],initial['resources'][k]['capacity']] for k in sorted(selected)}
    payload=dict(now=now,end=now+elapsed,balances=balances,rules=rules)
    raw=json.dumps(payload,ensure_ascii=True,separators=(',',':'),sort_keys=True)
    script='''function run(context) {
  const p = PAYLOAD;
  const state = context && typeof context.state !== "undefined" ? context.state : null;
  const next = Object.keys(p.rules).map(k => ({id:k,due:p.rules[k].first}));
  let ticks = 0;
  while (next.length) {
    next.sort((a,b) => a.due-b.due || (a.id<b.id?-1:a.id>b.id?1:0));
    const n=next[0]; if(n.due>p.end) break;
    if(++ticks>4096) return {text:"[Preview blocked: tick limit]",state:state};
    const r=p.rules[n.id], v=p.balances[r.resource];
    const active=!r.when || p.balances[r.when.resource][0]>=r.when.minimum;
    const value=v[0]+(active?r.delta:0);
    if(r.policy==="block" && (value<0 || value>v[1])) return {text:"[Preview blocked: resource bounds]",state:state};
    v[0]=Math.max(0,Math.min(v[1],value));
    n.due+=r.interval; if(n.due>r.last) next.shift();
  }
  const out=Object.keys(p.balances).sort().map(k=>k+"="+p.balances[k][0]);
  return {text:"[Confirmed baseline; hypothetical recurring preview, not a new event] "+out.join("; "),state:state};
}
'''.replace('PAYLOAD',raw)
    entry=dict(title='Recurring simulation preview',content='',contentKind='script',scriptSource=script,activation='constant',keys=[],probability=100,minMessages=0,priority=3,revealMinCloseness=0,position=0,enabled=False)
    return dict(schema='vflip_lorebook_v1',schema_version=1,name='RP-AICE recurring simulation preview',description='Disabled review candidate; projected public recurring values only, no state writes.',scan_depth=None,token_budget=None,min_activations=None,max_recursion_steps=None,entries=[entry])
