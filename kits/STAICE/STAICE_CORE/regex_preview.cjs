'use strict';
// Explicitly bounded editor preview. No eval, macro runtime, or browser HTML.
const fs = require('node:fs');
try {
    const {rule:r,text} = JSON.parse(fs.readFileSync(0,'utf8'));
    // Strict documented subset; reject ambiguous delimiter/flag syntax.
    let body=r.findRegex, flags='';
    if (body.startsWith('/')) {
        const m=body.match(/^\/(.+)\/([gimsu]*)$/);
        if (!m) throw Error('Unsupported or ambiguous slash-delimited pattern');
        [,body,flags]=m;
    } else if (/[\r\n]/.test(body)) throw Error('Use escaped newlines in preview patterns');
    const regex=new RegExp(body,flags);
    let matches=0, size=0;
    const replacement=r.replaceString.replace(/\{\{match\}\}/gi,'$0');
    const output=text.replace(regex,(...args)=>{
        if (++matches>5000) throw Error('Preview match limit exceeded');
        const named=typeof args.at(-1)==='object'?args.at(-1):{};
        const captures=args.slice(0, typeof args.at(-1)==='object'?-3:-2);
        let chunk=replacement.replace(/\$(\d+)|\$<([^>]+)>/g,(_,n,name)=>{
            let value=n!==undefined?captures[Number(n)]:Object.hasOwn(named,name)?named[name]:undefined;
            if (typeof value!=='string') return '';
            for(const trim of r.trimStrings) value=value.replaceAll(trim,'');
            return value;
        });
        if (chunk.includes('{{')) throw Error('Result contains unresolved macros');
        size+=chunk.length;
        if(size>100000) throw Error('Preview output limit exceeded');
        return chunk;
    });
    if(output.length>100000) throw Error('Preview output limit exceeded');
    console.log(JSON.stringify({output,matches,mode:'bounded_editor_preview',note:'Ignores enabled state and placement; no native macro evaluation or chat mutation.'}));
} catch(e) { console.log(JSON.stringify({error:String(e.message)})); }
