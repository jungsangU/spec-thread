import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from specthread_monitor.telemetry import claude_usage
from specthread_monitor.events import token_usage
from specthread_monitor.observe import work_context

class WorkTelemetryTest(unittest.TestCase):
    def test_claude_counts_usage_without_copying_messages_and_deduplicates_chunks(self):
        with TemporaryDirectory() as temp:
            root=Path(temp);config=root/'config';path=config/'projects/p/session.jsonl';path.parent.mkdir(parents=True)
            rows=[{'cwd':str(root),'sessionId':'session','type':'user','message':'NEVER COPY THIS'+'x'*20000}]
            for output in (2,5):rows.append({'sessionId':'session','type':'assistant','message':{'id':'m1','content':'PRIVATE','usage':{'input_tokens':10,'output_tokens':output,'cache_read_input_tokens':3}}})
            path.write_text('\n'.join(json.dumps(row) for row in rows),encoding='utf-8')
            raw={'hook_event_name':'Stop','session_id':'session','transcript_path':str(path)}
            with patch.dict(os.environ,{'CLAUDE_CONFIG_DIR':str(config)}):
                result=claude_usage(raw,[root]);self.assertEqual(result['usage']['output_tokens'],5)
                self.assertNotIn('PRIVATE',str(result));self.assertNotIn('NEVER COPY',str(result))
                self.assertEqual(token_usage(result,'claude')['total'],18)
                self.assertIsNone(claude_usage(raw,[root/'other']))
                self.assertIsNone(claude_usage({**raw,'session_id':'foreign'},[root]))
                self.assertEqual(claude_usage({**raw,'hook_event_name':'PreToolUse'},[root])['usage']['output_tokens'],5)

    def test_unknown_usage_stays_unknown_and_codex_cumulative_is_not_doubled(self):
        self.assertIsNone(token_usage({},'codex'))
        result=token_usage({'type':'event_msg','payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':10,'output_tokens':4,'cached_input_tokens':5}}}},'codex')
        self.assertEqual(result['total'],14);self.assertTrue(result['cumulative'])

    def test_time_excludes_reused_gate_execution(self):
        row={'request_context':{'objective':'윈도우 설치 수정'},'started_at':'2026-11-30T00:00:00+00:00','completed_at':'2026-11-30T00:01:00+00:00','gate_results':{'a':[{'execution':{'duration_seconds':2}},{'reused_from':'prior','execution':{'duration_seconds':2}}]},'verification':{'steps':{'implement':[{'elapsed_seconds':20}]}}}
        result=work_context(row);self.assertEqual(result['elapsed_seconds'],60);self.assertEqual(result['verification_seconds'],2);self.assertEqual(result['procedure_seconds']['implement'],20)

    def test_combined_development_has_explicit_work_link(self):
        from specthread_monitor.events import observed_gate_work
        work='01951d7f-b507-7200-8000-000000000001'
        base={'hook_event_name':'PostToolUse','tool_name':'Bash'}
        for verb in ('develop-prepare','develop-finish'):
            self.assertEqual(observed_gate_work({**base,'tool_input':{'command':f'python -X utf8 .specify/sdd-core {verb} {work} --stdin'}})['work'],work)
        entry={**base,'tool_input':{'command':'python .specify/sdd-core develop-enter FEATURE --agent claude'},'tool_response':{'stdout':json.dumps({'work_item':work,'status':'pending'})}}
        self.assertEqual(observed_gate_work(entry)['work'],work)
        self.assertIsNone(observed_gate_work({**entry,'tool_response':{'stdout':'not a result'}}))

    def test_absolute_paths_heredoc_and_native_codex_commands_link_the_work(self):
        from specthread_monitor.events import observed_gate_work
        work='01951d7f-b507-7200-8000-000000000001'
        commands=[
            f'"C:\\Program Files\\Python\\python.exe" -I -X utf8 "C:\\한글 앱\\.specify\\sdd-core" develop-prepare {work} --stdin <<"JSON"\n{{"reason":"a; b"}}\nJSON',
            f'& "C:\\Python\\python.exe" "C:\\app\\.specify\\sdd-core" gate-run {work} project-tests',
            f'"/home/user/venv/bin/python" -X utf8 "/home/user/app space/.specify/sdd-core" develop-finish {work} --stdin',
        ]
        for command in commands:
            event={'hook_event_name':'PreToolUse','tool_name':'Bash','tool_input':{'command':command}}
            self.assertEqual(observed_gate_work(event)['work'],work,command)
            event.update(tool_name='exec_command',tool_input={'cmd':command})
            self.assertEqual(observed_gate_work(event)['work'],work,command)
        for command in (f'python unrelated.py develop-prepare {work}',f'python .specify/sdd-core status {work} && echo forged',f'python .specify/sdd-core status {work}\necho next',f'python .specify/sdd-core status {work} <<JSON\n{{}}\nJSON\necho unrelated'):
            self.assertIsNone(observed_gate_work({'hook_event_name':'PreToolUse','tool_name':'Bash','tool_input':{'command':command}}))

    def test_work_link_survives_event_retention_without_cross_session_inference(self):
        from specthread_monitor.project_events import LIMIT,record,read
        from specthread_monitor.events import collect
        from specthread_monitor.server import connect_sessions
        work='01951d7f-b507-7200-8000-000000000001';new='01951d7f-b507-7200-8000-000000000002'
        with TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            with patch('specthread_monitor.project_events.location',return_value=root/'events'):
                def event(session,**extra):return {'cwd':str(root),'session_id':session,'hook_event_name':'PostToolUse',**extra}
                record(root,'claude',event('a',gate_work={'work':work,'phase':'develop'}))
                for _ in range(LIMIT+2):record(root,'claude',event('a'))
                record(root,'claude',event('b'));record(root,'codex',event('a'))
                sessions=collect(root,[],read(root))['sessions']
                lookup={(s['agent'],s['session']):s for s in sessions}
                self.assertEqual(lookup['claude','a']['gate_work'],{'work':work,'phase':None})
                self.assertIsNone(lookup['claude','b']['gate_work']);self.assertIsNone(lookup['codex','a']['gate_work'])
                baseline={'features':[],'items':[{'id':work,'declared_features':[],'request_context':{'objective':'설치 오류 수정'},'status':'in_progress','gates':[]}]}
                connect_sessions(baseline,sessions)
                self.assertEqual(lookup['claude','a']['context']['request']['objective'],'설치 오류 수정')
                record(root,'claude',event('a',gate_work={'work':new,'phase':None}));record(root,'claude',event('a'))
                self.assertEqual(read(root)[-1][1]['gate_work']['work'],new)

    def test_single_project_work_is_a_display_topic_without_fabricating_ownership(self):
        from specthread_monitor.server import connect_sessions
        topic='관리자 페이지에서 홈 인사말을 수정할 수 있게 한다.'
        work={'id':'work','status':'in_progress','request_context':{'objective':topic},'declared_features':[],'gates':[]}
        baseline={'items':[work],'features':[]}
        sessions=[{'agent':'codex','session':'one','state':'working'}]
        connect_sessions(baseline,sessions)
        self.assertEqual(sessions[0]['context']['project_topic'],topic)
        self.assertIsNone(sessions[0]['context']['work']);self.assertEqual(sessions[0]['context']['gates'],[])
        sessions.append({'agent':'claude','session':'two','state':'working'})
        connect_sessions(baseline,sessions)
        self.assertTrue(all(s['context']['project_topic'] is None for s in sessions))
        sessions=sessions[:1];baseline['items'].append({**work,'id':'another'})
        connect_sessions(baseline,sessions);self.assertIsNone(sessions[0]['context']['project_topic'])
        baseline['items']=[];connect_sessions(baseline,sessions)
        self.assertIsNone(sessions[0]['context']['project_topic'])

    def test_codex_native_rollout_matches_runtime_session_and_uses_reported_total(self):
        from datetime import datetime,timezone
        from uuid import uuid4
        from specthread_monitor.telemetry import codex_usage
        from sdd_core.cli import uuid7
        runtime=str(uuid7());thread=str(uuid7())
        with TemporaryDirectory() as temp:
            root=Path(temp);home=root/'codex';folder=home/'sessions'/datetime.now(timezone.utc).strftime('%Y/%m/%d');folder.mkdir(parents=True)
            path=folder/f'rollout-2026-11-30T00-00-00-{thread}.jsonl'
            header={'type':'session_meta','payload':{'id':thread,'session_id':runtime,'cwd':str(root)}}
            event={'type':'event_msg','payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':100,'output_tokens':30,'cached_input_tokens':50,'cache_write_input_tokens':4,'total_tokens':134}}}}
            path.write_text(json.dumps(header)+'\n'+json.dumps(event)+'\n',encoding='utf-8')
            with patch.dict(os.environ,{'CODEX_HOME':str(home)}):
                usage=codex_usage(runtime,[root]);self.assertEqual(usage['total'],134);self.assertEqual(usage['cache_read'],50)
                self.assertTrue(usage['cumulative']);self.assertFalse(usage['partial'])
                self.assertIsNone(codex_usage(runtime,[root/'foreign']))
                self.assertIsNone(codex_usage(str(uuid4()),[root],transcript_path=path))
                outside=root/f'rollout-{thread}.jsonl';outside.write_bytes(path.read_bytes())
                self.assertIsNone(codex_usage(runtime,[root],transcript_path=outside))
                path.write_text(json.dumps(header)+'\n'+json.dumps({'type':'event_msg','payload':{'type':'token_count','info':{}}})+'\n',encoding='utf-8')
                self.assertIsNone(codex_usage(runtime,[root]))

    def test_cumulative_usage_survives_followup_hooks_without_double_counting(self):
        from specthread_monitor.project_events import record,read
        from specthread_monitor.events import collect
        with TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            with patch('specthread_monitor.project_events.location',return_value=root/'events'):
                event={'cwd':str(root),'session_id':'claude-session','hook_event_name':'PostToolUse'}
                record(root,'claude',{**event,'usage':{'input_tokens':10,'output_tokens':5},'usage_cumulative':True})
                for _ in range(4):record(root,'claude',event)
                usage=collect(root,[],read(root))['sessions'][0]['usage']
                self.assertEqual(usage['total'],15)
                record(root,'claude',{**event,'session_id':'other'})
                self.assertNotIn('usage',read(root)[-1][1])
