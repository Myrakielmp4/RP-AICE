"""Conservative offline preset and prompt-plan checks; never assemble a live prompt."""


def _int(value, minimum=0):
    return type(value) is int and value >= minimum


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _result(errors, warnings, **fields):
    return {'valid': not errors, 'errors': errors, 'warnings': warnings, **fields}


def audit_preset(preset):
    """Check the supported native Chat Completion preset subset, without echoing content."""
    errors, warnings = [], []
    def err(code, path): errors.append({'code': code, 'path': path})
    def warn(code, path): warnings.append({'code': code, 'path': path})
    if not isinstance(preset, dict):
        err('expected_object', '$')
        return _result(errors, warnings, prompt_capacity=None, scope_count=0)
    # Native exports may include passwords, headers, custom request bodies and endpoints.
    # Never echo their values, prompt text, custom identifiers or backend identifiers.
    connection_fields = ('proxy_password', 'reverse_proxy', 'custom_url', 'custom_include_headers',
                         'custom_include_body', 'custom_exclude_body', 'api_key', 'apiKey', 'authorization')
    if any(preset.get(key) not in (None, '', {}, []) for key in connection_fields):
        warn('connection_fields', '$')
    context, reserve = preset.get('openai_max_context'), preset.get('openai_max_tokens')
    capacity = None
    if not _int(context, 1): err('invalid_context', 'openai_max_context')
    if not _int(reserve): err('invalid_response_reserve', 'openai_max_tokens')
    if _int(context, 1) and _int(reserve):
        if reserve == 0: warn('unresolved_zero_response', 'openai_max_tokens')
        elif reserve >= context: err('no_prompt_capacity', 'openai_max_tokens')
        else: capacity = context - reserve
    if not _text(preset.get('chat_completion_source')):
        warn('backend_unconfirmed', 'chat_completion_source')
    prompts = preset.get('prompts')
    identifiers = set()
    if not isinstance(prompts, list):
        err('expected_array', 'prompts'); prompts = []
    for i, prompt in enumerate(prompts):
        path = f'prompts[{i}]'
        if not isinstance(prompt, dict): err('expected_object', path); continue
        ident = prompt.get('identifier')
        if not _text(ident): err('invalid_identifier', path)
        elif ident in identifiers: err('duplicate_identifier', path)
        else: identifiers.add(ident)
        for field in ('marker', 'system_prompt', 'forbid_overrides'):
            if field in prompt and type(prompt[field]) is not bool: err('invalid_boolean', path+'.'+field)
        if 'role' in prompt and prompt['role'] not in ('system', 'user', 'assistant'):
            err('unsupported_role', path+'.role')
        if 'content' in prompt and not isinstance(prompt['content'], str): err('invalid_content', path+'.content')
        if prompt.get('marker') is not True and not isinstance(prompt.get('content'), str):
            err('missing_content', path)
        if 'injection_depth' in prompt and not _int(prompt['injection_depth']): err('invalid_depth', path+'.injection_depth')
        if 'injection_position' in prompt or 'injection_trigger' in prompt:
            warn('injection_runtime_review', path)
    orders = preset.get('prompt_order')
    scopes = set()
    if not isinstance(orders, list) or not orders:
        err('missing_order', 'prompt_order'); orders = []
    for i, scope in enumerate(orders):
        path = f'prompt_order[{i}]'
        if not isinstance(scope, dict): err('expected_object', path); continue
        cid = scope.get('character_id')
        if not _int(cid): err('invalid_scope', path)
        elif cid in scopes: err('duplicate_scope', path)
        else: scopes.add(cid)
        rows = scope.get('order')
        if not isinstance(rows, list): err('expected_array', path+'.order'); continue
        seen, enabled = set(), set()
        for j, row in enumerate(rows):
            pos = f'{path}.order[{j}]'
            if not isinstance(row, dict): err('expected_object', pos); continue
            ident = row.get('identifier')
            if not _text(ident): err('invalid_identifier', pos); continue
            if ident in seen: err('duplicate_order_reference', pos)
            seen.add(ident)
            if ident not in identifiers: err('unknown_order_reference', pos)
            if type(row.get('enabled')) is not bool: err('invalid_enabled', pos)
            elif row['enabled']: enabled.add(ident)
        if 'chatHistory' not in enabled: warn('history_disabled', path)
        if 'charDescription' not in enabled: warn('character_description_disabled', path)
        if 'main' not in enabled: warn('main_disabled', path)
        if not enabled: warn('empty_enabled_order', path)
    return _result(errors, warnings, prompt_capacity=capacity, scope_count=len(scopes),
                   evidence_scope='Static subset only; no prompt rendering, provider connection or tokenizer execution.')


