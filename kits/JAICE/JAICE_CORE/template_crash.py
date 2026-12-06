"""Reproducible self-audit of *bundled* JanitorAI authoring templates.

All inputs are trusted, bundled templates.  No network, external commands beyond
existing local Node simulator, or user workspace modifications. It is a focused
functional regression harness, not a moderation or JanitorAI certification.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from .audit import analyze_text
from .avatar import AVATAR_NAME, placeholder_bytes
from .bot_folders import create_bot_directory
from .release import validate_release
from .simulate import simulate, SimulationError
from .workspace import Workspace

HOME = Path(__file__).resolve().parents[1]


def crash_test_templates():
    checks = []
    def check(name, ok, detail=''):
        checks.append({'name':name, 'ok':bool(ok), 'detail':detail})

    for kind in ('single','duo','world'):
        raw = HOME/'templates'/'bots'/kind
        avatar = raw/AVATAR_NAME
        check(f'{kind}: avatar source', avatar.is_file() and avatar.read_bytes()==placeholder_bytes())
        bio = (raw/'02_Bio.html').read_text('utf-8')
        live_assets = [x for x in analyze_text('02_Bio.html',bio)['findings']
                       if x['rule']=='HTML_EXTERNAL_ASSET']
        check(f'{kind}: no live remote illustration', not live_assets,
              f'{len(live_assets)} external resources found')
        with TemporaryDirectory() as tmp:
            ws = Workspace(Path(tmp))
            create_bot_directory(ws,'bot.'+kind,'Character')
            draft = validate_release(ws,'Character',[],simulate_scripts=False)
            prepublish = validate_release(ws,'Character',[],simulate_scripts=False,mode='publish')
            check(f'{kind}: draft template usable',draft['ready'])
            check(f'{kind}: demo blocks prepublication',not prepublish['ready'] and
                  any('PUBLISH_AVATAR_PLACEHOLDER' in x for x in prepublish['blockers']) and
                  any('PUBLISH_BIO_DEMO' in x for x in prepublish['blockers']))

    scripts = ['base','commands','triggers','events','memory']
    payload = [{'name':name,'source':(HOME/'templates'/'scripts'/f'{name}.js').read_text('utf-8')}
               for name in scripts]
    for item in payload:
        findings = analyze_text(item['name']+'.js',item['source'])['findings']
        bad = [f for f in findings if f['severity'] in ('blocking','important')]
        check(f'{item["name"]}: syntax and important static rules',not bad,
              '; '.join(f['rule'] for f in bad[:5]))
    messages=['/remember door: blue','/status','A storm is coming','Bonjour',
              'The sky becomes clear. Goodbye.','/forget door','No active marker.']
    for persist in (True,False):
        try:
            result = simulate(payload,messages,character={'scenario':'Original canon.\n[OTHER: intact]'},persist=persist)
            final = result['turns'][-1]['scenario']
            stale = ('[JAICE_COMMAND:','[JAICE_TRIGGER:','[Ambient cue:')
            passed = result['success'] and all(m not in final for m in stale) and final.count('[JAICE_EVENT:')<=1
            passed = passed and 'Original canon.' in final and '[OTHER: intact]' in final
            check(f'light suite: transients expire (persist={persist})',passed,
                  f'scenario_bytes={len(final.encode("utf-8"))}')
        except SimulationError as exc:
            check(f'light suite: transients expire (persist={persist})',False,str(exc))
    umwc=(HOME/'templates'/'scripts'/'01_UMWC_MEMORY_WORLD_TEMPLATE.js').read_text('utf-8')
    false_unused=[f for f in analyze_text('umwc.js',umwc)['findings']
                  if f['rule']=='JS_UNUSED_BINDING' and f['line'] in (179,611,689)]
    check('URE: contextual identifier from resolved',not false_unused,
          f'{len(false_unused)} false unused bindings')
    return {'success':all(x['ok'] for x in checks), 'passed':sum(x['ok'] for x in checks),
            'total':len(checks), 'checks':checks, 'bot_templates_checked':3,
            'script_templates_checked':len(scripts),
            'scope':'Tests locaux de templates originaux ; aucune certification runtime ou modération JanitorAI.'}
