"""Bounded authoring-side arithmetic recipes, not a game engine or event detector."""
import re
from copy import deepcopy
from fractions import Fraction
from math import floor
LIMIT=1_000_000  # authoring guard, not a native limit
# Each step uses named input, previous result (@), or integer literal.
RECIPES={
 'clock':('Minute of day','min',{'minute':(0,1439),'elapsed':(0,LIMIT)},[('add','minute','elapsed'),('mod','@',1440)]),
 'elapsed':('Elapsed story time','min',{'total':(0,LIMIT),'elapsed':(0,LIMIT)},[('add','total','elapsed')]),
 'travel':('Travel duration','min',{'distance':(0,LIMIT),'speed':(1,LIMIT)},[('div','distance','speed')]),
 'scale':('Scaled length','cm',{'size':(1,LIMIT),'factor':(1,1000)},[('mul','size','factor')]),
 'needs':('Remaining fictional resource','points',{'available':(0,LIMIT),'used':(0,LIMIT)},[('sub','available','used'),('max','@',0)]),
 'trade':('Balance after purchase','minor currency units',{'balance':(0,LIMIT),'price':(0,LIMIT),'quantity':(1,LIMIT)},[('mul','price','quantity'),('sub','balance','@')]),
 'inventory':('Remaining item count','items',{'count':(0,LIMIT),'removed':(0,LIMIT)},[('sub','count','removed')]),
 'progress':('Experience total','XP',{'xp':(0,LIMIT),'gain':(0,LIMIT)},[('add','xp','gain')]),
 'relation':('Directional relationship score','points',{'score':(0,100),'delta':(-100,100)},[('add','score','delta'),('max','@',0),('min','@',100)])}

# Fixed-calendar and geometry inputs are fictional design parameters, not inferred biology.
RECIPES.update({
 'custom_clock':('Minute of custom day','min',{'minute':(0,LIMIT),'elapsed':(0,LIMIT),'day_minutes':(1,LIMIT)},[('add','minute','elapsed'),('mod','@','day_minutes')]),
 'calendar_year':('Calendar year','year',{'day_index':(0,LIMIT),'days_per_month':(1,1000),'months_per_year':(1,1000)},[('floor_div','day_index','year_length'),('add','@',1)]),
 'calendar_month':('Calendar month','month',{'day_index':(0,LIMIT),'days_per_month':(1,1000),'months_per_year':(1,1000)},[('floor_div','day_index','days_per_month'),('mod','@','months_per_year'),('add','@',1)]),
 'calendar_day':('Calendar day','day',{'day_index':(0,LIMIT),'days_per_month':(1,1000)},[('mod','day_index','days_per_month'),('add','@',1)]),
 'deadline':('Time until deadline','min',{'now':(0,LIMIT),'due':(0,LIMIT)},[('sub','due','now'),('max','@',0)]),
 'travel_ceil':('Rounded-up travel duration','min',{'distance':(0,LIMIT),'speed':(1,LIMIT)},[('ceil_div','distance','speed')]),
 'grid_distance':('Orthogonal grid distance','cells',{'dx':(0,LIMIT),'dy':(0,LIMIT),'dz':(0,LIMIT)},[('add','dx','dy'),('add','@','dz')]),
 'scale_area':('Scaled area','cm2',{'area':(1,LIMIT),'factor':(1,1000)},[('mul','area','factor'),('mul','@','factor')]),
 'scale_volume':('Scaled volume','cm3',{'volume':(1,LIMIT),'factor':(1,1000)},[('mul','volume','factor'),('mul','@','factor'),('mul','@','factor')]),
 'mass':('Mass at supplied density','mg',{'volume':(1,LIMIT),'density':(1,LIMIT)},[('mul','volume','density')]),
 'mana':('Mana after spell cost','points',{'available':(0,LIMIT),'cost':(0,LIMIT)},[('sub','available','cost')]),
 'dice_total':('Confirmed two-die total','points',{'sides':(2,1000),'first':(1,1000),'second':(1,1000),'modifier':(-LIMIT,LIMIT)},[('add','first','second'),('add','@','modifier')]),
 'probability':('Confirmed probability outcome','0 or 1',{'chance':(0,10000),'sample':(1,10000)},[('sub','chance','sample'),('add','@',1),('max','@',0),('min','@',1)]),
 'action_margin':('Action resolution margin','points',{'total':(-LIMIT,LIMIT),'difficulty':(-LIMIT,LIMIT)},[('sub','total','difficulty')]),
 'level':('Level with fixed XP interval','level',{'xp':(0,LIMIT),'per_level':(1,LIMIT)},[('floor_div','xp','per_level'),('add','@',1)]),
 'quest_remaining':('Remaining quest objectives','objectives',{'total':(0,LIMIT),'completed':(0,LIMIT)},[('sub','total','completed')]),
})

