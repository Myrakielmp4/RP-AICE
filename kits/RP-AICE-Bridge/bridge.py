"""Independent offline conversion utility; no account access or runtime execution."""
import argparse,json,hashlib
from pathlib import Path
from bridge_core import __version__
from bridge_core.migration_behavior import read_review as read_behavior_review
from bridge_core.context_migration import read_review as read_context_review
from bridge_core.mechanics_migration import read_review as read_mechanics_review
from bridge_core.universe_sync import read_review as read_universe_sync
from tavern_interchange import inspect_json as tavern_inspect, compare_readback as tavern_compare, compare_lore_entries as tavern_lore_compare, plan_reuse_many as tavern_plan, MAX_BYTES as TAVERN_MAX
from bridge_core.character_agent import plan_agent, build_agent
from bridge_core.risu_lore import plan_risu, build_risu
from bridge_core.scylla import plan_scylla, build_scylla
from bridge_core.agnai_memory import plan_agnai, build_agnai
from bridge_core.agnai_character import plan_character, build_character
from bridge_core.portable_targets import plan_portable, build_portable
from bridge_core.editor_targets import plan_editor, build_editor
from bridge_core.crushon_world import plan_world,build_world
from bridge_core.aidungeon import plan_aid_cards, build_aid_cards
from bridge_core.native import strict_load
from bridge_core.migration_ledger import audit as audit_migration_ledger
from bridge_core.shared_resources import audit as audit_shared_resources, impact as shared_impact, plan_shared_lore, plan_shared_export, build_shared_export, plan_lore_stack, build_lore_stack, audit_stack_readback
from bridge_core.card_png import inspect_png,extract_card,plan_png,build_png,MAX_PNG,MAX_CARD
from bridge_core.card_versions import plan_version,build_version
from bridge_core.lore_profiles import plan_lore_profile,build_lore_profile
from bridge_core.charx import inspect_charx,extract_charx_card,MAX_CHARX
from bridge_core.charx_build import plan_charx,build_charx,verify_charx,extract_asset,load_assets
from bridge_core.import_formats import inspect_external
from bridge_core.conversion import convert,build,plan_card_resources
from bridge_core.platform_policy import plan,merge_lore
from bridge_core.mechanics import prepare,plan_review
from bridge_core.reverse import reverse_companion,build_janitor,partition_lore,plan_janitor_lore,encoded
from bridge_core.vflip_target import plan_vflip,build_vflip
from bridge_core.static_targets import plan_st_character,build_st_character,plan_vflip_lore,build_vflip_lore

from bridge_core.chat_save import pack_request as chat_pack,unpack_request as chat_unpack
from bridge_core.chat_transfer import transfer as chat_extra
from bridge_core.game_save import create as save_create,restore as save_restore,strict_read as save_read
from bridge_core.save_transfer import transfer as save_transfer

