// RPS1 chat transport. Inline in owner; no direct access to other engines.
const rpChatHead = "RPS1|meridian_dungeon|example_v1|82c53e9ede308a6c324608b4e6f61bb3fa6f40a7136b466b811621437c5c1dd6|";
const rpChatDomains = [["combat",[["hp",{"type":"integer","min":0,"max":99999}],["max_hp",{"type":"integer","min":1,"max":99999}],["seq",{"type":"integer","min":0,"max":1000000}],["stamina",{"type":"integer","min":0,"max":99999}],["status_ids",{"type":"text","max_bytes":200}]]],["exploration",[["elapsed_minutes",{"type":"integer","min":0,"max":1000000}],["floor",{"type":"integer","min":0,"max":999}],["room_id",{"type":"text","max_bytes":64}],["seq",{"type":"integer","min":0,"max":1000000}],["visited_ids",{"type":"text","max_bytes":200}]]],["inventory",[["credits",{"type":"integer","min":0,"max":1000000}],["equipment_ids",{"type":"text","max_bytes":200}],["item_counts",{"type":"text","max_bytes":200}],["seq",{"type":"integer","min":0,"max":1000000}]]],["memory",[["facts",{"type":"text","max_bytes":200}],["open_threads",{"type":"text","max_bytes":200}]]],["quests",[["active_ids",{"type":"text","max_bytes":200}],["completed_ids",{"type":"text","max_bytes":200}],["objective",{"type":"text","max_bytes":200}],["seq",{"type":"integer","min":0,"max":1000000}]]],["session_rules",[["difficulty_id",{"type":"text","max_bytes":32}],["seed",{"type":"integer","min":0,"max":2147483647}]]]];
const rpChatOwner = "exploration";
function rpChatBytes(s) {
  return (encodeURIComponent(s).match(/%[0-9A-F]{2}|[^%]/g)||[]).map(x=>x.length===3?parseInt(x.slice(1),16):x.charCodeAt(0)) || [];
}
function rpChatCheckpoint(c) {return typeof c==='string' && /^[a-z][a-z0-9_]{0,47}$/.test(c);}
function rpChatEsc(s) {return s.replace(/[%|\x00-\x1f\x7f]/g,c=>'%'+c.charCodeAt(0).toString(16).toUpperCase().padStart(2,'0'));}
function rpChatSum(h,b) {let a=1,c=0;for(const x of rpChatBytes(h+'\n'+b)){a=(a+x)%65521;c=(c+a)%65521;}return (c*65536+a).toString(16).padStart(8,'0');}
function rpChatMakeRow(d,fields,state,h) {
  const parts=[d];for(const [k,s] of fields){const v=state[k];
    if(s.type==='integer' && Number.isInteger(v) && v>=s.min && v<=s.max)parts.push(String(v));
    else if(s.type==='boolean' && typeof v==='boolean')parts.push(v?'1':'0');
    else if(s.type==='text' && typeof v==='string' && !v.includes('\0') && rpChatBytes(v).length<=s.max_bytes)parts.push(rpChatEsc(v));
    else throw new Error('invalid field');
  }const b=parts.join('|');return b+'|'+rpChatSum(h,b);
}
function rpChatRow(state,checkpoint) {
  try {if(!rpChatCheckpoint(checkpoint))return null;return rpChatMakeRow(rpChatOwner,rpChatDomains.find(x=>x[0]===rpChatOwner)[1],state,rpChatHead+checkpoint);}catch(e){return null;}
}
function rpChatLoad(message) {
  try {
    if(typeof message!=='string')return null;
    const lines=message.split('\n');if(lines.length!==rpChatDomains.length+2||lines[0]!=='/load'||!lines[1].startsWith(rpChatHead))return null;
    const checkpoint=lines[1].slice(rpChatHead.length);if(!rpChatCheckpoint(checkpoint))return null;
    let owner=null;
    for(let i=0;i<rpChatDomains.length;i++){
      const [d,fields]=rpChatDomains[i],line=lines[i+2],parts=line.split('|');
      if(parts.length!==fields.length+2||parts[0]!==d)return null;
      const out=Object.create(null);
      for(let j=0;j<fields.length;j++){
        const [k,s]=fields[j],v=parts[j+1];
        if(s.type==='integer'&&/^(0|-?[1-9][0-9]{0,9})$/.test(v))out[k]=Number(v);
        else if(s.type==='boolean'&&(v==='0'||v==='1'))out[k]=v==='1';
        else if(s.type==='text')out[k]=v.replace(/%([0-9A-F]{2})/g,(_,x)=>String.fromCharCode(parseInt(x,16)));
        else return null;
      }
      if(rpChatMakeRow(d,fields,out,lines[1])!==line)return null;
      if(d===rpChatOwner)owner=out;
    }return owner;
  }catch(e){return null;}
}
