from .game_save import exact
from .chat_save import unpack
def transfer(r):
    exact(r,('profile','savestate','source','target'))
    if {r['source'],r['target']}!={'janitor','saucepan'}:raise ValueError('Unsupported route')
    out=unpack(r['profile'],r['savestate'])
    if r['target']=='saucepan' and any(len(f)>15 for f in r['profile']['domains'].values()):raise ValueError('Domain exceeds reported budget')
    return {**out,'savestate':r['savestate'],'source':r['source'],'target':r['target']}
