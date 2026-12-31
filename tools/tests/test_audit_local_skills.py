"""Regression checks for independent and duplicated Codex personal skills."""
from contextlib import redirect_stdout
import importlib.util
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

script=Path(__file__).resolve().parents[1]/'audit_local_skills.py'
spec=importlib.util.spec_from_file_location('skill_audit',script)
audit_module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)


class PersonalSkillAuditTests(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory(prefix='skill-audit-regression-')
        self.addCleanup(self.temporary.cleanup)
        self.base=Path(self.temporary.name)
        self.root=self.base/'library'
        self.user=self.base/'user'
        self.root.mkdir()
        (self.root/'skills.json').write_text(json.dumps({'skills':[{'name':'orca-linear'}]}),encoding='utf-8')
        self.entry(self.root/'skills/orca-linear','orca-linear')
        self.layout=self.base/'layout.json'
        self.layout.write_text(json.dumps({'links':[]}),encoding='utf-8')

    @staticmethod
    def entry(folder,name):
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'SKILL.md').write_text(f'---\nname: {name}\ndescription: Test fixture.\n---\n',encoding='utf-8')

    def run_audit(self):
        output=StringIO()
        with patch.object(audit_module,'ROOT',self.root),patch.object(audit_module.Path,'home',return_value=self.user),redirect_stdout(output):
            code=audit_module.audit(self.layout, installed_root=self.root)
        return code,json.loads(output.getvalue())

    def test_distinct_linear_is_not_a_duplicate(self):
        self.entry(self.user/'.codex/skills/linear','linear')
        code,report=self.run_audit()
        self.assertEqual(code,0)
        self.assertEqual(report['duplicate_real_copies'],{})
        self.assertEqual(report['library_skills'],1)
        self.assertEqual(report['personal_skills'],2)
        self.assertEqual([row['name'] for row in report['out_of_library_skills']],['linear'])

    def test_same_name_in_a_second_real_folder_is_a_duplicate(self):
        self.entry(self.user/'.codex/skills/orca-linear','orca-linear')
        code,report=self.run_audit()
        self.assertEqual(code,1)
        self.assertEqual(len(report['duplicate_real_copies']['orca-linear']),2)

    def test_bundled_system_entry_is_excluded(self):
        self.entry(self.user/'.codex/skills/.system','orca-linear')
        code,report=self.run_audit()
        self.assertEqual(code,0)
        self.assertEqual(report['duplicate_real_copies'],{})


if __name__=='__main__':unittest.main()
