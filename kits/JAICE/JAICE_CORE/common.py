from dataclasses import dataclass, asdict
import hashlib

SEVERITY_ORDER={'blocking':0,'important':1,'warning':2,'info':3}

@dataclass
class Finding:
    rule: str
    severity: str
    message: str
    line: int = 1
    col: int = 1
    confidence: str = 'mechanical'
    suggestion: str = ''
    def to_dict(self): return asdict(self)

def finding(rule,level,msg,line=1,col=1,confidence='mechanical',suggestion=''):
    return Finding(rule,level,msg,line,col,confidence,suggestion).to_dict()

def sha(data):
    if isinstance(data,str):data=data.encode('utf-8')
    return hashlib.sha256(data).hexdigest()

def linecol(text,i):
    return (text.count('\n',0,i)+1, i-(text.rfind('\n',0,i)+1)+1)
