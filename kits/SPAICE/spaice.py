"""Optional local helpers; no network or execution of input content."""
import argparse,json
from pathlib import Path
from SPAICE_CORE.native_acceptance import audit_acceptance
from SPAICE_CORE import __version__
from SPAICE_CORE.workbench import profile, snapshot, release_check
from SPAICE_CORE.avatar_review import inspect_avatar
from SPAICE_CORE.native import audit,strict_load,overlap
from SPAICE_CORE.diagnostics import companion_diagnostics
from SPAICE_CORE.builder import build
from SPAICE_CORE.playbook_probes import make_probes
from SPAICE_CORE.runtime_lab import make_lab
from SPAICE_CORE.editor_plan import audit_editor_plan, preview_gates
from SPAICE_CORE.publication import render_publication
from SPAICE_CORE.ure import make_ure
from SPAICE_CORE.simulation import simulate
from SPAICE_CORE.dependencies import analyze_plan
from SPAICE_CORE.scenario_tests import run_suite
from SPAICE_CORE.luau_review import review_luau, review_playbook
from SPAICE_CORE.recipes import recipe, recipe_catalog
from SPAICE_CORE.mechanics import compose, catalog
from SPAICE_CORE.portfolio import audit_portfolio
from SPAICE_CORE.specialists import catalog as specialist_catalog, pack as specialist_pack, replay as specialist_replay
from SPAICE_CORE.library import templates, read_template, compare_findings
from SPAICE_CORE.corpus import audit_archives,plan_candidate
from SPAICE_CORE.maintenance import audit_set,audit_batch,repair_backup,semantic_request,validate_semantic
from SPAICE_CORE.authoring import lint_chapter,review_memory
from SPAICE_CORE.memory import prepare as memory_prepare, apply as memory_apply, project as memory_project
from SPAICE_CORE.clock import clock_pack, advance
from SPAICE_CORE.economy import economy_pack, transact
from SPAICE_CORE.retrieval import inventory as lore_inventory, preview as lore_preview, run_cases as lore_test
from SPAICE_CORE.review_metrics import scorecard,context_budget
from SPAICE_CORE.evidence_review import checklist,evidence_review
from SPAICE_CORE.trace_audit import audit_trace,compare_traces,read_long_trace,read_long_comparison
from SPAICE_CORE.dialogue_naturalness import check_dialogue_revision

from SPAICE_CORE.chat_save import pack_request as chat_pack,unpack_request as chat_unpack
from SPAICE_CORE.chat_adapter import adapter as chat_extra
from SPAICE_CORE.game_save import create as save_create,restore as save_restore,strict_read as save_read
from SPAICE_CORE.save_adapter import adapter as save_adapter

from SPAICE_CORE.game_domains import pack as game_domain_pack, step as game_domain_step, save_portfolio
from SPAICE_CORE.reply_events import compile_events, step as reply_event_step
from SPAICE_CORE.term_controls import compile_controls, load_rule, reference_update, save_capture_rule

from SPAICE_CORE.catalog_engine import Catalog
from SPAICE_CORE.catalog_lua import native_candidate as catalog_candidate
from SPAICE_CORE.catalog_modules import select_modules
from SPAICE_CORE.catalog_reconstruction import apply_groups
from SPAICE_CORE.catalog_operations import Operations
from SPAICE_CORE.catalog_economy import OperatingEconomy
from SPAICE_CORE.room_layout import LayoutEconomy
from SPAICE_CORE.staffing import StaffedEconomy
from SPAICE_CORE.raid_simulation import RaidEconomy
from SPAICE_CORE.portable_dungeon import PortableBreaker, native_candidate as portable_candidate
from SPAICE_CORE.breaker_history import RememberedBreaker
from SPAICE_CORE.breaker_outcomes import OutcomeBreaker
from SPAICE_CORE.route_lots import build_lots
from SPAICE_CORE.roster import Roster
from SPAICE_CORE.roster_lua import native_candidate as roster_candidate

