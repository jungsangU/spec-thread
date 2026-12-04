"""Read-only optimization must preserve fresh validation and mutable isolation."""
import os
import unittest
from copy import deepcopy
from unittest.mock import patch

import yaml
import test_lifecycle_gates as lifecycle
from sdd_core import baseline, development, governance, records
from sdd_core.analysis import record_analysis
from sdd_core.gates import work_item_read


class ReadOnlyRecordsTest(unittest.TestCase):
    write = lifecycle.LifecycleGateTest.write
    def setUp(self):
        lifecycle.LifecycleGateTest.setUp(self)
        record_analysis(self.root, self.analysis)
        self.identifier = development.enter(self.root, 'codex', [lifecycle.A],
            {'objective': 'Verify read-only isolation'})['work_item']
        self.ledger = self.root / '.specify/baseline/work-items.yaml'

    def test_public_reads_and_selected_work_are_independent(self):
        with records.read_scope():
            doc = records.read_document(self.root, 'work-items.yaml')
            _, selected = work_item_read(self.root, self.identifier)
            selected['status'] = 'invalid'
            doc['work_items'][0]['status'] = 'invalid'
            doc.original['work_items'][0]['status'] = 'invalid'
            self.assertNotEqual(work_item_read(self.root, self.identifier)[1]['status'], 'invalid')
            baseline.validate(self.root)

    def test_readonly_validation_does_not_copy_or_mutate_ledger(self):
        with records.read_scope():
            before = deepcopy(records._read_value(self.root, 'work-items.yaml'))
            original = records.deepcopy
            def checked(value, *args, **kwargs):
                self.assertFalse(isinstance(value, dict) and 'work_items' in value)
                return original(value, *args, **kwargs)
            with patch.object(records, 'deepcopy', side_effect=checked):
                baseline.validate(self.root)
                work_item_read(self.root, self.identifier)
            self.assertEqual(records._read_value(self.root, 'work-items.yaml'), before)

    def test_byte_change_is_detected_even_with_preserved_mtime(self):
        with records.read_scope():
            baseline.validate(self.root)
            stamp = self.ledger.stat()
            data = yaml.safe_load(self.ledger.read_text())
            data['work_items'][0]['status'] = 'invalid'
            self.ledger.write_text(yaml.safe_dump(data))
            os.utime(self.ledger, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
            with patch('sdd_core.governance.observe_core'):
                self.assertEqual(governance.run(self.root, self.identifier, {})['status'], 'blocked')

    def test_external_spec_deletion_is_not_hidden_by_parsed_reuse(self):
        with records.read_scope():
            baseline.validate(self.root)
            (self.root / 'specs/a/spec.md').unlink()
            with patch('sdd_core.governance.observe_core'):
                self.assertEqual(governance.run(self.root, self.identifier, {})['status'], 'blocked')
