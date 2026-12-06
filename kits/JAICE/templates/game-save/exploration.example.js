// RP-AICE v1 — inline in owning engine, not a separate state store.
const rpSavePrefix = "[rp-load|5a82591c18b768a362fadbf9a42269d9a29df235ec6b1f4d1929266da66ff1de|exploration|";
const rpSaveFields = [["elapsed_minutes",{"type":"integer","min":0,"max":1000000}],["floor",{"type":"integer","min":0,"max":999}],["room_id",{"type":"text","max_bytes":64}],["seq",{"type":"integer","min":0,"max":1000000}],["visited_ids",{"type":"text","max_bytes":200}]];
function rpSaveEncode(state) {
  try {
    const parts = rpSaveFields.map(([k,s])=>{
      const v=state[k];
      if(s.type==='integer' && Number.isInteger(v) && v>=s.min && v<=s.max) return String(v);
      if(s.type==='boolean' && typeof v==='boolean') return v?'1':'0';
      if(s.type==='text' && typeof v==='string' && !v.includes('\0')) {
        const raw=encodeURIComponent(v).replace(/%([0-9A-F]{2})|[^%]/g,(m,h)=>h?h.toLowerCase():m.charCodeAt(0).toString(16).padStart(2,'0'));
        if(raw.length<=s.max_bytes*2) return raw||'-';
      }
      throw new Error('invalid field');
    });
    return rpSavePrefix+parts.join('|')+']';
  } catch(e) {return null;}
}
function rpSaveDecode(message) {
  if(typeof message!=='string'||!message.startsWith(rpSavePrefix)||!message.endsWith(']')) return null;
  const parts=message.slice(rpSavePrefix.length,-1).split('|');
  if(parts.length!==rpSaveFields.length) return null;
  const result=Object.create(null);
  try {
    for(let i=0;i<parts.length;i++) {
      const [k,s]=rpSaveFields[i],v=parts[i];
      if(s.type==='integer' && /^(0|-?[1-9][0-9]{0,9})$/.test(v)) result[k]=Number(v);
      else if(s.type==='boolean' && (v==='0'||v==='1')) result[k]=v==='1';
      else if(s.type==='text' && (v==='-'||(/^(?:[0-9a-f]{2})+$/.test(v)&&v.length<=s.max_bytes*2))) result[k]=v==='-'?'':decodeURIComponent(v.replace(/../g,'%$&'));
      else return null;
    }
    return rpSaveEncode(result)===message?result:null;
  } catch(e) {return null;}
}
