import unittest
from specthread_monitor.events import token_usage
from specthread_monitor.telemetry import usage_intervals

A='01951d7f-b507-7200-8000-000000000001'
B='01951d7f-b507-7200-8000-000000000002'

def sample(n,work=A,phase='verify'):
    return {'usage':{'input_tokens':n,'output_tokens':n,'total_tokens':n*2,'cached_input_tokens':0,'reasoning_output_tokens':n//2},'usage_cumulative':True,'gate_work':{'work':work,'phase':phase}}

class TokenScopeTest(unittest.TestCase):
    def test_unknown_is_not_zero_and_subset_fields_are_not_added(self):
        value=token_usage({'usage':{'input_tokens':100,'output_tokens':20,'cached_input_tokens':50,'reasoning_output_tokens':10}},'codex')
        self.assertEqual(value['total'],120);self.assertEqual(value['reasoning'],10)
        self.assertIsNone(value['cache_write']);self.assertEqual(value['cache_read'],50)
        self.assertEqual(token_usage({'usage':{'input_tokens':1,'output_tokens':2}},'codex')['cache_read'],None)

    def test_contiguous_deltas_dedup_reset_switch_gap_and_phase(self):
        previous=sample(10);current=sample(15)
        rows=usage_intervals(current,previous,'codex');self.assertEqual(rows[0]['total'],10)
        current['usage_scopes']=rows
        self.assertEqual(usage_intervals(current,current,'codex')[0]['total'],10)
        self.assertEqual(usage_intervals(sample(5),current,'codex')[0]['total'],10)
        self.assertEqual(usage_intervals(sample(20,B),current,'codex')[0]['total'],10)
        self.assertEqual(usage_intervals(sample(20,phase='complete'),current,'codex')[0]['total'],10)
        self.assertEqual(usage_intervals({**sample(20),'usage_partial':True},current,'codex')[0]['total'],10)
        self.assertEqual(usage_intervals({'usage':sample(20)['usage'],'usage_cumulative':True},current,'codex')[0]['total'],10)
        self.assertEqual(usage_intervals(sample(20),{},'codex'),[])

    def test_project_observation_carry_isolated_sessions_and_repeat_sample(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from specthread_monitor.project_events import record,read
        from specthread_monitor.events import collect
        from unittest.mock import patch
        with TemporaryDirectory() as tmp, patch("specthread_monitor.project_events.location", side_effect=lambda root:root/"observations"):
            root=Path(tmp).resolve()
            def event(n,session='first',work=A):
                return {**sample(n,work),'cwd':str(root),'session_id':session,'hook_event_name':'PostToolUse'}
            record(root,'codex',event(10));record(root,'codex',event(15))
            record(root,'codex',event(900,'parallel'))
            record(root,'codex',event(15));record(root,'codex',event(20,work=B));record(root,'codex',event(25,work=B))
            result=collect(root,[],read(root))
            sessions={s['session']:s for s in result['sessions']}
            self.assertNotIn('usage_scopes',sessions['parallel'])
            self.assertEqual([(r['work'],r['total']) for r in sessions['first']['usage_scopes']],[(A,10),(B,10)])
            self.assertEqual(sessions['first']['usage']['total'],50)
