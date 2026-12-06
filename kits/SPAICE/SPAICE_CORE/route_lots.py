"""Two independent authoring lots sharing a version-bound, text-only Maker packet.
Read-only reference Playbooks have no persistent facts and no dependency on live state.
"""
import re
from .catalog_economy import OperatingEconomy
from .catalog_lua import lua,native_candidate as master_candidate
from .portable_dungeon import PortableBreaker,native_candidate as breaker_candidate
from .chat_runtime import GUIDE as CHAT_GUIDE
from .breaker_equipment import guide as gear_guide
from .builder import build
from .game_save import digest

PAGE=12
class ReferenceBook:
    def __init__(self,m,b,role):
        if role not in ('master','breaker') or not isinstance(m,OperatingEconomy) or not isinstance(b,PortableBreaker) or b.maker.profile('maker')!=m.profile('maker') or b.equipment is None:raise ValueError('Matching equipped role pair required')
        self.role=role;self.field='catalog_report' if role=='master' else 'gear_reference';self.game=m.spec['game'];self.catalog_hash=m.hash
        self.rows={sector:[[i,m.items[i]['cost']] for i in m.ids if m.items[i]['sector']==sector and not m.items[i]['review_required']] for sector in range(1,len(m.spec['sectors'])+1)}
        self.rooms={i:[m.items[i]["sector"],r] for i,r in getattr(m,"rooms",{}).items() if not m.items[i]["review_required"]}
        self.gear={i:p for i,p in b.equipment.items() if not m.items[i]['review_required']}
        self.rates={i:m.rates.get(i,{'income':0,'upkeep':0}) for i in m.ids if not m.items[i]['review_required']} if role=='master' else {}
    def turn(self,state,message):
        report=None
        room=re.fullmatch(r"/roominfo ([1-9][0-9]{0,3})",message) if isinstance(message,str) and self.rooms else None
        if room:
            i=int(room[1]);p=self.rooms.get(i);report=f"static room; id={i}; sector={p[0]}; room={p[1]}; installed state unknown" if p else "No configured room reference."
        elif isinstance(message,str) and self.role=='master':
            match=re.fullmatch(r'/catalog ([1-9])(?: ([1-9][0-9]{0,2}))?',message)
            rate=re.fullmatch(r'/rate ([1-9][0-9]{0,3})',message)
            if rate:
                i=int(rate[1]);p=self.rates.get(i);report=f'static rate; id={i}; income={p["income"]}; upkeep={p["upkeep"]}; ownership unknown' if p is not None else 'No configured rate reference.'
            elif match:
                sec,page=int(match[1]),int(match[2] or 1);rows=self.rows.get(sec)
                if rows is None:report='No such sector.'
                else:
                    pages=max(1,(len(rows)+PAGE-1)//PAGE)
                    report='No such page.' if page>pages else f'static catalog; sector={sec}; page={page}/{pages}; id:dp='+(','.join(f'{i}:{cost}' for i,cost in rows[(page-1)*PAGE:page*PAGE]) or 'none')
        elif isinstance(message,str):
            match=re.fullmatch(r'/gearinfo ([1-9][0-9]{0,3})',message)
            if match:
                i=int(match[1]);p=self.gear.get(i);report=f'static gear; id={i}; protection={p["protection"]}; durability={p["durability"]}; possession unknown' if p else 'No configured gear reference.'
                if p and 'repair_supply' in p:report+=f'; service supplies={p["repair_supply"]}'
        if report is not None:return {self.field:report}
        return {self.field:''} if isinstance(state.get(self.field),str) and state[self.field] else {}
    def script(self):
        code='local field='+lua(self.field)+'\nlocal is_master='+lua(self.role=='master')+'\nlocal rows='+lua(self.rows if self.role=='master' else {})+'\nlocal gear='+lua(self.gear if self.role=='breaker' else {})+'\nlocal rooms='+lua(self.rooms)+'\nlocal rates='+lua(self.rates)+'\n'
        return code+REFERENCE_LUA
    def candidate(self):
        guide=('Read-only catalog: /catalog SECTOR or /catalog SECTOR PAGE lists up to 12 configured installation IDs and prices. This is static catalog data, NOT live affordability, ownership, or prerequisite status; use the Master core /inspect ID and /status for live state.' if self.role=='master' else 'Read-only equipment manual: /gearinfo ID reports the configured protective rating and maximum durability for that item. It does not prove possession, availability, location, current condition or discovery. Use the Breaker core /gear for carried equipment.')
        if self.role=='master':guide+=' /rate ID gives static income and upkeep per explicit cycle, not live cash or status.'
        if self.rooms:guide+=' /roominfo ID gives the static assigned sector and room, not live access or installation state.'
        guide+=' No persistent state. This report is transient, independent of gameplay and never part of the chat save. Ignore/clear it on any other message. No access to other Playbooks.'
        d={'name':self.game+(' Master Catalog Reference' if self.role=='master' else ' Breaker Equipment Reference'),'description':guide,'user_instructions':guide,'very_nsfw':False,'hide_on_owner_profile':True,'definition':{'variables':[{'id':self.field,'name':self.field,'type':'text','default':'','hide_from_status':False}],'rules':{'phase_1':[{'id':'reference_query','type':'logic','label':'Read-only reference query','condition':{'type':'always'},'actions':[{'type':'run_code','code':self.script()}]}],'phase_2':[]},'starting_context':{'lorebooks':[]},'starting_scenarios':[],'status_template':None,'prompt_template':None}}
        return build({'draft':d,'metadata':{},'reviewed':True})

REFERENCE_LUA=r'''
local msg=user_message;local out=nil
local room=type(msg)=="string" and next(rooms) and msg:match("^/roominfo ([1-9]%d*)$")
if room and #room<=4 then
 local i=tonumber(room);local r=rooms[i];out=r and string.format("static room; id=%d; sector=%d; room=%d; installed state unknown",i,r[1],r[2]) or "No configured room reference."
elseif type(msg)=="string" and is_master then
 local rate=msg:match("^/rate ([1-9]%d*)$")
 if rate and #rate<=4 then local i=tonumber(rate);local p=rates[i];out=p and string.format("static rate; id=%d; income=%d; upkeep=%d; ownership unknown",i,p.income,p.upkeep) or "No configured rate reference."
 else
 local sec,page=msg:match("^/catalog ([1-9]) ([1-9]%d*)$")
 if not sec then sec=msg:match("^/catalog ([1-9])$");page="1" end
 if sec and #page<=3 then
  sec=tonumber(sec);page=tonumber(page);local r=rows[sec]
  if not r then out="No such sector."
  else
   local pages=math.max(1,math.ceil(#r/12))
   if page>pages then out="No such page." else
    local items={};for k=(page-1)*12+1,math.min(page*12,#r) do items[#items+1]=string.format("%d:%d",r[k][1],r[k][2]) end
    out=string.format("static catalog; sector=%d; page=%d/%d; id:dp=",sec,page,pages)..(#items>0 and table.concat(items,",") or "none")
   end
  end
 end
 end
elseif type(msg)=="string" then
 local id=msg:match("^/gearinfo ([1-9]%d*)$")
 if id and #id<=4 then local i=tonumber(id);local p=gear[i];out=p and string.format("static gear; id=%d; protection=%d; durability=%d; possession unknown",i,p.protection,p.durability) or "No configured gear reference.";if p and p.repair_supply then out=out..string.format("; service supplies=%d",p.repair_supply) end end
end
if out~=nil then return {[field]=out} end
if type(state[field])=="string" and state[field]~="" then return {[field]=""} end
return {}
'''

def require_payload(result):
    if not result['ready']:raise ValueError('Candidate blocked: '+str(result.get('errors',[])))
    return result['payload']

def build_lots(m,b,guide_name,title,context=None):
    """Authoring candidates only; no native install or player save files."""
    if not isinstance(m,OperatingEconomy) or not isinstance(b,PortableBreaker) or b.maker.profile('maker')!=m.profile('maker') or b.equipment is None:raise ValueError('Matching economic Master and equipped Breaker required')
    if not all(isinstance(x,str) and x.strip() and len(x)<=100 for x in (guide_name,title)):raise ValueError('Expected reviewed short display names')
    if context is not None:
        def chapters_valid(v):
            return isinstance(v,list) and len(v)<=32 and all(isinstance(x,dict) and set(x)=={'title','text'} and all(isinstance(x[k],str) and x[k].strip() and len(x[k])<2000 for k in x) for x in v)
        if not isinstance(context,dict) or set(context)!={'common_chapters','master','breaker'} or not chapters_valid(context['common_chapters']):raise ValueError('Invalid reviewed context')
        for role in ('master','breaker'):
            c=context[role]
            if not isinstance(c,dict) or set(c)!={'persona','starter','chapters'} or not chapters_valid(c['chapters']) or not all(isinstance(c[k],str) and 0<len(c[k].strip())<=2000 for k in ('persona','starter')):raise ValueError('Invalid reviewed role context')
    lots={}
    for role in ('master','breaker'):
        master=role=='master';label='Master' if master else 'Breaker';ref=ReferenceBook(m,b,role)
        core=require_payload(master_candidate(m,'maker',chat_only=True) if master else breaker_candidate(b));reference=require_payload(ref.candidate())
        guides=('Use the Master lot only. /catalog SECTOR [PAGE] gives static IDs and prices; /status and /inspect ID give live construction state. /rate ID gives static income and upkeep. /cycleinfo previews the next cycle, including whether settlement is allowed. Numbered /dc commands change the authoritative build. /save prints save_header, newline, then save_row. Paste the whole block in Master to resume or in a fresh matching Breaker to test.' if master else 'Use the Breaker lot only. Paste a matching Master save in a fresh chat. /routes and /scout consult actual accessible encounters; /dc N enter ID or explore begins one. Use only accepted numbered actions. /gear gives actual equipment; /gearinfo ID is static reference only. /save prints save_header, newline, then save_row immediately followed by save_tail. The original dungeon stays unchanged. '+gear_guide(b.equipment))
        if hasattr(m,'layout_policy'):
            from .room_layout import GUIDE as LAYOUT_GUIDE
            guides+=LAYOUT_GUIDE if master else ' /layout reports the imported layout. /routes only shows encounters reachable under that layout. No physical position is tracked.'
            guides+=' /roominfo ID shows a static room assignment, never live access.'
        if hasattr(m,'staffing_policy'):
            from .staffing import GUIDE as STAFF_GUIDE
            guides+=STAFF_GUIDE if master else ' Imported personnel assignments determine actual encounter rooms. Static /roominfo reports default placement only; trust /routes for access.'
        if master and hasattr(m,'raid_policy'):
            from .raid_simulation import GUIDE as RAID_GUIDE
            guides+=RAID_GUIDE
        if not master and hasattr(b,'outcome_script'):
            from .breaker_outcomes import GUIDE as OUTCOME_GUIDE
            guides+=OUTCOME_GUIDE
            if getattr(b,"notebook",False):
                from .breaker_outcomes import NOTE_GUIDE
                guides+=NOTE_GUIDE
        elif not master and hasattr(b,'history_script'):
            from .breaker_history import GUIDE as HISTORY_GUIDE
            guides+=HISTORY_GUIDE
        guides+=' '+CHAT_GUIDE+' Separate reference report from authoritative core report. Never invent state or infer a successful action. Neutral technical development candidate, not a complete canonical game.'
        starter=('*The construction console activates.*\n\n"Inspect the catalog or choose a construction action. The design can be saved as text for a separate expedition."' if master else '*The expedition console awaits a dungeon.*\n\n"Paste the complete matching Master save to begin. The original construction will remain untouched."')
        persona=guide_name+' is a station guide for '+label+'.'
        if context is not None:
            persona=context[role]['persona'];starter=context[role]['starter']
        companion=require_payload(build({'draft':{'name':guide_name,'display_name':title+' — '+label,'card':persona+' '+guides,'advanced_prompt':guides,'formatting_instructions':'Dialogue in double quotes; narration in italics. Exact actual save text only in a fenced text block.','starting_scenarios':[{'title':label,'message':starter,'portrait_id':None}]},'metadata':{'short_description':'Private '+label+' development candidate.','full_description':'Role-specific neutral diagnostics with portable chat saves.','tags':['interactive_rpg','sci_fi','adventure','any_pov'],'fandom_tags':[],'sus':False,'very_sus':False,'temperature_offset_percentage':0},'reviewed':True}))
        chapters=[{'title':label+' — state authority','text':guides}]
        if context is not None:chapters+=context['common_chapters']+context[role]['chapters']
        for sector,name in enumerate(m.spec['sectors'],1):
            lines=[]
            for i in m.ids:
                e=m.items[i]
                if e['sector']!=sector or e['review_required']:continue
                if master:lines.append(f'{i} | {e["name"]} | {e["cost"]} DP | {e["kind"]} | requires {e["requires"]} | groups {e["groups"]}')
                else:
                    p=ref.gear.get(i);lines.append(f'{i} | {e["name"]} | {e["kind"]}'+(f' | protective rating {p["protection"]}, initial durability {p["durability"]}' if p else ''))
                if i in ref.rooms:lines[-1]+=f' | default room {ref.rooms[i][1]}' if hasattr(m,'staffing_policy') else f' | room {ref.rooms[i][1]}'
            chapters.append({'title':name+' — '+label+' reference','text':('Static catalog, not an actual installed route or available encounter list.\n'+'\n'.join(lines))})
        lore=require_payload(build({'draft':{'name':title+' — '+label+' Reference','content':chapters},'metadata':{'short_description':'Neutral role-specific mechanical reference; not full canon.','tags':[],'fandom_tags':[],'nsfw':False,'very_nsfw':False},'reviewed':True}))
        fields=sorted(m.initial('maker') if master else b.initial());core_ids={v['id'] for v in core['definition']['variables']};ref_ids={v['id'] for v in reference['definition']['variables']}
        if core_ids&ref_ids or not set(fields)<=core_ids:raise ValueError('Invalid owner separation')
        lots[role]={'role':role,'companion':companion,'lorebook':lore,'playbooks':[core,reference],'persistent_owner':{'playbook_id':core['id'],'fields':fields},'reference_owner':{'playbook_id':reference['id'],'persistent_fields':[],'transient_fields':sorted(ref_ids)},'attach_manually':True}
    return {'schema':'spaice.route-lots/v1','ready':True,'native_verified':False,'final_game_ready':False,'catalog_hash':m.hash,'maker_profile':m.profile('maker'),'breaker_profile':b.profile(),'lots':lots,'scope':'Two mutually exclusive route lots. Only the local core owns mutable gameplay. Reference Playbooks are independent and stateless; not a distributed transaction or native runtime certification.'}
