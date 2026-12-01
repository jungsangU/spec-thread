import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from sdd_core.evidence import content_hash
from sdd_core.gates import result_summary
from sdd_core.records import read_document, update_source_records, write_document
from sdd_core.version_sync import install_skills, require_skills, plan_sync, reference_paths
import test_fileless_development as fileless


class TokenOptimizationTest(unittest.TestCase):
    setUp=fileless.FilelessDevelopmentTest.setUp
    invoke=fileless.FilelessDevelopmentTest.invoke
    enter=fileless.FilelessDevelopmentTest.enter
    prepare=fileless.FilelessDevelopmentTest.prepare
    def test_map_no_change_keeps_bytes_mtime_metadata_and_shared_links(self):
        doc=read_document(self.root,'source-map.yaml')
        from test_verification_profiles import A
        (self.root/'helper.py').write_text('value = 1')
        doc['mappings']=[{'feature_id':A,'note':'retain legacy metadata','sources':[{'path':'app.py','note':'contract'},{'path':'helper.py'}]}]
        write_document(self.root,'source-map.yaml',doc)
        path=self.root/'.specify/baseline/source-map.yaml';before=path.read_bytes();mtime=path.stat().st_mtime_ns
        row=read_document(self.root,'source-map.yaml')['mappings'][0]
        update_source_records(self.root,[{'feature_id':A,'expected':content_hash(row),'sources':[{'path':'helper.py'},{'path':'app.py'},{'path':'app.py'}]}])
        self.assertEqual(path.read_bytes(),before);self.assertEqual(path.stat().st_mtime_ns,mtime)
        with self.assertRaises(ValueError):
            update_source_records(self.root,[{'feature_id':A,'expected':content_hash(row),'sources':[{'path':'missing.py'}]}])
        self.assertEqual(path.read_bytes(),before)
        with self.assertRaisesRegex(ValueError,'부가정보 충돌'):
            update_source_records(self.root,[{'feature_id':A,'expected':content_hash(row),'sources':[{'path':'app.py'},{'path':'app.py','note':'conflicting duplicate'}]}])
        self.assertEqual(path.read_bytes(),before)

    def test_query_current_work_avoids_execution_history_but_detail_remains(self):
        from sdd_core.development import query
        identifier=self.enter();self.assertEqual(self.prepare(identifier)[0],0)
        from sdd_core.gates import execute_gate
        execute_gate(self.root,identifier,'project-tests')
        current=query(self.root,work=identifier)['work_item'];detail=query(self.root,work=identifier,history=True)['work_item']
        self.assertNotIn('gate_results',current);self.assertIn('gate_results',detail)
        self.assertEqual(current['gates'][0]['status'],'PASS')
        self.assertLess(len(json.dumps(current)),len(json.dumps(detail)))

    def test_cli_summary_preserves_failure_stderr_warning_exit_and_original_record(self):
        full={'status':'PASS','inputs':{'a':'hash'},'execution':{'exit_code':0,'stdout':'ok\n'*500+'WARNING: useful\n','stderr':'native diagnostic'},'evidence':['actual.log']}
        before=json.dumps(full);summary=result_summary(full)
        self.assertEqual(summary['execution']['exit_code'],0)
        self.assertEqual(summary['execution']['stderr'],'native diagnostic')
        self.assertEqual(summary['execution']['warnings'],['WARNING: useful'])
        self.assertEqual(json.dumps(full),before);self.assertLess(len(json.dumps(summary)),len(before))
        failed={**full,'status':'FAIL'};self.assertEqual(result_summary(failed),failed)

    def test_both_agent_references_integrity_and_unknown_overwrite_protection(self):
        for agent in ('codex','claude'):
            with self.subTest(agent=agent),TemporaryDirectory() as tmp:
                root=Path(tmp);(root/'.specify').mkdir();install_skills(root,agent)
                references=reference_paths(agent);self.assertTrue(references)
                for name,data in references.items():self.assertEqual((root/name).read_bytes(),data)
                require_skills(root,agent)
                from sdd_core.baseline import scaffold
                import sys
                scaffold(root)
                preview,_,_=plan_sync(root,{'agent':agent,'quality':[{'features':[], 'paths':['.specify/baseline/features.yaml'],'command':[sys.executable,'-c','pass']}]})
                self.assertTrue(set(references).issubset(preview['inputs']))
                name=next(iter(references));(root/name).write_bytes(b'local edit')
                with self.assertRaises(ValueError):require_skills(root,agent)
                from sdd_core.baseline import scaffold
                scaffold(root)
                with self.assertRaisesRegex(ValueError,'Skill 참조'):
                    plan_sync(root,{'agent':agent,'quality':[]})

    def test_map_rename_delete_shared_feature_and_stale_current_gate(self):
        from test_verification_profiles import A
        from test_version_sync import B
        from sdd_core.development import query
        from sdd_core.gates import execute_gate
        update_source_records(self.root,[{'feature_id':A,'expected':None,'sources':[{'path':'app.py'}]},
                                         {'feature_id':B,'expected':None,'sources':[{'path':'app.py'}]}])
        doc=read_document(self.root,'source-map.yaml');row=doc['mappings'][0]
        (self.root/'moved.py').write_bytes((self.root/'app.py').read_bytes())
        update_source_records(self.root,[{'feature_id':A,'expected':content_hash(row),'sources':[{'path':'moved.py'}]}])
        rows=read_document(self.root,'source-map.yaml')['mappings']
        self.assertEqual(rows[0]['sources'],[{'path':'moved.py'}]);self.assertEqual(rows[1]['sources'],[{'path':'app.py'}])
        update_source_records(self.root,[{'feature_id':A,'expected':content_hash(rows[0]),'sources':[]}])
        self.assertEqual(query(self.root,feature=A)['source_map'][0]['sources'],[])
        self.assertEqual(len(query(self.root,feature=B)['source_map']),1)
        identifier=self.enter();self.prepare(identifier);execute_gate(self.root,identifier,'project-tests')
        (self.root/'app.py').write_text('changed implementation')
        self.assertEqual(query(self.root,work=identifier)['work_item']['gates'][0]['status'],'STALE')

    def test_current_query_survives_invalidated_gate_basis_without_claiming_pass(self):
        from sdd_core.development import query
        from sdd_core.gates import execute_gate,work_item
        identifier=self.enter();self.prepare(identifier);execute_gate(self.root,identifier,'project-tests')
        item=work_item(self.root,identifier)[1]
        basis=next(iter(item['gate_revisions'][-1]['basis']))
        (self.root/basis).write_text('changed approval basis')
        current=query(self.root,work=identifier)['work_item']
        self.assertEqual(current['gate_state']['status'],'BLOCKED');self.assertEqual(current['gates'],[])
        self.assertIn('gate_results',query(self.root,work=identifier,history=True)['work_item'])
        review={'status':'PASS','review':{'status':'PASS','reviewer':'actual','conclusion':'Important qualified finding'}}
        self.assertEqual(result_summary(review)['review'],review['review'])
