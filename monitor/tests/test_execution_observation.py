import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from specthread_monitor.project_events import record,read
from specthread_monitor.events import collect

class ExecutionObservationTest(unittest.TestCase):
    def test_counts_only_actual_completed_tools_not_model_calls_and_deduplicates_ids(self):
        with TemporaryDirectory() as tmp,patch('specthread_monitor.project_events.location',side_effect=lambda root:root/'observations'):
            root=Path(tmp).resolve();base={'cwd':str(root),'session_id':'native-one'}
            row={**base,'hook_event_name':'PostToolUse','tool_name':'Read','event_id':'actual-one'}
            record(root,'claude',row);record(root,'claude',row)
            record(root,'claude',{**base,'hook_event_name':'PostToolUse','tool_name':'Bash','core_call':True})
            record(root,'claude',{**base,'hook_event_name':'UserPromptSubmit'})
            record(root,'claude',{**base,'session_id':'other','hook_event_name':'PostToolUse','tool_name':'Read'})
            result=collect(root,[],read(root));sessions={row['session']:row for row in result['sessions']}
            metrics=sessions['native-one']['execution_metrics']
            self.assertEqual((metrics['read_calls'],metrics['bash_calls'],metrics['core_calls'],metrics['user_turns']),(1,1,1,1))
            self.assertIsNone(metrics['model_calls']);self.assertIsNone(metrics['average_input_context']);self.assertIsNone(metrics['compactions'])
            self.assertEqual(sessions['other']['execution_metrics']['read_calls'],1)

    def test_core_observation_never_fabricates_a_native_session(self):
        with TemporaryDirectory() as tmp,patch('specthread_monitor.project_events.location',side_effect=lambda root:root/'observations'):
            root=Path(tmp).resolve();record(root,'codex',{'cwd':str(root),'hook_event_name':'PostToolUse','core_event':{'work':'01951d7f-b507-7200-8000-000000000001','status':'action_required','action':'official_work'}})
            result=collect(root,[],read(root));self.assertEqual(result['sessions'],[]);self.assertEqual(len(result['governance_events']),1)

    def test_new_core_run_and_explicit_root_keep_the_real_work_link(self):
        from specthread_monitor.events import observed_gate_work
        work='01951d7f-b507-7200-8000-000000000001'
        for command in (f'python -X utf8 .specify/sdd-core develop-run {work} --stdin',
                        f'python -X utf8 .specify/sdd-core --root "C:\\한글 앱" develop-run {work} --stdin'):
            raw={'hook_event_name':'PostToolUse','tool_name':'Bash','tool_input':{'command':command}}
            self.assertEqual(observed_gate_work(raw),{'work':work,'phase':None})
