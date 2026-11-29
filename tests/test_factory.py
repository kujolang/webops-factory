import http.client, sys, tempfile, unittest, shutil, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from siteops import *
from factory import verify
import factory
import siteops
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
class ContractTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.site=self.base/'site';shutil.copytree(ROOT/'examples/studio-site',self.site)
    def tearDown(self):self.tmp.cleanup()
    def edits(self):
        values=read(ROOT/'examples/studio.json')['fixtureValues'];return [{'findingId':f['id'],'value':values[f['file']+':'+f['kind']],'reason':'Fixture repair'} for f in audit(self.site)]
    def test_example_has_five_findings(self):self.assertEqual(len(audit(self.site)),5)
    def test_audit_binds_exact_bytes_and_keeps_per_page_kind_ordinals(self):
        root=self.base/'audit'
        root.mkdir()
        raw='<html>\r\n<head></head>\r\n<body>café\r\n<img src="image.png"><img src="image.png">\r\n</body></html>'.encode()
        for name in ['a.html','b.html']:
            (root/name).write_bytes(raw)
        findings=audit(root)
        expected=[]
        for name in ['a.html','b.html']:
            for kind,ordinal in [('title',0),('description',0),('image_alt',0),('image_alt',1)]:
                expected.append(hashlib.sha256(f'{name}:{kind}:{ordinal}'.encode()).hexdigest()[:12])
        self.assertEqual([f['id'] for f in findings],expected)
        self.assertEqual({f['sourceSha256'] for f in findings},{hashlib.sha256(raw).hexdigest()})
        edits=[{'findingId':f['id'],'value':'Reviewed copy','reason':'Regression fixture'} for f in findings]
        self.assertEqual(apply(root,findings,edits),8)
        self.assertEqual(audit(root),[])
    def test_roles_and_review_share_the_verified_snapshot_context(self):
        mission=self.base/'mission.json'
        sample=read(ROOT/'examples/studio.json')
        write(mission,{**sample,'site':self.site.name})
        requests={}
        original=factory.propose

        def proposal(run,key,role,task,data,schema,fixture):
            requests[key]=data
            return original(run,key,role,task,data,schema,fixture)

        with patch.object(factory,'RUNS',self.base/'runs'), patch.object(factory,'evidence',return_value={'lensExitCode':0}), patch.object(factory,'site_context',wraps=factory.site_context) as context, patch.object(factory,'propose',side_effect=proposal):
            self.assertEqual(factory.execute(mission,fixture=True),0)
        context.assert_called_once()
        review=requests['independent-review']
        for key in ['metadata-auditor','link-health-auditor','accessibility-auditor']:
            self.assertEqual(requests[key]['pages'],review['sourcePages'])
            self.assertEqual(requests[key]['illustrations'],review['illustrations'])
            self.assertEqual(requests[key]['availableFiles'],review['availableFiles'])

    def test_repeated_link_lookup_preserves_occurrences_and_refreshes_next_audit(self):
        root=self.base/'links'
        (root/'nested').mkdir(parents=True)
        html='<html><head><title>Links</title><meta name="description" content="Paths"></head><body>'
        html+='<a href="target.html">Target</a>'*3+'</body></html>'
        (root/'index.html').write_text(html)
        (root/'nested/index.html').write_text(html)
        (root/'target.html').write_text('<title>Target</title><meta name="description" content="Path">')
        with patch.object(siteops,'local_target',wraps=siteops.local_target) as resolve:
            findings=audit(root)
            self.assertEqual(resolve.call_count,2)
        self.assertEqual([f['file'] for f in findings],['nested/index.html']*3)
        self.assertEqual(len({f['id'] for f in findings}),3)
        shutil.copyfile(root/'target.html',root/'nested/target.html')
        self.assertEqual(audit(root),[])

    def test_intake_validates_without_collecting_audit_tags_and_preserves_bytes(self):
        source=self.base/'intake-source'
        source.mkdir()
        html=b'<html>\r\n<head></head><body><img src="photo.png" /></body></html>'
        page=source/'index.html'
        page.write_bytes(html)
        with patch.object(siteops,'Tags',side_effect=AssertionError('audit tag collection')):
            destination=self.base/'accepted'
            self.assertEqual(intake(source,destination),[{'path':'index.html','sha256':hashlib.sha256(html).hexdigest()}])
            self.assertEqual((destination/'index.html').read_bytes(),html)
            page.write_bytes(b'<html><img onload="blocked" /></html>')
            rejected=self.base/'rejected'
            with self.assertRaisesRegex(ValueError,'Inline event handlers'):
                intake(source,rejected)
        self.assertFalse(rejected.exists())

    def test_repair_offsets_preserve_unicode_separators_and_crlf_input(self):
        root=self.base/'unicode'
        root.mkdir()
        page=root/'index.html'
        page.write_bytes('<html>\r\n<head><title>Site</title><meta name="description" content="Paths"></head>\r\n<body><p>Alpha\u2028Beta\u0085Gamma</p>\r\n<img src="x.png">\r\n</body></html>'.encode('utf-8'))
        findings=audit(root)
        self.assertEqual([finding['kind'] for finding in findings],['image_alt'])
        self.assertEqual(apply(root,findings,[{'findingId':findings[0]['id'],'value':'A workshop','reason':'Verified description'}]),1)
        self.assertIn('Alpha\u2028Beta\u0085Gamma',page.read_text())
        self.assertIn('alt="A workshop"',page.read_text())
        self.assertEqual(audit(root),[])

    def test_repairs_clear_supported_checks(self):apply(self.site,audit(self.site),self.edits());self.assertEqual(audit(self.site),[])
    def test_source_snapshot_is_independent(self):
        snapshot=self.base/'snapshot';manifest=intake(self.site,snapshot);apply(snapshot,audit(snapshot),self.edits());self.assertEqual(len(audit(self.site)),5);self.assertEqual(len(manifest),5)
    def test_path_escape(self):
        for value in ['../private','/tmp/file','a/../../private']:
            with self.assertRaises(ValueError):confined(self.site,value)
    def test_symlinks_rejected(self):
        (self.site/'secret.html').symlink_to('/etc/passwd')
        with self.assertRaises(ValueError):intake(self.site,self.base/'out')
    def test_script_rejected(self):
        with (self.site/'index.html').open('a') as f:f.write('<script>alert(1)</script>')
        with self.assertRaises(ValueError):intake(self.site,self.base/'out')
    def test_svg_active_content_rejected(self):
        with (self.site/"workshop.svg").open("a") as f:f.write("<script>alert(1)</script>")
        with self.assertRaises(ValueError):intake(self.site,self.base/"out")
    def test_comment_title_is_not_a_title(self):
        p=self.site/"index.html";p.write_text(p.read_text().replace("<title></title>","<!-- <title>Fake title</title> -->"))
        self.assertTrue(any(f["kind"]=="title" for f in audit(self.site)))
        apply(self.site,audit(self.site),self.edits());self.assertEqual(audit(self.site),[])
    def test_event_handler_rejected(self):
        with (self.site/'index.html').open('a') as f:f.write('<img src="x" onerror="alert(1)">')
        with self.assertRaises(ValueError):intake(self.site,self.base/'out')
    def test_hidden_secrets_not_ingested(self):
        (self.site/'.env').write_text('secret');intake(self.site,self.base/'out');self.assertFalse((self.base/'out/.env').exists())
    def test_invented_finding_rejected(self):
        with self.assertRaises(ValueError):apply(self.site,audit(self.site),[{'findingId':'invented','value':'x','reason':'x'}])
    def test_remote_link_rejected(self):
        edits=self.edits();f=next(f for f in audit(self.site) if f['kind']=='broken_link');e=next(e for e in edits if e['findingId']==f['id']);e['value']='https://example.com'
        before=sha(self.site/'index.html')
        with self.assertRaises(ValueError):apply(self.site,audit(self.site),edits)
        self.assertEqual(sha(self.site/'index.html'),before)
    def test_markup_rejected(self):
        edits=self.edits();edits[0]['value']='<script>x</script>'
        with self.assertRaises(ValueError):apply(self.site,audit(self.site),edits)
    def test_changed_source_rejected(self):
        findings=audit(self.site);edits=self.edits();p=self.site/'index.html';p.write_text(' '+p.read_text())
        with self.assertRaises(ValueError):apply(self.site,findings,edits)
    def test_duplicate_edit_rejected(self):
        e=self.edits()[0]
        with self.assertRaises(ValueError):apply(self.site,audit(self.site),[e,e])
    def test_snapshot_binds_original_bytes_and_skips_excluded_subtrees(self):
        original=self.site/'index.html'
        expected=original.read_bytes().replace(b'\n',b'\r\n')
        original.write_bytes(expected)
        skipped=self.site/'node_modules'
        skipped.mkdir()
        (skipped/'ignored.js').write_text('not part of the export')
        out=self.base/'out'
        manifest=intake(self.site,out)
        self.assertEqual((out/'index.html').read_bytes(),expected)
        self.assertFalse((out/'node_modules').exists())
        self.assertEqual(next(f['sha256'] for f in manifest if f['path']=='index.html'),sha(original))

    def test_snapshot_applies_entry_budget(self):
        for index in range(4):
            (self.site/f'dir-{index}').mkdir()
        with patch.object(siteops,'MAX_ENTRIES',3), self.assertRaisesRegex(ValueError,'entry count'):
            intake(self.site,self.base/'out')
        self.assertFalse((self.base/'out').exists())

    def test_package_checks_declared_bytes_and_unique_paths(self):
        file=self.base/'file.txt'
        file.write_bytes(b'good')
        row={'path':'file.txt','sha256':sha(file),'bytes':4}
        manifest={'schema':'kujo.webops-factory.package/v1','files':[row]}
        package=self.base/'package.json'
        write(package,manifest)
        self.assertTrue(verify(self.base)['ok'])
        write(package,{**manifest,'files':[{**row,'bytes':3}]})
        with self.assertRaisesRegex(ValueError,'Package drift'):verify(self.base)
        write(package,{**manifest,'files':[row,{**row,'path':'./file.txt'}]})
        with self.assertRaisesRegex(ValueError,'Duplicate'):verify(self.base)

    def test_preview_head_keeps_metadata_without_a_body(self):
        with factory.Server(self.site) as url:
            port=int(url.rsplit(':',1)[1])
            with_bytes=(self.site/'index.html').read_bytes()
            connection=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
            try:
                connection.request('GET','/')
                response=connection.getresponse()
                self.assertEqual(response.status,200)
                self.assertEqual(response.read(),with_bytes)
                connection.request('HEAD','/',headers={'Host':'localhost'})
                response=connection.getresponse()
                self.assertEqual(response.status,200)
                self.assertEqual(response.getheader('Content-Length'),str(len(with_bytes)))
                self.assertIn("script-src 'none'",response.getheader('Content-Security-Policy'))
                self.assertEqual(response.read(),b'')
            finally:connection.close()

    def test_recent_runs_ignores_damaged_states(self):
        runs=self.base/'runs'
        good='20261113T131253Z-6e15286b'
        invalid='20261113T131254Z-6e15286b'
        (runs/invalid).mkdir(parents=True)
        (runs/invalid/'state.json').write_text('{')
        state={'id':good,'title':'Example','status':'approval_required','counts':{}}
        write(runs/good/'state.json',state)
        with patch.object(factory,'RUNS',runs):self.assertEqual(factory.recent_runs(),[state])

    def test_recorded_example_import_is_verified_and_repeatable(self):
        with patch.object(factory,'RUNS',self.base/'runs'):
            self.assertEqual(factory.import_example(),0)
            self.assertEqual(factory.import_example(),0)
            run=next((self.base/'runs').iterdir());self.assertTrue(verify(run)['ok'])
            self.assertEqual(run.stat().st_mode & 0o777,0o700)
            (run/'candidate/index.html').write_text('tampered')
            with self.assertRaises(ValueError):factory.import_example()
    def test_package_detects_drift(self):
        p=self.base/'file.txt';p.write_text('good');write(self.base/'package.json',{'schema':'kujo.webops-factory.package/v1','files':[{'path':'file.txt','sha256':sha(p)}]});self.assertTrue(verify(self.base)['ok']);p.write_text('changed')
        with self.assertRaises(ValueError):verify(self.base)
if __name__=='__main__':unittest.main()
