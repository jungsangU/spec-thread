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
            rows=[{'cwd':str(root),'sessionId':'session','type':'user','message':'NEVER COPY THIS'}]
            for output in (2,5):rows.append({'sessionId':'session','type':'assistant','message':{'id':'m1','content':'PRIVATE','usage':{'input_tokens':10,'output_tokens':output,'cache_read_input_tokens':3}}})
            path.write_text('\n'.join(json.dumps(row) for row in rows),encoding='utf-8')
            raw={'hook_event_name':'Stop','session_id':'session','transcript_path':str(path)}
            with patch.dict(os.environ,{'CLAUDE_CONFIG_DIR':str(config)}):
                result=claude_usage(raw,[root]);self.assertEqual(result['usage']['output_tokens'],5)
                self.assertNotIn('PRIVATE',str(result));self.assertNotIn('NEVER COPY',str(result))
                self.assertEqual(token_usage(result,'claude')['total'],18)
                self.assertIsNone(claude_usage(raw,[root/'other']))
                self.assertIsNone(claude_usage({**raw,'session_id':'foreign'},[root]))
                self.assertIsNone(claude_usage({**raw,'hook_event_name':'PreToolUse'},[root]))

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
