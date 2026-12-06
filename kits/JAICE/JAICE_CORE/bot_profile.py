"""Professional bot-card field inventory: metrics not speculative token estimates."""
import json
from .audit import analyze_text,strict_json,bot_data,opening_views,example_coverage
from .workspace import WorkspaceError

def profile(ws,path):
    if ws._safe(path).is_dir():
        from .bot_folders import read_bot_directory
        folder=read_bot_directory(ws,path)
        data=folder['compiled'];dupes=[]
        issues=folder['findings']
    else:
        folder=None
        data,dupes=strict_json(ws.read(path))
    if not isinstance(data,dict):raise WorkspaceError('Fiche bot objet JSON requise')
    data=bot_data(data)
    starters,_=opening_views(data)
    if folder is None:issues=analyze_text(path,ws.read(path))['findings']
    fields={key:{'type':type(v).__name__,'characters':len(v) if isinstance(v,str) else None} for key,v in data.items()}
    checks=[
        {'topic':'canon','verified':False,'prompt':'Comparer identité, apparence, âges, relations, univers, chronologie et règles immuables aux documents de référence du projet.'},
        {'topic':'voice','verified':False,'prompt':'Vérifier que les exemples de dialogue couvrent les réactions distinctives, le désaccord, la réparation, et pas uniquement le flirt.'},
        {'topic':'first_message','verified':False,'prompt':'Vérifier la mise en place, les actions PNJ, l’accroche et la liberté complète de {{user}}.'},
        {'topic':'progression','verified':False,'prompt':'Vérifier les transitions émotionnelles avec déclencheurs et réparation, pas un compteur d’échanges mécanique.'},
        {'topic':'formatting','verified':False,'prompt':'Vérifier guillemets pour la parole, narration en italiques et absence de réponses à la place du joueur.'},
        {'topic':'token_budget','verified':False,'prompt':'Contexte JanitorAI : 9 000 tokens au total (bot + persona joueur + historique + injections scripts et lorebooks). Mesurer avec le tokenizer du modèle si disponible, ne pas confondre caractères et tokens ni présenter une estimation comme une mesure.'},
        {'topic':'world_vs_character','verified':False,'prompt':'Conserver identité/fonctionnement propre dans la fiche ; déplacer le lore global vers les scripts ou lorebook si supporté.'},
    ]
    return {'path':path,'name':data.get('name',''),'openers':len(starters),'fields':fields,'example_coverage':example_coverage(data),
            'structural_ready':not any(i['severity']=='blocking' for i in issues) and not dupes and (folder is None or folder['ready']),
            'findings':issues,'manual_expert_review':checks,'scope':'Les vérifications subjectives restent à effectuer par un assistant en lisant le canon.'}
