"""Conservative structured completion analysis for standalone JS source.

Models *normal completion* of statements in functions/blocks; this is not an
ECMAScript AST or ESLint code-path graph. It resolves simple switch arms with a
default label; loops, labels, generators and unknown constructs continue to be
treated conservatively. Such
uncertainty must not lead to destructive suggestions or a hard release gate.

The recognized cases are drawn from the intent and positive/negative tests of
ESLint 10.15.0 lib/rules/no-unreachable.js (not copied code).
"""
from .common import finding, linecol
from .js_scope import _pairs

_CONTROL_HEADS = {'for', 'while', 'if', 'switch', 'catch', 'with'}


class _Completion:
    def __init__(self, source, tokens):
        self.source = source
        self.tokens = tokens
        self.v = [t.value for t in tokens]
        self.n = len(tokens)
        self.pairs = _pairs(tokens)
        self.findings = []
        self.checked = 0
        self.branch_exits = 0
        self.switches_analyzed = 0
        self.switches_terminal = 0
        self.switches_uncertain = 0
        self.loops_analyzed = 0
        self.loops_proven_non_fallthrough = 0
        self._seen_unreachable = set()

    def _issue(self, i):
        if i in self._seen_unreachable or i >= self.n:
            return
        self._seen_unreachable.add(i)
        self.findings.append(finding('JS_UNREACHABLE', 'important',
            'Instruction inaccessible après une sortie certaine du bloc',
            *linecol(self.source, self.tokens[i].pos), 'structural'))

    def _next(self, i):
        """Locate a statement's end without treating nested braces as statements."""
        j = i
        while j < self.n:
            if self.v[j] == ';':
                return j + 1
            if self.v[j] in ('(', '[', '{') and j in self.pairs:
                j = self.pairs[j] + 1
                continue
            if self.v[j] == '}':
                return j
            j += 1
        return j

    def _hoisted_only(self, start, end):
        """After a terminator, only uninitialized `var`/function declarations
        have no executable initializer. This follows ESLint's documented cases.
        """
        v = self.v
        if v[start] == 'function' or (v[start] == 'async' and start+1 < end and v[start+1] == 'function'):
            return True
        if v[start] != 'var':
            return False
        j = start + 1
        # Only simple comma-separated names without initializers.
        want_id = True
        while j < end:
            x = v[j]
            if x == ';':
                break
            if want_id:
                if self.tokens[j].kind != 'id':
                    return False
                want_id = False
            elif x == ',':
                want_id = True
            else:
                return False
            j += 1
        return not want_id

    def _constant_true_loop(self, keyword, opening, close):
        """Recognize only unambiguously infinite while/for headers.

        No truthy coercion guesses, constant folding, or side effect analysis.
        """
        v = self.v
        if keyword == 'while':
            return v[opening+1:close] == ['true']
        if keyword != 'for':
            return False
        semis = []
        j = opening + 1
        while j < close:
            if v[j] == ';':
                semis.append(j)
            if v[j] in ('(', '[', '{') and j in self.pairs:
                j = self.pairs[j] + 1
            else:
                j += 1
        if len(semis) != 2:
            return False  # for...of/in; unknown header
        cond = v[semis[0]+1:semis[1]]
        return not cond or cond == ['true']

    def _potential_break(self, start, end):
        """Broad, conservative break check (may be a nested switch/loop)."""
        return any(self.v[k] == 'break' for k in range(start, end))

    def _switch(self, opening, close):
        """Conservative switch completion, evaluated from each entry label.

        An exhaustive switch with a default is terminal only if *every* case
        entry unconditionally reaches return/throw (possibly via fallthrough).
        Break/continue and uncertain constructs are treated as possible normal
        completion so they cannot create false unreachable reports. This is a
        bounded structured analysis, not a switch CFG.
        """
        self.switches_analyzed += 1
        v = self.v
        labels = []
        j = opening + 1
        has_default = False
        while j < close:
            x = v[j]
            if x in ('case', 'default'):
                label_start = j
                if x == 'default':
                    has_default = True
                    if j + 1 >= close or v[j+1] != ':':
                        self.switches_uncertain += 1
                        return True
                    colon = j + 1
                else:
                    k = j + 1
                    ternary_depth = 0
                    colon = None
                    while k < close:
                        if v[k] in ('(', '[', '{') and k in self.pairs:
                            k = self.pairs[k] + 1
                            continue
                        if v[k] == '?':
                            ternary_depth += 1
                        elif v[k] == ':':
                            if ternary_depth:
                                ternary_depth -= 1
                            else:
                                colon = k
                                break
                        k += 1
                    if colon is None:
                        self.switches_uncertain += 1
                        return True
                labels.append((label_start, colon+1))
                j = colon + 1
                continue
            if x in ('(', '[', '{') and j in self.pairs:
                j = self.pairs[j] + 1
            else:
                j += 1
        if not labels:
            return True
        can_normal_after = True  # Falling off the final case is normal.
        any_entry_normal = not has_default  # A value may match no case.
        for i in range(len(labels)-1, -1, -1):
            start = labels[i][1]
            end = labels[i+1][0] if i+1 < len(labels) else close
            # Analyze instructions inside the arm (including dead statements).
            completes = self._block(start, end)
            # `break` may exit the switch, and `continue` can exit a containing
            # loop. Even nested occurrences make the analysis less precise,
            # but never accidentally stricter.
            uncertain_jump = any(v[k] in ('break','continue') for k in range(start,end))
            arm_may_normal = uncertain_jump or (completes and can_normal_after)
            any_entry_normal = any_entry_normal or arm_may_normal
            can_normal_after = arm_may_normal
        if not any_entry_normal:
            self.switches_terminal += 1
        return any_entry_normal

    def _statement(self, i, limit):
        """Return (next position, may complete normally, hoist only)."""
        v = self.v
        if i >= limit:
            return i, True, False
        x = v[i]
        if x == ';':
            return i+1, True, False
        if x == '{' and i in self.pairs:
            close = self.pairs[i]
            if close > limit:
                return limit, True, False
            completes = self._block(i+1, close)
            return close+1, completes, False
        if x == 'if' and i+1 < limit and v[i+1]=='(' and i+1 in self.pairs:
            test_end = self.pairs[i+1] + 1
            if test_end >= limit:
                return limit, True, False
            cons_end, cons_ok, _ = self._statement(test_end,limit)
            if cons_end < limit and v[cons_end] == 'else':
                alt_end, alt_ok, _ = self._statement(cons_end+1,limit)
                if not cons_ok and not alt_ok:
                    self.branch_exits += 1
                return alt_end, cons_ok or alt_ok, False
            return cons_end, True, False
        if x == 'try' and i+1 < limit and v[i+1]=='{':
            pos, try_ok, _ = self._statement(i+1,limit)
            catch_ok = None
            if pos < limit and v[pos]=='catch':
                pos+=1
                if pos<limit and v[pos]=='(' and pos in self.pairs:
                    pos=self.pairs[pos]+1
                if pos<limit and v[pos]=='{':
                    pos,catch_ok,_=self._statement(pos,limit)
            finally_ok=True
            if pos<limit and v[pos]=='finally':
                if pos+1<limit and v[pos+1]=='{':
                    pos,finally_ok,_=self._statement(pos+1,limit)
                else:
                    return limit, True, False
            completes=finally_ok and (try_ok or catch_ok is True)
            return pos,completes,False
        if x in ('for','while','switch','with') and i+1<limit and v[i+1]=='(' and i+1 in self.pairs:
            pos=self.pairs[i+1]+1
            if pos<limit:
                if x=='switch' and v[pos]=='{' and pos in self.pairs:
                    close=self.pairs[pos]
                    return close+1,self._switch(pos,close),False
                end,_,_=self._statement(pos,limit)
                if x in ('while','for'):
                    self.loops_analyzed += 1
                    if self._constant_true_loop(x,i+1,self.pairs[i+1]) and not self._potential_break(pos,end):
                        self.loops_proven_non_fallthrough += 1
                        return end,False,False
                return end,True,False
            return limit,True,False
        if x=='do' and i+1<limit:
            body_start=i+1
            pos,body_completes,_=self._statement(body_start,limit)
            body_end=pos
            if pos<limit and v[pos]=='while' and pos+1<limit and v[pos+1]=='(' and pos+1 in self.pairs:
                pos=self.pairs[pos+1]+1
                if pos<limit and v[pos]==';':pos+=1
                self.loops_analyzed += 1
                if not body_completes and not self._potential_break(body_start,body_end) and not any(v[k] == 'continue' for k in range(body_start,body_end)):
                    self.loops_proven_non_fallthrough += 1
                    return pos,False,False
            return pos,True,False
        if x in ('function', 'class') or (x=='async' and i+1<limit and v[i+1]=='function'):
            pos=i+1
            while pos<limit:
                if v[pos]=='(' and pos in self.pairs:
                    pos=self.pairs[pos]+1;continue
                if v[pos]=='{' and pos in self.pairs:
                    return self.pairs[pos]+1,True,x!='class'
                if v[pos] == ';':
                    break
                pos+=1
            return self._next(i),True,False
        if x in ('return','throw'):
            # Restricted production: a newline immediately after `return`
            # triggers automatic semicolon insertion. `throw` plus a newline
            # is syntax-invalid and rejected by Node before this analysis.
            if x == 'return' and i+1 < limit:
                gap = self.source[self.tokens[i].pos+len(x):self.tokens[i+1].pos]
                if '\n' in gap or '\r' in gap:
                    return i+1,False,False
            return self._next(i),False,False
        if x in ('break','continue'):
            # Terminates the *local* block. Outer loop and switch retain the
            # possibility of normal completion (and labelled breaks are not
            # resolved). Report only within this block.
            return self._next(i),False,False
        # Labels, unknown statement forms and expressions are handled
        # conservatively, never assumed to be terminal.
        end=self._next(i)
        return (end if end>i else i+1),True,self._hoisted_only(i,end)

    def _block(self, start, end):
        i=start
        live=True
        self.checked+=1
        marked=False
        while i<end:
            if self.v[i] == ';':
                i+=1;continue
            nxt,completes,hoisted=self._statement(i,end)
            if nxt<=i:
                nxt=i+1
            if not live and not hoisted and not marked:
                self._issue(i)
                marked=True
            if live:
                live=completes
            i=nxt
        return live

    def _function_bodies(self):
        v=self.v; n=self.n; p=self.pairs; result=set()
        for i,x in enumerate(v):
            if x=='function':
                j=i+1
                if j<n and v[j]=='*':j+=1
                if j<n and self.tokens[j].kind=='id':j+=1
                if j<n and v[j]=='(' and j in p:
                    k=p[j]+1
                    if k<n and v[k]=='{' and k in p:result.add(k)
            if x=='=>' and i+1<n and v[i+1]=='{' and i+1 in p:
                result.add(i+1)
        return result

    def run(self):
        self._block(0,self.n)
        for opening in sorted(self._function_bodies()):
            self._block(opening+1,self.pairs[opening])
        return {'findings':self.findings,
                'metrics':{'blocks_checked':self.checked,
                           'certain_branch_exits':self.branch_exits,
                           'unreachable_ranges':len(self.findings),
                           'switches_analyzed':self.switches_analyzed,
                           'switches_proven_terminal':self.switches_terminal,
                           'switches_uncertain':self.switches_uncertain,
                           'loops_analyzed':self.loops_analyzed,
                           'loops_proven_non_fallthrough':self.loops_proven_non_fallthrough},
                'limitations':'Structured completion only; break/continue, labels, dynamic control flow and many ASI forms conservatively approximated.'}


def control_flow_js(source,tokens):
    return _Completion(source,tokens).run()
