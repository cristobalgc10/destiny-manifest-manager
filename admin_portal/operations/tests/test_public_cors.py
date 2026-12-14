from django.test import SimpleTestCase


class PublicCorsTests(SimpleTestCase):
    def test_get_is_open_to_any_origin_without_credentials(self):
        response = self.client.get('/api/public/home/?lang=fr', HTTP_ORIGIN='https://example.org')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response['Access-Control-Allow-Origin'], '*')
        self.assertNotIn('Access-Control-Allow-Credentials', response)
        self.assertNotIn('Vary', response)

    def test_preflight_is_204_and_only_reads(self):
        response = self.client.options('/api/public/items/123/', HTTP_ORIGIN='https://example.org',
                                       HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET')
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b'')
        self.assertEqual(response['Access-Control-Allow-Origin'], '*')
        self.assertEqual(response['Access-Control-Allow-Methods'], 'GET, HEAD, OPTIONS')
        self.assertEqual(response['Access-Control-Max-Age'], '86400')
        self.assertNotIn('Access-Control-Allow-Credentials', response)

    def test_control_characters_still_400_with_cors(self):
        response = self.client.get('/api/public/search/?q=a%00b')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response['Access-Control-Allow-Origin'], '*')

    def test_writes_are_not_allowed(self):
        response = self.client.post('/api/public/changes/')
        self.assertEqual(response.status_code, 405)

    def test_admin_routes_get_no_cors(self):
        self.assertNotIn('Access-Control-Allow-Origin', self.client.get('/admin/login/'))
        self.assertNotIn('Access-Control-Allow-Origin', self.client.options('/admin/login/'))
