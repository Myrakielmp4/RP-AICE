"""Explicit opt-in local JS execution. Node vm is NOT a hard security boundary."""
import json, os, shutil, subprocess
from pathlib import Path

class SimulationError(ValueError):pass

def simulate(scripts,messages,character=None,persist=True,time_ms=150):
    if not isinstance(scripts,list) or not (1<=len(scripts)<=8):raise SimulationError('1 à 8 scripts attendus')
    if not isinstance(messages,list) or not (1<=len(messages)<=120) or not all(isinstance(x,str) for x in messages):raise SimulationError('1 à 120 messages texte attendus')
    if sum(len(s.get('source','').encode('utf-8')) for s in scripts)>2_000_000:raise SimulationError('Scripts trop grands')
    node=shutil.which('node')
    if not node:raise SimulationError('Node.js est indisponible dans la sandbox courante')
    harness=Path(__file__).resolve().parents[1]/'tools'/'simulator.cjs'
    data={'scripts':scripts,'messages':messages,'character':character or {},'persist':bool(persist),'time_ms':time_ms}
    try:
        p=subprocess.run([node,'--max-old-space-size=192',str(harness)],input=json.dumps(data,ensure_ascii=False),text=True,capture_output=True,
                         timeout=min(80,max(8,len(messages)*len(scripts)*0.2)), env={'PATH':os.environ.get('PATH','')})
    except subprocess.TimeoutExpired as e:raise SimulationError('Délai total dépassé : simulation arrêtée') from e
    if p.returncode:
        raise SimulationError('Node simulateur a échoué : '+(p.stderr or p.stdout)[-400:])
    try:return json.loads(p.stdout)
    except json.JSONDecodeError as e:raise SimulationError('Réponse simulateur invalide') from e