# Fictional, confirmed inputs; do not treat these as medical or engineering advice.
RECIPES.update({
 'resource_drain':('Fictional resource use','points',{'minutes':(0,LIMIT),'rate':(0,1000)},[('mul','minutes','rate')]),
 'resource_recovery':('Recovered fictional reserve','points',{'available':(0,LIMIT),'gain':(0,LIMIT),'capacity':(0,LIMIT)},[('add','available','gain'),('min','@','capacity')]),
 'mana_recovery':('Recovered mana','points',{'available':(0,LIMIT),'gain':(0,LIMIT),'capacity':(0,LIMIT)},[('add','available','gain'),('min','@','capacity')]),
 'body_capacity':('Configured geometric capacity','cm3',{'volume':(0,LIMIT),'basis_points':(0,10000)},[('mul','volume','basis_points'),('floor_div','@',10000)]),
 'concentration':('Whole solute concentration','mg/cm3',{'solute':(0,LIMIT),'volume':(1,LIMIT)},[('floor_div','solute','volume')]),
 'weight':('Weight at supplied gravity','microN',{'mass':(0,LIMIT**2),'gravity':(0,1000)},[('mul','mass','gravity')]),
 'temperature_delta':('Ambient temperature difference','degC difference',{'ambient':(-1000,1000),'reference':(-1000,1000)},[('sub','ambient','reference')]),
 'skill_modifier':('Combined skill modifier','points',{'base':(-LIMIT,LIMIT),'skill':(-LIMIT,LIMIT),'equipment':(-LIMIT,LIMIT)},[('add','base','skill'),('add','@','equipment')]),
 'quest_gate':('All counted objectives completed','0 or 1',{'remaining':(0,LIMIT)},[('sub',1,'remaining'),('max','@',0)]),
})

# Explicit semantic channels for supported connections, not just matching display units.
# Unsupported connections require a separately reviewed literal; no implicit conversions.
_OUTPUT_CHANNELS={
 'travel':'duration','travel_ceil':'duration','elapsed':'epoch_minutes','clock':'minute_of_day',
 'custom_clock':'minute_of_day','deadline':'remaining_duration','scale_volume':'volume',
 'mass':'mass','body_capacity':'capacity_volume','resource_drain':'resource_cost',
 'needs':'resource_reserve','resource_recovery':'resource_reserve','mana':'mana_reserve',
 'mana_recovery':'mana_reserve','progress':'xp','skill_modifier':'modifier','dice_total':'roll_total',
 'quest_remaining':'objective_count','inventory':'item_count','trade':'balance','relation':'relation_score',
}
_INPUT_CHANNELS={
 'clock':{'minute':'minute_of_day','elapsed':'duration'},
 'custom_clock':{'minute':'minute_of_day','elapsed':'duration'},
 'elapsed':{'total':'epoch_minutes','elapsed':'duration'},'deadline':{'now':'epoch_minutes'},
 'resource_drain':{'minutes':'duration'},'needs':{'available':'resource_reserve','used':'resource_cost'},
 'resource_recovery':{'available':'resource_reserve'},'mana':{'available':'mana_reserve'},
 'mana_recovery':{'available':'mana_reserve'},'body_capacity':{'volume':'volume'},
 'mass':{'volume':'volume'},'weight':{'mass':'mass'},'concentration':{'volume':'volume'},
 'scale_volume':{'volume':'volume'},'progress':{'xp':'xp'},'level':{'xp':'xp'},
 'dice_total':{'modifier':'modifier'},'action_margin':{'total':'roll_total'},
 'quest_gate':{'remaining':'objective_count'},'inventory':{'count':'item_count'},
 'trade':{'balance':'balance'},'relation':{'score':'relation_score'},
}

