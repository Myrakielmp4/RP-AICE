"""Manual editor copy sheets, not native imports. No external actions or HTML assumptions."""
from urllib.parse import urlsplit
import re


def render_publication(request):
    if not isinstance(request,dict):raise ValueError('Expected publication request object')
    k=request.get('kind')
    if k not in ('collection','post','prompt'):raise ValueError('Expected collection, post or prompt')
    def required(key):
        v=request.get(key)
        if not isinstance(v,str) or not v.strip():raise ValueError(key+' must be nonblank text')
        return v
    def optional(key):
        v=request.get(key,'')
        if not isinstance(v,str):raise ValueError(key+' must be text')
        return v
    def label(value):
        if not isinstance(value,str) or not value.strip() or '\n' in value or '\r' in value:raise ValueError('Resource name must be a single nonblank line')
        return re.sub(r'([\\`*_{}\[\]()<>#!|])',r'\\\1',value)
    def items(key):
        seq=request.get(key,[])
        if not isinstance(seq,list):raise ValueError(key+' must be a list')
        result=[]
        for item in seq:
            if not isinstance(item,dict):raise ValueError('Expected resource object')
            name=label(item.get('name'));desc=item.get('description','');url=item.get('url')
            if not isinstance(desc,str):raise ValueError('Resource description must be text')
            if url is not None:
                if not isinstance(url,str) or re.search(r'[\s<>\\()]',url):raise ValueError('Invalid link syntax')
                try:u=urlsplit(url)
                except ValueError:raise ValueError('Invalid link') from None
                if u.scheme!='https' or not u.hostname or u.username or u.password:raise ValueError('Use supplied HTTPS links only')
                name=f'[{name}](<{url}>)'
            result.append('- **'+name+'**'+(' — '+desc.strip() if desc.strip() else ''))
        return result
    instructions=['Enter fields manually in the Saucepan editor. Preview rendering and visibility before publishing.','Markdown is a portable authoring layout; editor support for individual syntax is not verified. No auto-publication.']
    if k=='collection':
        name=required('name');body=required('description');companions=items('companions');books=items('lorebooks');mode=request.get('lorebook_display','companion_lorebooks')
        if mode not in ('companion_lorebooks','custom_lorebooks','none'):raise ValueError('Unknown collection display mode')
        if companions:body+='\n\n## Companions\n\n'+'\n'.join(companions)
        if books and mode!='none':body+='\n\n## Lorebooks\n\n'+'\n'.join(books)
        fields={'name':name,'description':body};instructions.extend(['Select the intended companions manually.','Lorebook display choice: '+mode+'. Verify current UI label and select actual resources.'])
    elif k=='post':fields={'title':required('title'),'body':required('body')}
    else:
        fields={'title':required('title'),'description':optional('description'),'prompt':required('prompt')};instructions.append('Keep public description separate from the actual model-facing prompt. Field labels and limits are editorial, not an attested native schema.')
    if 'access_level' in request:
        access=request['access_level']
        if access not in ('private','unlisted','public','development'):raise ValueError('Unknown intended visibility')
        instructions.append('Intended visibility: '+access+' (verify available editor options).')
    else:instructions.append('Keep private/draft where supported until reviewed.')
    copy_sheet='# '+k.title()+' — copy sheet\n\n'+'\n\n---\n\n'.join('## '+key.replace('_',' ').title()+'\n\n'+value for key,value in fields.items())+'\n'
    return {'kind':k,'delivery':'manual_editor','native_payload':None,'native_verified':False,'fields':fields,'copy_sheet':copy_sheet,'setup':instructions,'scope':'Editorial fields only; not a native schema or import file.'}
