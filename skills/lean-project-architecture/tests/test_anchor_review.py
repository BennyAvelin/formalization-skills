"""Source fidelity, version binding and export boundaries for anchor packets."""
import base64
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from html.parser import HTMLParser

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/build_anchor_review.py'
spec = importlib.util.spec_from_file_location('anchor_review_builder', SCRIPT)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class Tags(HTMLParser):
    def __init__(self):
        super().__init__(); self.tags=[]
    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class AnchorReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'Definition.lean'
        self.source.write_bytes(b'module\r\n\r\n@[expose] public def Example.value : Nat := 1\r\n')
        self.packet = {'title':'Anchor review','source_version':'Source v1',
                       'lean_toolchain':'leanprover/lean4:v4.33.1', 'items':[
                           {'id':'definition','name':'Example.value','kind':'definition',
                            'file':'Definition.lean'}]}
        self.packet_path = self.root/'packet.json'
    def load(self, packet=None):
        self.packet_path.write_text(json.dumps(packet or self.packet))
        return builder.load_packet(self.packet_path, self.root)

    def test_exact_bytes_survive_snapshot_and_zip(self):
        snapshot, files = self.load()
        item = snapshot['items'][0]
        original = self.source.read_bytes()
        self.assertEqual(base64.b64decode(item['bytes_b64']), original)
        self.assertEqual(item['code'].encode(), original)
        self.assertEqual(item['code_sha256'], builder.digest(original))
        with zipfile.ZipFile(io.BytesIO(builder.source_archive(snapshot, files))) as archive:
            self.assertEqual(archive.read('source/Definition.lean'), original)
            self.assertEqual(json.loads(archive.read('review-snapshot.json'))['snapshot_id'], snapshot['snapshot_id'])
        self.assertEqual(item['audit']['status'], 'pending')

    def test_reproducible_and_changed_source_invalidates_snapshot(self):
        first, files = self.load(); again, again_files = self.load()
        self.assertEqual(first, again)
        self.assertEqual(builder.source_archive(first, files), builder.source_archive(again, again_files))
        self.source.write_bytes(self.source.read_bytes().replace(b':= 1',b':= 2'))
        changed, _ = self.load()
        self.assertNotEqual(first['snapshot_id'], changed['snapshot_id'])
        self.assertNotEqual(first['items'][0]['code_sha256'], changed['items'][0]['code_sha256'])

    def test_report_is_required_and_bound_to_snapshot(self):
        packet = copy.deepcopy(self.packet)
        packet['items'][0]['audit']={'status':'pass'}
        with self.assertRaisesRegex(ValueError,'report file'): self.load(packet)
        report=self.root/'audit.txt'; report.write_text('Independent review: PASS\n')
        packet['items'][0]['audit']['file']='audit.txt'
        inputs, _=self.load()
        packet['items'][0]['audit']['reviewed_inputs_sha256']=inputs['review_inputs_sha256']
        first, _=self.load(packet)
        report.write_text('Independent review: PASS; source references clarified\n')
        changed, _=self.load(packet)
        self.assertNotEqual(first['snapshot_id'],changed['snapshot_id'])
        self.assertEqual(changed['items'][0]['audit']['sha256'],builder.digest(report.read_bytes()))

    def test_changed_review_inputs_reject_old_audit_pass(self):
        inputs, _=self.load()
        report=self.root/'audit.txt';report.write_text('Review of original inputs: PASS')
        packet=copy.deepcopy(self.packet)
        packet['items'][0]['audit']={'status':'pass','file':'audit.txt',
            'reviewed_inputs_sha256':inputs['review_inputs_sha256']}
        accepted,_=self.load(packet)
        self.assertEqual(accepted['review_inputs_sha256'],inputs['review_inputs_sha256'])
        self.source.write_bytes(self.source.read_bytes().replace(b':= 1',b':= 2'))
        with self.assertRaisesRegex(ValueError,'current review_inputs_sha256'): self.load(packet)

    def test_definition_closure_and_source_version_are_audit_inputs(self):
        second=self.root/'Theorem.lean';second.write_text('module\npublic theorem target : True := True.intro\n')
        packet=copy.deepcopy(self.packet)
        packet['items'].append({'id':'target','name':'target','kind':'theorem','file':'Theorem.lean','uses':['definition']})
        inputs,_=self.load(packet)
        (self.root/'audit.txt').write_text('Review: PASS')
        packet['items'][1]['audit']={'status':'pass','file':'audit.txt',
            'reviewed_inputs_sha256':inputs['review_inputs_sha256']}
        self.load(packet)
        changed=copy.deepcopy(packet);changed['source_version']='Source v2'
        with self.assertRaisesRegex(ValueError,'current review_inputs_sha256'):self.load(changed)
        self.source.write_bytes(self.source.read_bytes().replace(b':= 1',b':= 2'))
        with self.assertRaisesRegex(ValueError,'current review_inputs_sha256'):self.load(packet)

    def test_outside_paths_and_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as outer:
            outside=Path(outer)/'private.lean';outside.write_text('private source')
            for filename in [str(outside),'../private.lean']:
                with self.subTest(filename=filename):
                    packet=copy.deepcopy(self.packet);packet['items'][0]['file']=filename
                    with self.assertRaises(ValueError): self.load(packet)
            (self.root/'escape.lean').symlink_to(outside)
            packet=copy.deepcopy(self.packet);packet['items'][0]['file']='escape.lean'
            with self.assertRaises(ValueError):self.load(packet)

    def test_unknown_dependencies_and_duplicate_identities_rejected(self):
        packet=copy.deepcopy(self.packet);packet['items'][0]['uses']=['missing']
        with self.assertRaisesRegex(ValueError,'missing'):self.load(packet)
        packet=copy.deepcopy(self.packet);packet['items'].append(copy.deepcopy(packet['items'][0]))
        with self.assertRaisesRegex(ValueError,'unique'):self.load(packet)

    def test_html_like_input_is_text_not_executable_markup(self):
        payload='</script><img src=x onerror="alert(1)">@@TITLE@@'
        self.source.write_text('module\n-- '+payload+'\n')
        packet=copy.deepcopy(self.packet);packet['title']=payload
        packet['items'][0]['source_statement']=payload
        snapshot,files=self.load(packet)
        document=builder.render(snapshot,files)
        parsed=Tags();parsed.feed(document)
        self.assertEqual(sum(tag=='script' for tag,_ in parsed.tags),2)
        self.assertFalse(any(tag=='img' or any(k.startswith('on') for k in attrs) for tag,attrs in parsed.tags))
        self.assertIn('@@TITLE@@',document)
        embedded=document.split('<script type="application/json" id="packet-data">')[1].split('</script>')[0]
        self.assertEqual(json.loads(embedded)['items'][0]['code'],snapshot['items'][0]['code'])
        self.assertNotIn('<',embedded)

    def test_output_cannot_overwrite_input(self):
        self.load()
        original=self.source.read_bytes()
        with self.assertRaisesRegex(ValueError,'overwrite'):
            builder.build(self.packet_path,self.root,self.source)
        self.assertEqual(self.source.read_bytes(),original)


    def test_hard_link_to_any_input_is_rejected_without_changes(self):
        self.load()
        template=self.root/'template.html';template.write_bytes(builder.ASSET.read_bytes())
        with patch.object(builder,'ASSET',template):
            for target in [self.source,self.packet_path,template]:
                with self.subTest(target=target.name):
                    output=self.root/'linked-output.html'
                    output.unlink(missing_ok=True)
                    os.link(target,output)
                    before=target.read_bytes()
                    with self.assertRaisesRegex(ValueError,'overwrite'):
                        builder.build(self.packet_path,self.root,output)
                    self.assertEqual(target.read_bytes(),before)
                    output.unlink()

    def test_atomic_replace_does_not_truncate_unrelated_hard_link(self):
        self.load()
        other=self.root/'unrelated.txt';other.write_text('retain this data')
        output=self.root/'output.html';os.link(other,output)
        builder.build(self.packet_path,self.root,output)
        self.assertEqual(other.read_text(),'retain this data')
        self.assertIn('<!doctype html>',output.read_text())


if __name__=='__main__':
    unittest.main()
