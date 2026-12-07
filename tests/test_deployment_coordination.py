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