def catalog():
    return [{'id':k,'label':v[0],'unit':v[1],'inputs':{n:{'min':a,'max':b} for n,(a,b) in v[2].items()}} for k,v in RECIPES.items()]

def _steps(id, inputs):
    if type(id) is not str or id not in RECIPES:raise ValueError('Unknown recipe')
    _,_,bounds,steps=RECIPES[id]
    if type(inputs) is not dict or set(inputs)!=set(bounds):raise ValueError('Supply exactly the named inputs')
    for key,(low,high) in bounds.items():
        if type(inputs[key]) is not int or not low<=inputs[key]<=high:raise ValueError('Invalid integer input: '+key)
    if id=='travel' and inputs['distance']%inputs['speed']:raise ValueError('Specify a whole-minute route or use a separate reviewed rounding rule')
    if id=='trade' and inputs['price']*inputs['quantity']>inputs['balance']:raise ValueError('Insufficient funds; no purchase')
    if id=='inventory' and inputs['removed']>inputs['count']:raise ValueError('Insufficient inventory; no removal')
    if id=='custom_clock' and inputs['minute']>=inputs['day_minutes']:raise ValueError('Minute outside custom day')
    if id=='mana' and inputs['cost']>inputs['available']:raise ValueError('Insufficient mana; no spell cost applied')
    if id=='dice_total' and max(inputs['first'],inputs['second'])>inputs['sides']:raise ValueError('Confirmed die face outside die range')
    if id=='quest_remaining' and inputs['completed']>inputs['total']:raise ValueError('Completed objectives exceed declared total')
    if id in ('resource_recovery','mana_recovery') and inputs['available']>inputs['capacity']:raise ValueError('Initial reserve exceeds capacity')
    values=dict(inputs)
    if id=='calendar_year':values['year_length']=inputs['days_per_month']*inputs['months_per_year']
    # For nonnegative integer a and positive integer b, nearest integer of
    # (2a +/- (b-1))/(2b) gives ceil/floor(a/b). No half ties are possible.
    # Denominators are bounded, so the distance to a tie exceeds JS float error.
    result=[]
    for op,*args in steps:
        a,b=[values[x] if isinstance(x,str) and x!='@' else x for x in args]
        if op in ('floor_div','ceil_div'):
            result.extend([('mul',a,2),('add' if op=='ceil_div' else 'sub','@',b-1),('div','@',2*b),('round','@',0)])
        else:result.append((op,a,b))
    return result

def calculate(id, inputs):
    result=0
    for op,*args in _steps(id,inputs):
        a,b=[result if x=='@' else x for x in args]
        if op=='add':result=a+b
        elif op=='sub':result=a-b
        elif op=='mul':result=a*b
        elif op=='div':result=Fraction(a,b)
        elif op=='round':result=floor(a+Fraction(1,2))
        elif op=='mod':result=a%b
        elif op=='min':result=min(a,b)
        elif op=='max':result=max(a,b)
    if result != int(result):raise ValueError('Nonintegral result')
    return int(result)

