import json
import unittest
from pathlib import Path
import yaml
from validate_manifest import validate

class EnablementTests(unittest.TestCase):
    def test_profile_only_enables_explicit_stock_rules(self):
        manifest=validate()
        self.assertEqual(manifest['selected_rules'],89)
        self.assertEqual(manifest['enabled_rules'],94)
        rows=yaml.safe_load(Path(__file__).with_name('enablement.yaml').read_text())
        self.assertEqual(len(rows),13)
        self.assertTrue(all(set(r)=={'rule','enabled'} and r['enabled'] is True for r in rows))
        self.assertEqual({r['rule'] for r in rows},set(manifest['enabled_by_profile']))

    def test_inventory_is_a_complete_census_with_stated_exclusions(self):
        import csv
        here=Path(__file__).parent
        rules={i['rule'] for f in sorted((here/'rules').glob('*.yaml')) for i in (yaml.safe_load(f.read_text()) or []) if 'rule' in i}
        rows=list(csv.DictReader((here/'rule-inventory.csv').open()))
        self.assertEqual({r['rule'] for r in rows},rules)
        self.assertEqual(len(rows),len(rules))
        self.assertEqual({r['rule'] for r in rows if r['selection']=='selected'},{c['rule'] for c in validate()['cases']})
        excluded=[r for r in rows if r['selection']!='selected']
        self.assertEqual(len(excluded),6)
        for r in excluded:
            self.assertEqual(r['selection'],'excluded')
            self.assertTrue(r['reason'].startswith(('Requires a direct system call','Excluded (')),r['rule'])
