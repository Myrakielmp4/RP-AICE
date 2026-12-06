"""Compact, copyable, version-bound chat transport; not encryption/authentication."""
import re, zlib
from .game_save import validate_profile, ident, digest, check_state, check_values, exact


def header(p, checkpoint):
    validate_profile(p); ident(checkpoint)
    return '|'.join(('RPS1',p['game'],p['ruleset'],digest(p),checkpoint))

def escape(s):
    return re.sub(r'[%|\x00-\x1f\x7f]',lambda m:'%%%02X'%ord(m[0]),s)

def unescape(s):
    v=re.sub(r'%([0-9A-F]{2})',lambda m:chr(int(m[1],16)),s)
    if escape(v)!=s:raise ValueError('Invalid/noncanonical text escape')
    return v

def checksum(h,body):
    return '%08x'%(zlib.adler32((h+'\n'+body).encode('utf-8'))&0xffffffff)

def row(p,d,values,checkpoint):
    h=header(p,checkpoint);fields=p['domains'].get(d)
    if fields is None:raise ValueError('Unknown domain')
    check_values(fields,values)
    parts=[d]
    for k,s in sorted(fields.items()):
        v=values[k];parts.append(str(v) if s['type']=='integer' else ('1' if v else '0') if s['type']=='boolean' else escape(v))
    body='|'.join(parts);return body+'|'+checksum(h,body)

def pack(p,state,checkpoint):
    h=header(p,checkpoint);check_state(p,state)
    return '/load\n'+h+'\n'+'\n'.join(row(p,d,state[d],checkpoint) for d in sorted(state))

def unpack(p,text):
    validate_profile(p)
    if not isinstance(text,str):raise ValueError('Expected complete chat block')
    lines=text.split('\n');ds=sorted(p['domains'])
    if len(lines)!=len(ds)+2 or lines[0]!='/load':raise ValueError('Missing/extra rows or invalid command')
    checkpoint=lines[1].split('|')[-1];h=header(p,checkpoint)
    if lines[1]!=h:raise ValueError('Incompatible header')
    out={}
    for d,line in zip(ds,lines[2:]):
        fields=p['domains'][d];parts=line.split('|')
        if len(parts)!=len(fields)+2 or parts[0]!=d:raise ValueError('Unexpected domain or field count')
        if checksum(h,'|'.join(parts[:-1]))!=parts[-1]:raise ValueError('Row checksum mismatch: '+d)
        values={}
        for (k,s),v in zip(sorted(fields.items()),parts[1:-1]):
            if s['type']=='integer':
                if not re.fullmatch(r'0|-?[1-9][0-9]{0,9}',v):raise ValueError('Invalid integer')
                values[k]=int(v)
            elif s['type']=='boolean':
                if v not in ('0','1'):raise ValueError('Invalid boolean')
                values[k]=v=='1'
            else:values[k]=unescape(v)
        out[d]=check_values(fields,values)
        if row(p,d,values,checkpoint)!=line:raise ValueError('Noncanonical row')
    return {'state':out,'checkpoint':checkpoint,'native_verified':False,'atomic_across_domains':False}

def pack_request(r):
    exact(r,('profile','state','checkpoint'));return {'savestate':pack(r['profile'],r['state'],r['checkpoint']),'native_verified':False}

def unpack_request(r):
    exact(r,('profile','savestate'));return unpack(r['profile'],r['savestate'])
