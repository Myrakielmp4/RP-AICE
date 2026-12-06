"""Generate bounded, standalone onInput hook from a reviewed built-in template."""
import json,re

def build_counter(name,maximum):
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,31}',name) or name in ('constructor','prototype'):raise ValueError('Invalid counter name')
    if type(maximum) is not int or not 1<=maximum<=1000000:raise ValueError('Invalid counter maximum')
    return '''// ADAICE generated onInput example; paste as Input hook, no Library needed.
// Local actionCount monotonicity assumption; verify retry/undo in native Script Test.
const modifier = (text) => {
  const key = %s;
  const max = %d;
  const n = info.actionCount;
  if (!Number.isSafeInteger(n) || n < 0 || !text || text === 'stop') return { text };
  if (!state.rpAiceCounters || typeof state.rpAiceCounters !== 'object' || Array.isArray(state.rpAiceCounters)) state.rpAiceCounters = {};
  const old = Object.prototype.hasOwnProperty.call(state.rpAiceCounters, key) ? state.rpAiceCounters[key] : null;
  const valid = old && Number.isSafeInteger(old.count) && old.count >= 0 && Number.isSafeInteger(old.lastAction) && old.lastAction >= 0;
  if (!valid || n > old.lastAction) {
    state.rpAiceCounters[key] = { count: Math.min(max, (valid ? old.count : 0) + 1), lastAction: n };
  }
  return { text };
};
modifier(text)
'''%(json.dumps(name),maximum)