def _prepare(rows):
    if type(rows) is not list or not 1<=len(rows)<=len(RECIPES):raise ValueError('Select one or more distinct recipes')
    result=[];seen=set()
    for row in rows:
        if type(row) is not dict or set(row)!={'id','inputs'}:raise ValueError('Expected id and inputs')
        id=row['id'];value=calculate(id,row['inputs'])
        if id in seen:raise ValueError('Duplicate recipe; use a distinct resource for each actor or scope')
        seen.add(id);label,unit,_,_=RECIPES[id]
        result.append(dict(id=id,label=label,unit=unit,inputs=deepcopy(row['inputs']),value=value))
    return result

def compose(rows):
    results=_prepare(rows)
    return dict(native=_native(results),results=results,mode='confirmed_snapshot',native_verified=False,free_release_certified=False,scope='Confirmed author-supplied snapshot only. No event inference, auto-commit, rollback or runtime certification. Recalculate from current confirmed inputs after every changed event.')


def compose_linked(request):
    """Resolve explicit earlier results into a single, confirmed authoring snapshot.

    Compiles constants into existing native generators, never performs event commits.
    Links are author assertions of same resource/epoch and not observed native state.
    """
    if type(request) is not dict or set(request)!={'scope','recipes'}:
        raise ValueError('Expected scope and recipes')
    scope=request['scope']; rows=request['recipes']
    if type(scope) is not dict or set(scope)!={'world','branch','actor','epoch'} or any(type(v) is not str or not v.strip() or len(v)>128 for v in scope.values()):
        raise ValueError('Explicit world, branch, actor and epoch required')
    if type(rows) is not list or not 1<=len(rows)<=64:
        raise ValueError('Select 1–64 ordered calculations')
    seen={};results=[];links=[];consumed=set()
    for row in rows:
        if type(row) is not dict or set(row)!={'key','id','inputs'}:
            raise ValueError('Expected unique key, id and inputs')
        key,id,inputs=row['key'],row['id'],row['inputs']
        if type(key) is not str or not re.fullmatch(r'[a-z][a-z0-9_]{0,23}',key) or key in seen:
            raise ValueError('Invalid or duplicate calculation key')
        if type(id) is not str or id not in RECIPES or type(inputs) is not dict or set(inputs)!=set(RECIPES[id][2]):
            raise ValueError('Unknown recipe or invalid named inputs')
        resolved={}
        for name,value in inputs.items():
            if type(value) is dict:
                if set(value)!={'ref'} or type(value['ref']) is not str or value['ref'] not in seen:
                    raise ValueError('Reference must identify an earlier calculation')
                upstream=seen[value['ref']]
                channel=_INPUT_CHANNELS.get(id,{}).get(name)
                if not channel or _OUTPUT_CHANNELS.get(upstream['id'])!=channel:
                    raise ValueError('Incompatible semantic channel for '+name)
                # A calculated reserve can feed one successor transaction, not two
                # incompatible successor snapshots. Read-only projections may fan out.
                if id in {'needs','resource_recovery','mana','mana_recovery','trade','inventory','progress','relation'} and channel in {'resource_reserve','mana_reserve','balance','item_count','xp','relation_score'}:
                    if value['ref'] in consumed:
                        raise ValueError('Reserve fork: use a separate branch or chain successors')
                    consumed.add(value['ref'])
                resolved[name]=upstream['value']
                links.append(dict(source=value['ref'],target=key,input=name,channel=channel))
            else:resolved[name]=value
        value=calculate(id,resolved)
        label,unit,_,_=RECIPES[id]
        result=dict(key=key,id=id,label=label+' ('+key+')',unit=unit,inputs=resolved,value=value)
        seen[key]=result;results.append(result)
    return dict(native=_native(results),results=results,links=links,scope=deepcopy(scope),mode='linked_confirmed_snapshot',native_verified=False,free_release_certified=False,auto_commit=False,notes='References resolved at authoring time. Regenerate entire snapshot after input changes; native output does not propagate changed values at runtime.')