def catalog_owner(d):
    if "raid_policy" in d:
        if not all(k in d for k in ("layout_policy","operations_policy","economy_policy","staffing_policy")):raise ValueError("Raid requires staffing, layout, operations and economy policies")
        return RaidEconomy(d["catalog"],d["operations_policy"],d["economy_policy"],d["layout_policy"],d["staffing_policy"],d["raid_policy"])
    if "staffing_policy" in d:
        if not all(k in d for k in ("layout_policy","operations_policy","economy_policy")):raise ValueError("Staffing requires layout, operations and economy policies")
        return StaffedEconomy(d["catalog"],d["operations_policy"],d["economy_policy"],d["layout_policy"],d["staffing_policy"])
    if 'layout_policy' in d:
        if 'operations_policy' not in d or 'economy_policy' not in d:raise ValueError('Layout requires operations and economy policies')
        return LayoutEconomy(d['catalog'],d['operations_policy'],d['economy_policy'],d['layout_policy'])
    if 'economy_policy' in d:return OperatingEconomy(d['catalog'],d['operations_policy'],d['economy_policy'])
    if 'operations_policy' in d:return Operations(d['catalog'],d['operations_policy'])
    return Catalog(d['catalog'])

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['version','inspect','scorecard','review-checklist','evidence-review','context-budget','trace-audit','trace-long','trace-long-compare','compare-traces','dialogue-review','overlap','lint-chapter','review-memory','companion-diagnostics','build-saucepan','playbook-probes','editor-plan-audit','editor-gate-preview','publication-render','ure-pack','audit-set','audit-batch','repair-backup','semantic-request','semantic-validate','audit-archives','plan-candidate','simulate-plan','luau-review','mechanics-compose','mechanics-catalog','template-list','template-read','findings-delta','luau-review-playbook','recipe-list','recipe-read','plan-dependencies','plan-test','memory-prepare','memory-apply','memory-project','clock-pack','clock-step','lore-inventory','lore-preview','lore-test','economy-pack','economy-step','portfolio-audit','specialist-list','specialist-pack','specialist-replay','runtime-lab','save-create','save-restore','save-adapter','save-chat-pack','save-chat-unpack','save-chat-adapter','term-pack','term-step','save-load-rule','save-capture-rule','reply-event-pack','reply-event-step','game-domain-pack','game-domain-step','game-save-portfolio','resource-profile','workspace-snapshot','release-check','avatar-inspect','catalog-pack','catalog-step','catalog-chat-turn','catalog-blueprint','catalog-save','catalog-review','catalog-quote','catalog-available','catalog-modules','catalog-group-review','catalog-operations-status','portable-dungeon-pack','portable-dungeon-step','portable-dungeon-status','portable-dungeon-save','dungeon-route-lots','roster-pack','roster-step','roster-status','audit-acceptance']);p.add_argument('input',nargs='?');p.add_argument('--tags');p.add_argument('--core-tokens',type=int);p.add_argument('--longest-scenario-tokens',type=int);p.add_argument('--payload-out');a=p.parse_args()
    if a.payload_out and a.command not in ('build-saucepan','repair-backup'):p.error('--payload-out requires build-saucepan or repair-backup')
    if a.command=='version':r={'version':__version__}
    elif a.command=='review-checklist':
        try:r=checklist(a.input)
        except ValueError as e:r={'error':str(e)}
    elif a.command=='game-save-portfolio':r=save_portfolio()
    elif a.command=='game-domain-pack':
        try:r=game_domain_pack(a.input)
        except ValueError as e:r={'error':str(e)}
    elif a.command=='runtime-lab':r=make_lab()
    elif a.command=='mechanics-catalog':r={'modules':catalog()}
    elif a.command=='specialist-list':r={'domains':specialist_catalog()}
    elif a.command=='specialist-pack':
        try:r=specialist_pack(a.input)
        except ValueError as e:r={'error':str(e)}
    elif a.command=='recipe-list':r={'recipes':recipe_catalog()}
    elif a.command=='recipe-read':
        try:r=recipe(a.input)
        except ValueError as e:r={'error':str(e)}
    elif a.command in ('trace-long','trace-long-compare'):
        if not a.input:p.error('JSON input file required')
        try:r=(read_long_trace if a.command=='trace-long' else read_long_comparison)(a.input)
        except (ValueError,TypeError,OSError) as e:r={'error':str(e)}
    elif a.command=='template-list':r={'templates':templates()}
    elif a.command=='template-read':
        try:r=read_template(a.input)
        except ValueError as e:r={'error':str(e)}
    else:
        if not a.input:p.error('JSON input file required')
        try:
            d=strict_load(Path(a.input).read_text(encoding='utf-8-sig'))
            if a.command in ('save-create','save-restore','save-adapter','save-chat-pack','save-chat-unpack','save-chat-adapter'):r={'save-create':save_create,'save-restore':save_restore,'save-adapter':save_adapter,'save-chat-pack':chat_pack,'save-chat-unpack':chat_unpack,'save-chat-adapter':chat_extra}[a.command](save_read(Path(a.input).read_text(encoding='utf-8-sig')))
            elif a.command in ('portable-dungeon-pack','portable-dungeon-step','portable-dungeon-status','portable-dungeon-save'):
                m=catalog_owner(d)
                owner=OutcomeBreaker(m,d['equipment_policy'],notebook=d.get('notebook',False)) if d.get('full_outcomes') is True or d.get('notebook') is True else RememberedBreaker(m,d['equipment_policy']) if d.get('encounter_history') is True else PortableBreaker(m,tactics=d.get('tactics',True),navigation=d.get('navigation',False),equipment_policy=d.get('equipment_policy'))
                if a.command=='portable-dungeon-pack':r=portable_candidate(owner)
                elif a.command=='portable-dungeon-step':r={'updates':owner.turn(d.get('state',owner.initial()),d['message']),'native_verified':False}
                elif a.command=='portable-dungeon-status':r=owner.status(d.get('state',owner.initial()))
                else:r={'savestate':owner.save(d.get('state',owner.initial()),d['checkpoint']),'native_verified':False}
            elif a.command=='dungeon-route-lots':
                m=catalog_owner(d);b=OutcomeBreaker(m,d['equipment_policy'],notebook=d.get('notebook',False)) if d.get('full_outcomes') is True or d.get('notebook') is True else RememberedBreaker(m,d['equipment_policy']) if d.get('encounter_history') is True else PortableBreaker(m,tactics=True,navigation=True,equipment_policy=d['equipment_policy']);r=build_lots(m,b,d['guide_name'],d['title'])
            elif a.command=='catalog-modules':r=select_modules(d['catalog'],d['gates'],d.get('enabled',[]))
            elif a.command=='catalog-group-review':r={'catalog':apply_groups(d['catalog'],d['policy']),'native_verified':False}
            elif a.command=='roster-pack':r=roster_candidate(d)
            elif a.command in ('roster-step','roster-status'):
                owner=Roster(d['request']);r=owner.status(d['state']) if a.command=='roster-status' else {'updates':owner.turn(d['state'],d['message']),'native_verified':False}
            elif a.command in ('catalog-pack','catalog-step','catalog-chat-turn','catalog-blueprint','catalog-save','catalog-review','catalog-quote','catalog-available','catalog-operations-status'):
                c=catalog_owner(d);role=d.get('role','maker')
                if isinstance(c,Operations) and role!='maker':raise ValueError('Use base catalog for Breaker')
                if a.command=='catalog-pack':r=catalog_candidate(c,role,chat_only=d.get('chat_only',True))
                elif a.command=='catalog-step':r={'state':c.step(role,d['state'],d['message']),'native_verified':False}
                elif a.command=='catalog-chat-turn':
                    if role!='maker':raise ValueError('Maker required')
                    from SPAICE_CORE.chat_runtime import maker_turn
                    r={'updates':maker_turn(c,d['state'],d['message']),'native_verified':False}
                elif a.command=='catalog-review':r=c.review()
                elif a.command=='catalog-operations-status':
                    if not isinstance(c,Operations):raise ValueError('operations_policy required')
                    r=c.status(d['state'])
                elif a.command=='catalog-quote':r=c.quote(d['state'],d['message'])
                elif a.command=='catalog-available':r=c.available(d['state'])
                elif a.command=='catalog-blueprint':
                    if isinstance(c,LayoutEconomy):raise ValueError('Layout requires full RPS1 chat save; DBP1 loses topology')
                    r={'blueprint':c.blueprint(d['state']),'native_verified':False}
                else:r={'savestate':c.save(role,d['state'],d['checkpoint']),'native_verified':False}
            elif a.command=='game-domain-step':r={'updates':game_domain_step(d.get('domain'),d.get('state'),d.get('message')),'native_verified':False}
            elif a.command=='reply-event-pack':r=compile_events(d)
            elif a.command=='reply-event-step':r={'updates':reply_event_step(d['request'],d['state'],d['phase'],d['user'],d.get('generated')),'native_verified':False}
            elif a.command=='term-pack':r=compile_controls(d)
            elif a.command=='term-step':r={'updates':reference_update(d.get('request'),d.get('message')),'native_verified':False}
            elif a.command=='save-load-rule':r=load_rule(d)
            elif a.command=='save-capture-rule':r=save_capture_rule(d)
            elif a.command=='audit-acceptance':r=audit_acceptance(d)
            elif a.command=='inspect':r=audit(d,strict_load(Path(a.tags).read_text()) if a.tags else None)
            elif a.command=='companion-diagnostics':r=companion_diagnostics(d,a.core_tokens,a.longest_scenario_tokens)
            elif a.command in ('build-saucepan','repair-backup'):
                r=build(d) if a.command=='build-saucepan' else repair_backup(d)
                if a.payload_out and r['ready']:
                    with Path(a.payload_out).open('x',encoding='utf-8') as out:json.dump(r['payload'],out,indent=2,ensure_ascii=False,allow_nan=False)
            elif a.command=='playbook-probes':r=make_probes(d)
            elif a.command=='editor-plan-audit':r=audit_editor_plan(d)
            elif a.command=='publication-render':r=render_publication(d)
            elif a.command=='ure-pack':r=make_ure(d)
            elif a.command=='simulate-plan':r=simulate(d)
            elif a.command=='plan-dependencies':r=analyze_plan(d)
            elif a.command=='plan-test':r=run_suite(d)
            elif a.command=='memory-prepare':r=memory_prepare(d)
            elif a.command=='memory-apply':r=memory_apply(d)
            elif a.command=='memory-project':r=memory_project(d)
            elif a.command=='clock-pack':r=clock_pack(d)
            elif a.command=='economy-pack':r=economy_pack(d)
            elif a.command=='economy-step':
                if not isinstance(d,dict):raise ValueError('Expected economy step object')
                r={'updates':transact(d.get('state'),d.get('message')),'native_verified':False,'scope':'Python model of fictional confirmed wallet'}
            elif a.command=='lore-inventory':r=lore_inventory(d)
            elif a.command=='lore-preview':r=lore_preview(d)
            elif a.command=='lore-test':r=lore_test(d)
            elif a.command=='clock-step':
                if not isinstance(d,dict):raise ValueError('Expected clock step object')
                r={'updates':advance(d.get('state'),d.get('message'),d.get('rates')),'native_verified':False,'scope':'Python model of bundled clock script only'}
            elif a.command=='luau-review':r=review_luau(d)
            elif a.command=='luau-review-playbook':r=review_playbook(d)
            elif a.command=='mechanics-compose':r=compose(d)
            elif a.command=='portfolio-audit':r=audit_portfolio(d)
            elif a.command=='specialist-replay':r=specialist_replay(d)
            elif a.command=='findings-delta':r=compare_findings(d)
            elif a.command=='audit-archives':r=audit_archives(Path(a.input).parent,d)
            elif a.command=='plan-candidate':r=plan_candidate(d.get('source'),d.get('policy',{}))
            elif a.command=='resource-profile':r=profile(d)
            elif a.command=='workspace-snapshot':r=snapshot(d)
            elif a.command=='release-check':r=release_check(d)
            elif a.command=='avatar-inspect':r=inspect_avatar(Path(a.input).parent,d)
            elif a.command=='audit-set':r=audit_set(d)
            elif a.command=='audit-batch':r=audit_batch(Path(a.input).parent,d)
            elif a.command=='semantic-request':r=semantic_request(d)
            elif a.command=='semantic-validate':r=validate_semantic(d)
            elif a.command=='editor-gate-preview':
                if not isinstance(d,dict):raise ValueError('Expected plan and state object')
                r=preview_gates(d.get('plan'),d.get('state',{}))
            elif a.command=='overlap':r=overlap(d)
            elif a.command=='lint-chapter':r=lint_chapter(d)
            elif a.command=='review-memory':r=review_memory(d)
            elif a.command=='scorecard':r=scorecard(**d)
            elif a.command=='evidence-review':r=evidence_review(**d)
            elif a.command=='context-budget':r=context_budget(**d)
            elif a.command=='trace-audit':r=audit_trace(d)
            elif a.command=='compare-traces':r=compare_traces(d)
            else:r=check_dialogue_revision(**d)
        except (ValueError,TypeError,OSError) as e:r={'error':str(e)}
    print(json.dumps(r,indent=2,ensure_ascii=False));return int(isinstance(r,dict) and ('error' in r or r.get('structure_ok') is False or r.get('shape_ok') is False or r.get('ready') is False or r.get('valid') is False or (a.command=='audit-acceptance' and r.get('status')=='blocked')))
if __name__=='__main__':raise SystemExit(main())
