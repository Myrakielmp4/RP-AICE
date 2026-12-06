"""Optional source/evidence integrity check. Not a semantic or native validator."""
import hashlib
import json

STATUSES = {'preserved', 'paraphrased', 'missing', 'contradicted', 'ambiguous', 'unknown'}
FACT_FIELDS = {'id', 'source', 'quote', 'continuity', 'audience', 'placements'}
OBS_FIELDS = {'fact', 'placement', 'status', 'quote', 'reason'}


def require_object(value, fields, label):
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError(f'{label}: expected exactly {sorted(fields)}')


def nonblank(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{label}: expected nonblank text')
    return value


def text_map(value, label):
    if not isinstance(value, dict):
        raise ValueError(f'{label}: expected object mapping IDs to text')
    for key, text in value.items():
        nonblank(key, label+' ID')
        if not isinstance(text, str):
            raise ValueError(f'{label}: expected text at {key}')
    return value


def digest(value):
    encoded = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')
    return hashlib.sha256(encoded).hexdigest()


def review_canon(request):
    """Check explicit source and destination quotes; accept semantic conclusions only as assertions."""
    require_object(request, {'sources', 'facts', 'destinations', 'observations'}, 'request')
    sources = text_map(request['sources'], 'sources')
    destinations = text_map(request['destinations'], 'destinations')
    facts = request['facts']
    observations = request['observations']
    if not isinstance(facts, list) or not facts or len(facts) > 1024:
        raise ValueError('facts: expected 1–1024 records (local bound)')
    if not isinstance(observations, list) or len(observations) > 8192:
        raise ValueError('observations: expected at most 8192 records (local bound)')
    if sum(len(x) for m in (sources, destinations) for x in m.values()) > 4_000_000:
        raise ValueError('local text bound exceeded')
    canonical = {}
    obligations = set()
    for fact in facts:
        require_object(fact, FACT_FIELDS, 'fact')
        for field in FACT_FIELDS - {'placements'}:
            nonblank(fact[field], f'fact.{field}')
        ident = fact['id']
        if ident in canonical:
            raise ValueError(f'duplicate fact: {ident}')
        if fact['source'] not in sources or fact['quote'] not in sources[fact['source']]:
            raise ValueError(f'unbound source quote: {ident}')
        placements = fact['placements']
        if not isinstance(placements, list) or not placements or len(placements) > 64:
            raise ValueError(f'invalid placements: {ident}')
        for placement in placements:
            nonblank(placement, 'placement')
        if len(set(placements)) != len(placements):
            raise ValueError(f'duplicate placement: {ident}')
        canonical[ident] = dict(fact, placements=sorted(placements))
        obligations.update((ident, p) for p in placements)
        if len(obligations) > 8192:
            raise ValueError('local placement bound exceeded')
    reviewed = {}
    for obs in observations:
        require_object(obs, OBS_FIELDS, 'observation')
        for field in OBS_FIELDS - {'quote'}:
            nonblank(obs[field], f'observation.{field}')
        key = (obs['fact'], obs['placement'])
        if key not in obligations or key in reviewed:
            raise ValueError(f'unknown or duplicate observation: {key}')
        status = obs['status']
        quote = obs['quote']
        if status not in STATUSES or not isinstance(quote, str):
            raise ValueError(f'invalid observation: {key}')
        if status != 'unknown' and key[1] not in destinations:
            raise ValueError(f'destination unavailable: {key}')
        if status not in {'unknown', 'missing'}:
            nonblank(quote, 'destination quote')
        if quote and (key[1] not in destinations or quote not in destinations[key[1]]):
            raise ValueError(f'unbound destination quote: {key}')
        reviewed[key] = dict(obs)
    unreviewed = [{'fact':f, 'placement':p} for f,p in sorted(obligations - reviewed.keys())]
    uncertain = [reviewed[k] for k in sorted(reviewed) if reviewed[k]['status'] in {'ambiguous','unknown'}]
    issues = [reviewed[k] for k in sorted(reviewed) if reviewed[k]['status'] in {'missing','contradicted'}]
    complete = not unreviewed and not uncertain
    return {'baseline_sha256':digest({'sources':sources,'facts':[canonical[k] for k in sorted(canonical)]}),
            'destination_sha256':digest(destinations),'obligation_count':len(obligations),
            'recorded_count':len(reviewed),'complete':complete,
            'editorial_status':'issues' if issues else 'reviewed_preserved' if complete else 'incomplete',
            'unreviewed':unreviewed,'uncertain':uncertain,'issues':issues,
            'observations':[reviewed[k] for k in sorted(reviewed)],
            'semantic_certification':False,'native_verified':False,
            'scope':'Source/destination quote integrity and coverage only; semantic judgments are reviewer assertions.'}