def _native(results):
    import json
    lines=['function run(context) {','  const out = [];','  let n;']
    for row in results:
        for op,a,b in _steps(row['id'],row['inputs']):
            a='n' if a=='@' else str(a); b='n' if b=='@' else str(b)
            if op=='round':expr=f'Math.round({a})'
            elif op in ('min','max'):expr=f'Math.{op}({a}, {b})'
            else:expr=f'({a}) '+{'add':'+','sub':'-','mul':'*','div':'/','mod':'%'}[op]+f' ({b})'
            lines.append('  n = '+expr+';')
        lines.append('  out.push('+json.dumps(row['label']+': ')+' + n + '+json.dumps(' '+row['unit'])+');')
    lines.extend(['  return { text: "[Confirmed snapshot; not a new event] " + out.join("; "), state: context && typeof context.state !== "undefined" ? context.state : null };','}'])
    entry=dict(title='Confirmed snapshot calculations',content='',contentKind='script',scriptSource='\n'.join(lines)+'\n',activation='constant',keys=[],probability=100,minMessages=0,priority=3,revealMinCloseness=0,position=0,enabled=False)
    return dict(schema='vflip_lorebook_v1',schema_version=1,name='RP-AICE confirmed snapshot calculations',description='Disabled candidate. Update inputs only after confirmed events; never auto-commit.',scan_depth=None,token_budget=None,min_activations=None,max_recursion_steps=None,entries=[entry])

# Confirmed event journal: assistant-side deterministic simulation, not a native runtime.
def _action_digest(value):
    import hashlib, json
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')).hexdigest()


def _action_fields(value, fields):
    if type(value) is not dict or set(value) != set(fields.split()):
        raise ValueError('Expected exactly: '+fields)


def _action_id(value):
    if type(value) is not str or not re.fullmatch(r'[a-z][a-z0-9_]{0,31}',value):
        raise ValueError('Invalid action journal identifier')
    return value


def _action_int(value, low=0, high=LIMIT):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('Invalid bounded action journal integer')
    return value


def _action_map(value, maximum=128):
    if type(value) is not dict or len(value)>maximum:
        raise ValueError('Invalid bounded action journal map')
    for key in value: _action_id(key)
    return value


def _action_flags(value):
    if type(value) is not list or len(value)>128:
        raise ValueError('Invalid flag list')
    for flag in value: _action_id(flag)
    if len(set(value))!=len(value): raise ValueError('Duplicate flag')
    return set(value)


