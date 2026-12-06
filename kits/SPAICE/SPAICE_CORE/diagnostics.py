"""Saucepan Companion authoring diagnostics."""
import math,re

def companion_diagnostics(d,core_tokens=None,longest_scenario_tokens=None):
    def estimate(s):return math.ceil(len(s)/4) if isinstance(s,str) else 0
    def count(v, fallback):
        if v is None:return fallback
        if type(v) is not int or v<0:raise ValueError('Token counts must be nonnegative integers')
        return v
    core=count(core_tokens,estimate(d.get('card')))
    starts=d.get('starting_scenarios'); starts=starts if isinstance(starts,list) else []
    longest=count(longest_scenario_tokens,max((estimate(x.get('message')) for x in starts if isinstance(x,dict)),default=0))
    desc=d.get('full_description');words=len(re.findall(r"\b\w+(?:[-’']\w+)*\b",desc)) if isinstance(desc,str) else 0
    findings=[]
    def add(rule,location,message,confidence):findings.append(dict(rule=rule,location=location,message=message,severity='warning',confidence=confidence))
    if core>6000:add('HIGH_CONTEXT','card','Core above the reported 6000-token advisory threshold; review history/memory headroom.','supplied_count' if core_tokens is not None else 'heuristic')
    if core+longest<=5:add('LOW_CONTEXT','card + longest starting scenario','At or below the supplied 5-token warning example; actual cutoff unknown.','supplied_count' if core_tokens is not None and longest_scenario_tokens is not None else 'heuristic')
    if words<=3:add('SHORT_FULL_DESCRIPTION','full_description','At or below the supplied 3-word warning example; actual cutoff unknown. Review public promise and relevant warnings.','heuristic')
    return dict(metrics=dict(core_estimated_tokens=core,longest_scenario_estimated_tokens=longest,core_plus_longest_estimated_tokens=core+longest,full_description_words=words,core_count_source='supplied' if core_tokens is not None else 'ceil(chars/4)',scenario_count_source='supplied' if longest_scenario_tokens is not None else 'ceil(chars/4)'),findings=findings)
