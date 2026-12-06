"""Standalone declarative recipes derived from UI evidence; editor plans, not native imports."""
from .editor_plan import audit_editor_plan

def recipe_catalog():return ['reputation','progression','aspirations']
def recipe(name):
    def num(id,name,default,lo,hi):return {'id':id,'name':name,'type':'number','default':default,'min':lo,'max':hi,'integer':True}
    def text(id,name,default):return {'id':id,'name':name,'type':'text','default':default}
    def cmp(op,v,x):return {'op':op,'variable':v,'value':x}
    def group(*c):return {'op':'all','conditions':list(c)}
    def rule(id,cond,var,value):return {'id':id,'kind':'logic','condition':cond,'actions':[{'op':'set','variable':var,'value':value}]}
    def ch(key,title,body,cond=None):return {'key':key,'title':title,'text':body,'default_enabled':cond is None,**({'condition':cond} if cond else {})}
    rules=[]
    if name=='reputation':
        vs=[num('notoriety','Notoriety',0,0,100),text('threat','Threat','low')]
        bands=[('low',cmp('lte','notoriety',40)),('elevated',group(cmp('gt','notoriety',40),cmp('lte','notoriety',80))),('critical',cmp('gt','notoriety',80))]
        rules=[rule(k,c,'threat',k) for k,c in bands]
        chapters=[ch('core','Reputation — evidence and boundaries','The notoriety score is an agreed fictional measure, not evidence of a specific crime or proof of public knowledge. Assess actual witnesses, faction information and setting before changing NPC behavior.')]+[ch(k,'Reputation — '+k.title(),{'low':'Ordinary attention; do not manufacture hostility.','elevated':'Use heightened caution among people who actually have relevant knowledge.','critical':'Consider plausible scrutiny by informed factions, without forcing pursuit, combat or a player reaction.'}[k],cmp('eq','threat',k)) for k,_ in bands]
    elif name=='progression':
        vs=[num('progress','Confirmed Progress',0,0,10)]
        chapters=[ch('core','Progression — state and evidence','The progress index tracks explicitly established milestones; chat length does not advance it. A chapter gate supplies relevant guidance and never guarantees an outcome.'),ch('intro','Progression — introduction','Introduce the current goal and actionable circumstances without predetermining the player’s approach.',cmp('lt','progress',2)),ch('middle','Progression — development','Build on earned information and consequences; preserve alternative routes and unresolved questions.',group(cmp('gte','progress',2),cmp('lt','progress',5))),ch('end','Progression — resolution opportunity','Allow an earned resolution if the player and circumstances support it. Do not force closure or treat the index as automatic success.',cmp('gte','progress',5))]
    elif name=='aspirations':
        vs=[text('aspiration','Selected Aspiration','unspecified')]
        chapters=[ch('core','Aspirations — explicit selection','Use only an established aspiration. Goals influence character decisions without controlling the player. Keep wishes and fears contextual and revise only when supported.')]
        for k,body in [('family','Value established family ties, obligations and chosen commitments; avoid assuming marriage or children.'),('fortune','Consider financial security and opportunity without reducing the character to greed.'),('knowledge','Pursue meaningful learning and evidence; respect limits and competing commitments.'),('popularity','Consider social recognition and belonging without requiring universal approval.'),('romance','Consider reciprocal interest and established boundaries; no automatic attraction or commitment.')]:chapters.append(ch(k,'Aspirations — '+k.title(),body,cmp('eq','aspiration',k)))
        # Explicit literal markers via case-sensitive substring rules are not safe for quoted prose; use editor/confirmed state.
    else:raise ValueError('Unknown recipe')
    plan={'schema':'spaice.editor-plan/v1','variables':vs,'rules':{'before':rules,'after':[]},'lorebooks':[{'key':'route','default_enabled':True,'chapters':[{k:v for k,v in c.items() if k!='text'} for c in chapters]}]}
    return {'plan':plan,'audit':audit_editor_plan(plan),'lorebook_draft':{'name':'URE Recipe — '+name.title(),'content':[{'title':c['title'],'text':c['text']} for c in chapters]},'native_verified':False,'setup':'Set input state only from confirmed facts using the editor or authored control rule. Create/attach the lorebook, configure defaults and Enable if gates manually, and test all boundaries. This editorial plan is not an import file.'}