def audit_prompt_plan(plan):
    """Budget a supplied, disjoint list of prompt sections using explicit total-window caps.

    Null is unknown, never unlimited. No estimated tokenizer or truncation engine.
    All limits must be total context windows; provider output-only limits are separate.
    """
    errors, warnings = [], []
    def err(code, path): errors.append({'code': code, 'path': path})
    def warn(code, path): warnings.append({'code': code, 'path': path})
    if not isinstance(plan, dict):
        err('expected_object', '$'); return _result(errors, warnings, status='invalid')
    api = plan.get('api')
    if api not in ('chat_completion', 'text_completion'): err('invalid_api', 'api')
    for key in ('model', 'backend'):
        if not _text(plan.get(key)): err('missing_identity', key)
    if plan.get('basis') not in ('measured', 'estimate', 'mixed'): err('invalid_basis', 'basis')
    for key in ('context_template', 'instruct_template', 'prompt_manager'):
        val = plan.get(key)
        if val is not None and not _text(val): err('invalid_template_reference', key)
    if api == 'chat_completion' and any(plan.get(k) is not None for k in ('context_template','instruct_template')):
        err('wrong_active_template_family', 'api')
    if api == 'text_completion' and plan.get('prompt_manager') is not None:
        err('wrong_active_template_family', 'api')
    limits = []
    for key in ('context_limit', 'backend_limit', 'preset_context'):
        value = plan.get(key)
        if value is None: warn('unknown_limit', key)
        elif not _int(value, 1): err('invalid_limit', key)
        else: limits.append(value)
    reserve, padding = plan.get('response_reserve'), plan.get('padding')
    for key, value in (('response_reserve', reserve), ('padding', padding)):
        if value is None: warn('unknown_count', key)
        elif not _int(value, 1 if key == 'response_reserve' else 0): err('invalid_count', key)
    sections = plan.get('sections')
    if not isinstance(sections, list) or not sections:
        err('missing_sections', 'sections'); sections = []
    seen, unknown = set(), False
    total, required_total, required_unknown = 0, 0, False
    for i, section in enumerate(sections):
        path = f'sections[{i}]'
        if not isinstance(section, dict): err('expected_object', path); continue
        ident = section.get('id')
        if not _text(ident): err('invalid_identifier', path)
        elif ident in seen: err('duplicate_section', path)
        else: seen.add(ident)
        required = section.get('required')
        if type(required) is not bool: err('invalid_required', path)
        count = section.get('tokens')
        if count is None:
            unknown = True; required_unknown |= required is True; warn('unknown_count', path)
        elif not _int(count): err('invalid_count', path)
        else:
            total += count
            if required is True: required_total += count
    if errors: return _result(errors, warnings, status='invalid', effective_context=None, prompt_capacity=None, headroom=None)
    context = min(limits) if len(limits) == 3 else None
    upper_bound = min(limits) if limits else None
    overhead = reserve + padding if reserve is not None and padding is not None else None
    cap = context - overhead if context is not None and overhead is not None else None
    # Even incomplete data can establish overflow against a known upper bound.
    known_overhead = (reserve or 0) + (padding or 0)
    overflow = upper_bound is not None and (known_overhead >= upper_bound or total + known_overhead > upper_bound)
    required_overflow = True if upper_bound is not None and (known_overhead >= upper_bound or required_total + known_overhead > upper_bound) else (False if cap is not None and not required_unknown else None)
    status = 'overflow' if overflow else 'unknown' if cap is None or unknown else 'fits_declared_counts'
    return _result(errors, warnings, status=status, effective_context=context, known_context_upper_bound=upper_bound,
                   prompt_capacity=cap, known_section_tokens=total, known_required_tokens=required_total,
                   required_overflow=required_overflow, headroom=cap-total if cap is not None and not unknown else None,
                   evidence_scope='Arithmetic on user-supplied disjoint counts; no live provider limits, rendering or automatic trimming.')