def simulate_actions(request):
    """Replay explicitly confirmed actions, producing an internal candidate state.

    No native calls, persistence, inferred events or player decisions. Replay the
    whole journal from the same authoritative initial state and rules; never
    append a generated state as a second independent authority.
    """
    _action_fields(request,'scope initial actions events')
    scope, initial, actions, events=(request[k] for k in ('scope','initial','actions','events'))
    _action_fields(scope,'world branch actor epoch')
    if any(type(v) is not str or not v.strip() or len(v)>128 for v in scope.values()):
        raise ValueError('Explicit world, branch, actor and epoch required')
    _action_fields(initial,'minute resources flags')
    _action_int(initial['minute'])
    resources=_action_map(initial['resources'])
    for r in resources.values():
        _action_fields(r,'value capacity unit')
        _action_int(r['capacity']); _action_int(r['value'],0,r['capacity'])
        if type(r['unit']) is not str or not r['unit'].strip() or len(r['unit'])>32:
            raise ValueError('Explicit resource unit required')
    known_flags=_action_flags(initial['flags'])
    _action_map(actions)
    for rule in actions.values():
        _action_fields(rule,'duration changes requires grants cooldown effect')
        _action_int(rule['duration']);_action_int(rule['cooldown'])
        for k,delta in _action_map(rule['changes']).items():
            if k not in resources: raise ValueError('Unknown resource')
            _action_int(delta,-LIMIT,LIMIT)
        known_flags.update(_action_flags(rule['requires']));known_flags.update(_action_flags(rule['grants']))
        if rule['effect'] is not None:
            _action_fields(rule['effect'],'id duration');_action_id(rule['effect']['id']);_action_int(rule['effect']['duration'],1)
    if len(known_flags)>256: raise ValueError('Too many distinct flags')
    if type(events) is not list or len(events)>512: raise ValueError('Expected at most 512 confirmed events')
    # Validate the entire input before simulation, including blocked actions.
    for ev in events:
        _action_fields(ev,'id action revision');_action_id(ev['id']);_action_id(ev['action']);_action_int(ev['revision'],0,512)
        if ev['action'] not in actions: raise ValueError('Unknown action')
    state=dict(minute=initial['minute'],resources=deepcopy(resources),flags=sorted(initial['flags']),effects={},cooldowns={},revision=0)
    baseline=_action_digest({k:request[k] for k in ('scope','initial','actions')})
    chain=baseline; seen={}; history=[]; checkpoints=[]
    def checkpoint(index):
        return dict(prefix=index,baseline_sha256=baseline,journal_sha256=chain,snapshot_sha256=_action_digest(state))
    checkpoints.append(checkpoint(0))
    for index, ev in enumerate(events,1):
        key, action=ev['id'],ev['action']; rule=actions[action]
        if key in seen:
            previous, original=seen[key]
            if previous!=ev: raise ValueError('Conflicting event ID reuse')
            result=dict(id=key,status='replayed',original_status=original['status'],reason=original.get('reason'))
        else:
            reason=None
            now=state['minute']; end=calculate('elapsed',dict(total=now,elapsed=rule['duration']))
            effect=rule['effect']; deadline=end+rule['cooldown']; expiry=end+effect['duration'] if effect else end
            if ev['revision']!=state['revision']: reason='stale_revision'
            elif not set(rule['requires']).issubset(state['flags']): reason='prerequisite'
            elif state['cooldowns'].get(action,0)>now: reason='cooldown'
            elif effect and state['effects'].get(effect['id'],0)>now: reason='effect_active'
            elif max(end,deadline,expiry)>LIMIT: reason='time_bounds'
            elif any(not 0<=state['resources'][k]['value']+delta<=state['resources'][k]['capacity'] for k,delta in rule['changes'].items()): reason='resource_bounds'
            if reason:
                result=dict(id=key,status='blocked',reason=reason)
            else:
                # Single atomic transition: validate every cost before any write.
                for k,delta in rule['changes'].items(): state['resources'][k]['value']+=delta
                state['minute']=end;state['revision']+=1
                state['flags']=sorted(set(state['flags'])|set(rule['grants']))
                state['effects']={k:v for k,v in state['effects'].items() if v>end}
                state['cooldowns']={k:v for k,v in state['cooldowns'].items() if v>end}
                if rule['cooldown']: state['cooldowns'][action]=deadline
                if effect: state['effects'][effect['id']]=expiry
                result=dict(id=key,status='committed')
            seen[key]=(ev,result)
        result=dict(result,revision=state['revision'],minute=state['minute'])
        history.append(result)
        chain=_action_digest([chain,ev]);checkpoints.append(checkpoint(index))
    return dict(mode='confirmed_action_simulation',scope=deepcopy(scope),snapshot=state,events=history,checkpoints=checkpoints,native_verified=False,free_release_certified=False,auto_commit=False)


def verify_checkpoint(request, checkpoint):
    """Reconstruct a supplied journal prefix; no native restore or branch merge."""
    _action_fields(checkpoint,'prefix baseline_sha256 journal_sha256 snapshot_sha256')
    _action_fields(request,'scope initial actions events')
    if type(request['events']) is not list or len(request['events'])>512:
        raise ValueError('Expected bounded event journal')
    prefix=_action_int(checkpoint['prefix'],0,len(request['events']))
    candidate=dict(request,events=request['events'][:prefix]);result=simulate_actions(candidate)
    if result['checkpoints'][-1]!=checkpoint: raise ValueError('Checkpoint does not match replayed prefix')
    return result['snapshot']