def bounded_json(path,limit):
    with path.open('rb') as f:raw=f.read(limit+1)
    if len(raw)>limit:raise ValueError('JSON input exceeds local limit')
    try:return strict_load(raw.decode('utf-8-sig'))
    except RecursionError as e:raise ValueError('JSON nesting too deep') from e

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('version')
    for cmd in ('inspect-source','convert','build-saucepan','plan-migration','merge-lore','reverse-companion','build-janitor','partition-lore','plan-janitor-lorebook','mechanics-prepare','mechanics-plan','save-create','save-restore','save-transfer','save-chat-pack','save-chat-unpack','save-chat-transfer','plan-vflip-character','build-vflip-character','plan-st-character','build-st-character','plan-vflip-lorebook','build-vflip-lorebook','plan-portable-character','build-portable-character','plan-aidungeon-story-cards','build-aidungeon-story-cards','plan-editor-draft','build-editor-draft','plan-crushon-world-card','build-crushon-world-card','audit-migration-ledger'):
        q=sub.add_parser(cmd);q.add_argument('input',type=Path)
        if cmd in ('plan-vflip-lorebook','plan-janitor-lorebook'):q.add_argument('--name')
        if cmd in ('convert','plan-vflip-lorebook','plan-janitor-lorebook'):
            from bridge_core.lore_profiles import STANDARD_BOOK_SOURCES
            q.add_argument('--source-format',choices=STANDARD_BOOK_SOURCES)
        if cmd=='convert':q.add_argument('--name');q.add_argument('--target',choices=['saucepan'],default='saucepan')
        q.add_argument('--output',type=Path)
        if cmd=='partition-lore':q.add_argument('--parts-dir',type=Path)
        if cmd=='build-janitor':q.add_argument('--card-out',type=Path)
    for cmd in ('inspect-card-png','extract-card-png','plan-card-png','build-card-png'):
        q=sub.add_parser(cmd);q.add_argument('input',type=Path);q.add_argument('--output',type=Path,required=cmd=='build-card-png')
        if cmd=='extract-card-png':q.add_argument('--card-version',choices=['v2','v3'])
        if cmd=='plan-card-png':
            q.add_argument('--card',type=Path,required=True);q.add_argument('--mode',choices=['v2','v3','dual'])
        if cmd=='build-card-png':q.add_argument('--portrait',type=Path,required=True)
    for cmd in ('plan-card-resources','plan-card-version','build-card-version','plan-lore-profile','build-lore-profile','plan-character-agent','build-character-agent','plan-risu-lore','build-risu-lore','plan-scylla','build-scylla','plan-agnai-memory','build-agnai-memory','plan-agnai-character','build-agnai-character'):
        q=sub.add_parser(cmd);q.add_argument('input',type=Path);q.add_argument('--output',type=Path)
    for cmd in ('inspect-charx','extract-card-charx'):
        q=sub.add_parser(cmd);q.add_argument('input',type=Path);q.add_argument('--output',type=Path)
    for cmd in ('plan-charx','build-charx','verify-charx','extract-charx-asset'):
        q=sub.add_parser(cmd);q.add_argument('input',type=Path);q.add_argument('--output',type=Path,required=cmd in ('build-charx','extract-charx-asset'))
        if cmd in ('plan-charx','build-charx'):q.add_argument('--assets-dir',type=Path,required=True)
        if cmd=='extract-charx-asset':q.add_argument('--asset',required=True)
    for cmd in ('inspect-tavern-json','compare-tavern-json','compare-lore-entries','plan-tavern-reuse'):
        q=sub.add_parser(cmd);q.add_argument('input',type=Path);q.add_argument('--output',type=Path)
        if cmd in ('compare-tavern-json','compare-lore-entries'):q.add_argument('--after',type=Path,required=True)
        if cmd=='plan-tavern-reuse':q.add_argument('--evidence',type=Path,required=True);q.add_argument('--today',required=True)
    for cmd in ('audit-shared-resources','compare-shared-resources','plan-shared-lore','plan-shared-export','build-shared-export','plan-lore-stack','build-lore-stack','audit-stack-readback'):
        q=sub.add_parser(cmd);q.add_argument('input',type=Path)
        if cmd in ('build-shared-export','build-lore-stack'):
            options=q.add_mutually_exclusive_group();options.add_argument('--output',type=Path);options.add_argument('--artifacts-dir',type=Path)
        else:q.add_argument('--output',type=Path)
    for cmd in ('review-migration-behavior','review-context-migration','review-mechanics-migration','review-universe-sync'):
        q=sub.add_parser(cmd);q.add_argument('input',type=Path);q.add_argument('--output',type=Path)
    a=p.parse_args()
    try:
        if a.command=='version':result={'version':__version__}
        elif a.command in ('review-migration-behavior','review-context-migration','review-mechanics-migration','review-universe-sync'):
            result={'review-migration-behavior':read_behavior_review,'review-context-migration':read_context_review,'review-mechanics-migration':read_mechanics_review,'review-universe-sync':read_universe_sync}[a.command](a.input)
            if a.output:
                with a.output.open('xb') as f:f.write(encoded(result))
        elif a.command in ('audit-shared-resources','compare-shared-resources','plan-shared-lore','plan-shared-export','build-shared-export','plan-lore-stack','build-lore-stack','audit-stack-readback'):
            request=bounded_json(a.input,2*MAX_CARD)
            result={'audit-shared-resources':audit_shared_resources,'compare-shared-resources':shared_impact,'plan-shared-lore':plan_shared_lore,'plan-shared-export':plan_shared_export,'build-shared-export':build_shared_export,'plan-lore-stack':plan_lore_stack,'build-lore-stack':build_lore_stack,'audit-stack-readback':audit_stack_readback}[a.command](request)
            if a.command in ('build-shared-export','build-lore-stack') and a.artifacts_dir:
                # Build all candidates before any write. New directory only; numeric
                # filenames never incorporate untrusted local IDs.
                blobs=[(x['filename'],encoded(x['payload'])) for x in result['artifacts']]
                a.artifacts_dir.mkdir()
                created=[]
                try:
                    for filename,blob in blobs:
                        dest=a.artifacts_dir/filename
                        with dest.open('xb') as f:
                            created.append(dest);f.write(blob)
                except OSError:
                    for dest in created:dest.unlink()
                    a.artifacts_dir.rmdir()
                    raise
            if a.output:
                with a.output.open('xb') as f:f.write(encoded(result))
        elif a.command in ('inspect-tavern-json','compare-tavern-json','compare-lore-entries','plan-tavern-reuse'):
            with a.input.open('rb') as f:raw=f.read(TAVERN_MAX+1)
            if a.command=='inspect-tavern-json':result=tavern_inspect(raw)
            elif a.command in ('compare-tavern-json','compare-lore-entries'):
                with a.after.open('rb') as f:after=f.read(TAVERN_MAX+1)
                result=(tavern_compare if a.command=='compare-tavern-json' else tavern_lore_compare)(raw,after)
            else:result=tavern_plan(raw,a.today,bounded_json(a.evidence,TAVERN_MAX))
            if a.output:
                with a.output.open('xb') as f:f.write(encoded(result))
        elif a.command in ('plan-card-resources','plan-card-version','build-card-version','plan-lore-profile','build-lore-profile','plan-character-agent','build-character-agent','plan-risu-lore','build-risu-lore','plan-scylla','build-scylla','plan-agnai-memory','build-agnai-memory','plan-agnai-character','build-agnai-character'):
            request=bounded_json(a.input,2*MAX_CARD)
            result={'plan-card-resources':plan_card_resources,'plan-card-version':plan_version,'build-card-version':build_version,'plan-lore-profile':plan_lore_profile,'build-lore-profile':build_lore_profile,'plan-character-agent':plan_agent,'build-character-agent':build_agent,'plan-risu-lore':plan_risu,'build-risu-lore':build_risu,'plan-scylla':plan_scylla,'build-scylla':build_scylla,'plan-agnai-memory':plan_agnai,'build-agnai-memory':build_agnai,'plan-agnai-character':plan_character,'build-agnai-character':build_character}[a.command](request)
            if a.output and result.get('ready') is not False:
                with a.output.open('xb') as f:f.write(encoded(result if a.command.startswith('plan-') else result['payload']))
        elif a.command in ('plan-charx','build-charx'):
            request=bounded_json(a.input,2*MAX_CARD)
            card=request.get('card') if a.command=='build-charx' and isinstance(request,dict) else request
            assets=load_assets(card,a.assets_dir)
            if a.command=='build-charx':
                out=build_charx(request,assets)
                with a.output.open('xb') as f:f.write(out)
                result={'ready':True,'output_sha256':hashlib.sha256(out).hexdigest(),'bytes':len(out),'native_verified':False}
            else:
                result=plan_charx(card,assets)
                if a.output:
                    with a.output.open('xb') as f:f.write(encoded(result))
        elif a.command in ('verify-charx','extract-charx-asset'):
            with a.input.open('rb') as f:raw=f.read(MAX_CHARX+1)
            if a.command=='verify-charx':
                result=verify_charx(raw)
                if a.output:
                    with a.output.open('xb') as f:f.write(encoded(result))
            else:
                out=extract_asset(raw,a.asset)
                with a.output.open('xb') as f:f.write(out)
                result={'ready':True,'output_sha256':hashlib.sha256(out).hexdigest(),'bytes':len(out),'native_verified':False}
        elif a.command in ('inspect-charx','extract-card-charx'):
            with a.input.open('rb') as f:raw=f.read(MAX_CHARX+1)
            result=inspect_charx(raw) if a.command=='inspect-charx' else extract_charx_card(raw)
            if a.output:
                with a.output.open('xb') as f:f.write(encoded(result))
        elif a.command in ('inspect-card-png','extract-card-png','plan-card-png','build-card-png'):
            path=a.portrait if a.command=='build-card-png' else a.input
            with path.open('rb') as f:raw=f.read(MAX_PNG+1)
            if a.command=='build-card-png':
                out=build_png(raw,bounded_json(a.input,2*MAX_CARD))
                with a.output.open('xb') as f:f.write(out)
                result={'ready':True,'output_sha256':hashlib.sha256(out).hexdigest(),'bytes':len(out),'native_verified':False}
            else:
                if a.command=='inspect-card-png':result=inspect_png(raw)
                elif a.command=='extract-card-png':result=extract_card(raw,a.card_version)
                else:result=plan_png(raw,bounded_json(a.card,MAX_CARD),a.mode)
                if a.output:
                    with a.output.open('xb') as f:f.write(encoded(result))
        else:
            d=strict_load(a.input.read_text(encoding='utf-8-sig'))
            if a.command in ('save-create','save-restore','save-transfer','save-chat-pack','save-chat-unpack','save-chat-transfer'):result={'save-create':save_create,'save-restore':save_restore,'save-transfer':save_transfer,'save-chat-pack':chat_pack,'save-chat-unpack':chat_unpack,'save-chat-transfer':chat_extra}[a.command](save_read(a.input.read_text(encoding='utf-8-sig')))
            elif a.command=='audit-migration-ledger':result=audit_migration_ledger(d)
            elif a.command=='inspect-source':result=inspect_external(d)
            elif a.command=='convert':result=convert(d,name=a.name,source_format=a.source_format)
            elif a.command=='plan-migration':result=plan(d)
            elif a.command=='merge-lore':result=merge_lore(d)
            elif a.command=='reverse-companion':result=reverse_companion(d)
            elif a.command=='build-janitor':result=build_janitor(d)
            elif a.command=='partition-lore':result=partition_lore(d)
            elif a.command=='plan-janitor-lorebook':result=plan_janitor_lore(d,a.name,a.source_format)
            elif a.command=='mechanics-prepare':result=prepare(d)
            elif a.command=='mechanics-plan':result=plan_review(d)
            elif a.command=='plan-vflip-character':result=plan_vflip(d)
            elif a.command=='build-vflip-character':result=build_vflip(d)
            elif a.command=='plan-portable-character':result=plan_portable(d)
            elif a.command=='build-portable-character':result=build_portable(d)
            elif a.command=='plan-crushon-world-card':result=plan_world(d)
            elif a.command=='build-crushon-world-card':result=build_world(d)
            elif a.command=='plan-editor-draft':result=plan_editor(d)
            elif a.command=='build-editor-draft':result=build_editor(d)
            elif a.command=='plan-aidungeon-story-cards':result=plan_aid_cards(d)
            elif a.command=='build-aidungeon-story-cards':result=build_aid_cards(d)
            elif a.command=='plan-st-character':result=plan_st_character(d)
            elif a.command=='build-st-character':result=build_st_character(d)
            elif a.command=='plan-vflip-lorebook':result=plan_vflip_lore(d,a.name,a.source_format)
            elif a.command=='build-vflip-lorebook':result=build_vflip_lore(d)
            else:result=build(d)
            if a.output and result.get('ready') is not False and result.get('shape_ok') is not False:
                data=result['payload'] if a.command in ('build-saucepan','build-vflip-character','build-st-character','build-vflip-lorebook','build-portable-character','build-aidungeon-story-cards','build-editor-draft','build-crushon-world-card') else result
                blob=encoded(data)
                with a.output.open('xb') as f:f.write(blob)
            if result.get('ready') is True and a.command=='build-janitor' and a.card_out:
                with a.card_out.open('xb') as f:f.write(encoded(result['payload']))
            if result.get('ready') is True and a.command=='partition-lore' and a.parts_dir:
                a.parts_dir.mkdir()
                for i,part in enumerate(result['parts'],1):
                    with (a.parts_dir/f'part-{i:03d}.json').open('xb') as f:f.write(encoded(part['payload']))
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return int(result.get('ready') is False or result.get('shape_ok') is False or (a.command=='audit-migration-ledger' and not result['review_complete']) or (a.command in ('review-migration-behavior','review-context-migration','review-mechanics-migration','review-universe-sync') and result['review_status']=='BLOCKED'))
    except (ValueError,TypeError,OSError) as e:
        print(json.dumps({'error':str(e)},ensure_ascii=False));return 1
if __name__=='__main__':raise SystemExit(main())
