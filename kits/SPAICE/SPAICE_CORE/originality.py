"""Host-only lexical provenance screening; never runs HTML, not a plagiarism verdict."""
import re,unicodedata
from html.parser import HTMLParser
class StaticText(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.ignore=0;self.heading=None;self.headings=[];self.parts=[]
 def handle_starttag(self,tag,attrs):
  if tag in ('script','style','template'):self.ignore+=1
  if not self.ignore and re.fullmatch(r'h[1-6]',tag):self.heading=[]
 def handle_endtag(self,tag):
  if tag in ('script','style','template') and self.ignore:self.ignore-=1;return
  if not self.ignore and re.fullmatch(r'h[1-6]',tag) and self.heading is not None:self.headings.append(' '.join(' '.join(self.heading).split()));self.heading=None
 def handle_data(self,data):
  if self.ignore:return
  if self.heading is not None:self.heading.append(data)
  if data.strip():self.parts.append(data)
def visible_sections(html):
 p=StaticText();p.feed(html);p.close();return p.headings,'\n'.join(p.parts)
def norm(t):
 t=''.join(c for c in unicodedata.normalize('NFKD',t.casefold()) if not unicodedata.combining(c));return ' '.join(re.findall(r'[a-z0-9]+',t))
def strip_label(s):return re.sub(r'^(boss|royalty|trial|special|elder|infernal)\s*:\s*','',s,flags=re.I)
def inspect_titles(source,target):
 out=[]
 for i,n in enumerate(target):
  v=norm(n)
  if not v:continue
  for j,h in enumerate(source):
   u=norm(strip_label(h))
   if not u:continue
   if v==u:kind='normalized'
   elif len(u)>=4 and len(v)>=4 and (' '+v+' ' in ' '+u+' ' or ' '+u+' ' in ' '+v+' '):kind='embedded'
   else:continue
   out.append({'target_index':i,'source_heading_index':j,'kind':kind})
 return out
def grams(t,n=8):
 w=norm(t).split();return {tuple(w[i:i+n]) for i in range(max(0,len(w)-n+1))}
def review_names(names,headings,descriptions,source_text):
 if len(names)!=len(descriptions):raise ValueError('Names/descriptions must align')
 source_grams=grams(source_text)
 return {'title_matches':inspect_titles(headings,names),'description_overlap_ids':[i for i,t in enumerate(descriptions) if grams(t)&source_grams], 'scope':'Lexical screen only: no visual, translated, paraphrased or conceptual originality certification.'}
