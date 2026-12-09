"""Guard valid deploys and verification runs against skipped upstream events."""
import unittest
from pathlib import Path

ROOT=Path('.github/workflows')
POST_DEPLOY=['accuracy-regression','appointment-regression','buyer-collections-regression',
 'customer-tour-playback','floorplan-viewer-regression','home-comparison-regression',
 'homepage-v2-live-test','page-spacing-regression','realtor-resource-regression',
 'shared-navigation-regression']

class DeploymentCoordination(unittest.TestCase):
    def read(self,name):
        return (ROOT/(name+'.yml')).read_text()
    def test_publish_queue(self):
        s=self.read('pages-v2-production')
        self.assertIn("group: ${{ github.event_name == 'workflow_run' && github.event.workflow_run.conclusion != 'success' && format('pages-v2-skipped-{0}', github.run_id) || 'pages-v2-production' }}",s)
        self.assertIn("cancel-in-progress: false",s)
        self.assertIn("if: github.event_name != 'workflow_run' || github.event.workflow_run.conclusion == 'success'",s)
        self.assertIn("ref: main",s)
    def test_backend_only_push_defers_to_refresh_but_frontend_does_not(self):
        # Both workflows must agree on the backend-only refresh triggers.
        import fnmatch,re
        def patterns(workflow,key):
            text=self.read(workflow)
            match=re.search(r"(?m)^    "+key+r":\n((?:      (?:#.*|- .*)\n)+)",text)
            self.assertIsNotNone(match)
            return re.findall(r"(?m)^      - '([^']+)'",match.group(1))
        ignored=patterns('pages-v2-production','paths-ignore')
        refresh=patterns('lennar-phase8-auto-refresh','paths')
        backend=['community_lifecycle.py','build_lennar_preview.py',
                 'build_inventory_with_recheck.py','verify_lennar_preview.py',
                 'lennar_phase6_dry_run.py','audit_orlando_public_pagination.py',
                 'orlando_inventory_authority.py','apply_orlando_inventory_authority.py',
                 'tests/test_orlando_inventory_authority.py','tests/test_community_lifecycle.py']
        def publish(paths):
            return any(not any(fnmatch.fnmatchcase(path,p) for p in ignored) for path in paths)
        for path in backend:
            self.assertIn(path,refresh)
            self.assertFalse(publish([path]))
        for path in ['index.html','homepage-v2-preview.html','assets/jm-language.js',
                     'assets/site-navigation.js','generate_community_pages.py',
                     'prepare_city_inventory.py','communities/rivington.html',
                     '.github/workflows/pages-v2-production.yml']:
            self.assertTrue(publish([path]))
            self.assertTrue(publish([backend[0],path]))
    def test_post_publish_queues(self):
        for name in POST_DEPLOY:
            with self.subTest(name=name):
                s=self.read(name)
                self.assertIn("github.event_name == 'workflow_run' && github.event.workflow_run.conclusion == 'success' && github.event.workflow_run.head_branch || github.run_id",s)
                self.assertIn("if: github.event_name != 'workflow_run' || github.event.workflow_run.conclusion == 'success'",s)
    def test_indexnow_queue(self):
        s=self.read('indexnow')
        self.assertIn("github.event.workflow_run.conclusion != 'success' || github.event.workflow_run.head_branch != 'main') && github.run_id",s)
        self.assertIn("github.event.workflow_run.conclusion == 'success' && github.event.workflow_run.head_branch == 'main'",s)
        self.assertIn("cancel-in-progress: false",s)

if __name__=='__main__':
    unittest.main()
