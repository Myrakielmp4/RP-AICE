"""Deterministic HTML bio class audit/migration, independent of JanitorAI hashed CSS.

No current site class names are bundled. Only caller-supplied, reviewed one-step
mappings are applied to HTML class ATTRIBUTE TOKENS, never arbitrary text/CSS/JS.
"""
from __future__ import annotations
import difflib
import json
import re
from .common import sha

_CLASS_NAME=re.compile(r'[-_A-Za-z][-_A-Za-z0-9]*\Z')
_ATTR_NAME=re.compile(r'[A-Za-z_:][A-Za-z0-9_:.-]*')
_TAG_NAME=re.compile(r'[A-Za-z][A-Za-z0-9:-]*')
_TOKEN=re.compile(r'\S+')


def parse_class_mapping(content):
    """Accept explicit JSON object or strict [mappings] INI, never implicit site data."""
    if not isinstance(content,str) or len(content)>250_000:
        raise ValueError('Class mapping must be a bounded text document')
    stripped=content.lstrip('\ufeff \t\r\n')
    if stripped.startswith('{'):
        try:
            mapping=json.loads(stripped,object_pairs_hook=_unique_pairs)
        except (json.JSONDecodeError,TypeError) as exc:
            raise ValueError('Invalid JSON mapping') from exc
    else:
        mapping={};section=None
        for lineno,line in enumerate(content.splitlines(),1):
            line=line.strip().lstrip('\ufeff')
            if not line or line.startswith(('#',';')):continue
            if line.lower()=='[mappings]':
                if section is not None:raise ValueError('Duplicate [mappings]')
                section='mappings';continue
            if line.startswith('['):raise ValueError('Unknown mapping section at '+str(lineno))
            if section is None or '=' not in line:raise ValueError('Expected [mappings] and old = new at '+str(lineno))
            key,value=(x.strip() for x in line.split('=',1))
            if key in mapping:raise ValueError('Duplicate source class: '+key)
            mapping[key]=value
    if not isinstance(mapping,dict) or len(mapping)>2500:raise ValueError('Mapping object too large')
    for k,v in mapping.items():
        if not isinstance(k,str) or not isinstance(v,str) or not _CLASS_NAME.fullmatch(k) or not _CLASS_NAME.fullmatch(v):
            raise ValueError('Mapping entries must be single safe CSS class names')
    actual={k:v for k,v in mapping.items() if k!=v}
    if len(set(actual.values()))!=len(actual):raise ValueError('Several source classes map to the same destination')
    if any(k in actual and actual[k] in actual and actual.get(actual[k])==k for k in actual):
        raise ValueError('Cyclic class mapping')
    return mapping


def _unique_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('Duplicate class mapping key: '+str(k))
        out[k]=v
    return out


def _tag_end(html,at):
    quote=None;i=at
    while i<len(html):
        c=html[i]
        if quote:
            if c==quote:quote=None
        elif c in "\"'":quote=c
        elif c=='>':return i+1
        i+=1
    raise ValueError('Incomplete HTML opening tag or attribute quote')


def _classes_in_start_tag(tag,offset):
    """Return raw attribute content spans, not quoted attribute values embedded in other attrs."""
    pos=1;start=_TAG_NAME.match(tag,pos)
    if not start:return []
    pos=start.end();spans=[];seen=set()
    while pos<len(tag):
        if tag[pos] in '\t\r\n />':
            pos+=1;continue
        m=_ATTR_NAME.match(tag,pos)
        if not m:raise ValueError('Ambiguous HTML attribute syntax')
        name=m.group().lower();pos=m.end()
        while pos<len(tag) and tag[pos].isspace():pos+=1
        val_start=val_end=None
        if pos<len(tag) and tag[pos]=='=':
            pos+=1
            while pos<len(tag) and tag[pos].isspace():pos+=1
            if pos>=len(tag) or tag[pos]=='>':raise ValueError('Attribute lacks value')
            if tag[pos] in ('\"',"'"):
                delim=tag[pos];pos+=1;val_start=pos
                idx=tag.find(delim,pos)
                if idx<0:raise ValueError('Incomplete HTML attribute')
                val_end=idx;pos=idx+1
            else:
                val_start=pos
                while pos<len(tag) and tag[pos] not in ' \t\n\r>':pos+=1
                val_end=pos
                if tag[val_start:val_end].endswith('/') and tag[pos:pos+1]=='>':
                    # Unquoted class="foo/" is ambiguous with self-closing markup.
                    raise ValueError('Ambiguous unquoted self-closing attribute')
        if name=='class':
            if name in seen:raise ValueError('Duplicate class attribute in one tag')
            seen.add(name)
            if val_start is None:raise ValueError('Class attribute without value')
            spans.append((offset+val_start,offset+val_end))
    return spans


def _html_class_spans(source):
    if not isinstance(source,str):raise ValueError('HTML source must be text')
    result=[];pos=0
    while (at:=source.find('<',pos))>=0:
        if source.startswith('<!--',at):
            end=source.find('-->',at+4)
            if end<0:raise ValueError('Unclosed HTML comment')
            pos=end+3;continue
        if source.startswith('<![CDATA[',at):
            end=source.find(']]>',at+9)
            if end<0:raise ValueError('Unclosed CDATA')
            pos=end+3;continue
        if source.startswith(('<!','<?'),at) or source.startswith('</',at):
            pos=_tag_end(source,at);continue
        match=_TAG_NAME.match(source,at+1)
        if not match:
            pos=at+1;continue
        end=_tag_end(source,at)
        result.extend(_classes_in_start_tag(source[at:end],at))
        if match.group().lower() in ('script','style','textarea','title'):
            # Raw-text elements: do not interpret embedded <...> as tags.
            close=re.search(r'</\s*'+re.escape(match.group())+r'\s*>',source[end:],re.I)
            if close:
                pos=end+close.end();continue
            raise ValueError('Unclosed raw-text HTML element')
        pos=end
    return result


def audit_bio_classes(html):
    spans=_html_class_spans(html)
    found=sorted({m.group() for a,b in spans for m in _TOKEN.finditer(html[a:b])})
    return {'classes':found,'class_attributes':len(spans),
            'site_compatibility_verified':False,
            'scope':'HTML class tokens only; JanitorAI support/current CSS classes not verified',
            'sha256':sha(html)}


def migrate_bio_classes(html,mapping):
    if isinstance(mapping,str):mapping=parse_class_mapping(mapping)
    else:mapping=parse_class_mapping(json.dumps(mapping,ensure_ascii=False))
    spans=_html_class_spans(html);edits=[];changes=[]
    for a,b in spans:
        for match in _TOKEN.finditer(html[a:b]):
            token=match.group();replacement=mapping.get(token,token)
            if replacement!=token:
                lo=a+match.start();hi=a+match.end()
                edits.append((lo,hi,replacement))
                changes.append({'old':token,'new':replacement,'offset':lo})
    preview=html
    for lo,hi,repl in reversed(edits):preview=preview[:lo]+repl+preview[hi:]
    changed=preview!=html
    return {**audit_bio_classes(html),
            'mapping_count':len(mapping),'changes':changes,'changes_total':len(changes),
            'changed':changed,'preview':preview,'new_sha256':sha(preview),
            'diff':''.join(difflib.unified_diff(html.splitlines(True),preview.splitlines(True),fromfile='original',tofile='reviewed-mapping'))[:16000],
            'site_compatibility_verified':False,
            'automatic_current_class_discovery':False}
