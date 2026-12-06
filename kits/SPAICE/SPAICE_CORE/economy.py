"""Explicit fictional transactions. No inferred purchases, debt or external ledger."""
import re
from copy import deepcopy
from .editor_plan import audit_editor_plan
MAX=1000000
FIELDS=('balance','transaction_seq')
def valid(n):return type(n) is int and 0<=n<=MAX

def transact(state,message):
    if not isinstance(state,dict) or any(not valid(state.get(k)) for k in FIELDS) or not isinstance(message,str):return {}
    m=re.fullmatch(r'\[ure:tx=([1-9][0-9]{0,6}):(credit|debit):([1-9][0-9]{0,6})\]',message)
    if not m:return {}
    seq,amount=int(m[1]),int(m[3])
    if seq!=state['transaction_seq']+1 or seq>MAX or amount>MAX:return {}
    balance=state['balance']+(amount if m[2]=='credit' else -amount)
    if not valid(balance):return {}
    return {'balance':balance,'transaction_seq':seq}

CODE='''-- Confirmed fictional transactions in integer currency units.
if type(state) ~= "table" or type(user_message) ~= "string" then return {} end
local function valid(n)
    return type(n) == "number" and n >= 0 and n <= 1000000 and n % 1 == 0
end
if not valid(state.balance) or not valid(state.transaction_seq) then return {} end
local seq, op, raw = string.match(user_message, "^%[ure:tx=([1-9][0-9]*):([a-z]+):([1-9][0-9]*)%]$")
if not seq or #seq > 7 or #raw > 7 then return {} end
seq, raw = tonumber(seq), tonumber(raw)
if seq ~= state.transaction_seq + 1 or seq > 1000000 or raw > 1000000 then return {} end
local next_balance = state.balance
if op == "credit" then next_balance = next_balance + raw
elseif op == "debit" then next_balance = next_balance - raw
else return {} end
if not valid(next_balance) then return {} end
return {balance=next_balance, transaction_seq=seq}
'''

def economy_pack(options):
    if not isinstance(options,dict) or set(options)-{'initial_balance'} or not valid(options.get('initial_balance',0)):raise ValueError('Expected bounded integer initial_balance')
    vs=[{'id':k,'name':name,'type':'number','default':default,'min':0,'max':MAX,'integer':True} for k,name,default in [('balance','Fictional Balance',options.get('initial_balance',0)),('transaction_seq','Confirmed Transaction Sequence',0)]]
    core='Balance tracks one fictional wallet in integer units defined by the setting. The next confirmed transaction must use the next sequence number. Never infer purchases, payments, prices, ownership or consent from a message or a failed transaction. No overdraft; a rejected or replayed transaction does not change the state. Confirm the actual exchange separately. This is not a full transaction history or a multi-wallet economy.'
    guide='If funds are insufficient for an established price, offer plausible alternatives without forcing debt, theft or a choice. A balance of zero alone does not establish poverty, hunger or lack of other assets.'
    plan={'schema':'spaice.editor-plan/v1','variables':vs,'rules':{'before':[{'id':'economy_tx','kind':'script','condition':{'op':'always'},'writes':list(FIELDS),'code':CODE}],'after':[]},'lorebooks':[{'key':'economy','default_enabled':True,'chapters':[{'key':'core','title':'Economy — confirmed transactions','default_enabled':True},{'key':'empty','title':'Economy — empty wallet','default_enabled':False,'condition':{'op':'eq','variable':'balance','value':0}}]}]}
    name='URE — Confirmed Economy'
    draft={'name':name,'description':'Bounded fictional transactions with sequence protection.','short_description':'One confirmed fictional wallet.','user_instructions':'Standalone [ure:tx=N:credit:AMOUNT] or [ure:tx=N:debit:AMOUNT]; N is the next confirmed transaction number.','fallback_user_instructions':core,'definition':{'variables':deepcopy(vs),'starting_context':{'lorebooks':[]},'rules':{'phase_1':[{'type':'logic','id':'economy_tx','label':'Confirmed transaction','condition':{'type':'always'},'actions':[{'type':'run_code','code':CODE}]}],'phase_2':[]},'starting_scenarios':[],'status_template':None,'prompt_template':None},'lorebooks':[],'lorebook_ids':[],'very_nsfw':False}
    return {'ready':audit_editor_plan(plan)['ready'],'native_verified':False,'plan':plan,'playbook_request':{'draft':draft,'metadata':{},'reviewed':False},'lorebook_request':{'draft':{'name':name,'content':[{'title':'Economy — confirmed transactions','text':core},{'title':'Economy — empty wallet','text':guide}]},'metadata':{'short_description':'Confirmed economy reference.','tags':[],'fandom_tags':[],'nsfw':False,'very_nsfw':False},'reviewed':False},'setup':['Define unit and initial wallet; do not infer actual wealth.','Attach real Lorebook IDs and configure empty-wallet gate in editor.','Standalone alternative to basic economy module; do not duplicate balance writers.','Test rejection, replay and atomic updates in actual Saucepan; replay protection assumes persisted sequential state.']}
