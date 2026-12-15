from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse


class SplashTests(TestCase):
    def test_splash_is_public_and_wired_up(self):
        r = self.client.get('/splash/')
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        self.assertIn('<canvas id="c"', html)
        self.assertIn('landing/splash.min.js', html)
        self.assertIn(reverse('portal:login'), html)           # client login link
        self.assertIn('mailto:sc@strangercollective.com', html)

    def test_built_bundle_exists_and_has_no_cdn_dependency(self):
        path = finders.find('landing/splash.min.js')
        self.assertTrue(path, 'run landing/build.sh')
        with open(path, encoding='utf-8') as f:
            js = f.read()
        self.assertNotIn("from './three.module.js'", js)                      # actually bundled
        self.assertIn('Three.js Authors', js)                                 # licence notice kept
