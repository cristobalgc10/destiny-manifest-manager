"""The OpenAPI document must describe exactly the public routes in urls.py."""

import json
import re

from django.test import SimpleTestCase
from django.urls import get_resolver


def public_routes():
    routes = set()
    for pattern in get_resolver().url_patterns:
        text = str(pattern.pattern)
        if text.startswith('api/public/'):
            routes.add('/' + re.sub(r'<(?:\w+:)?(\w+)>', r'{\1}', text))
    return routes


class OpenApiTests(SimpleTestCase):
    def spec(self):
        response = self.client.get('/api/public/openapi.json')
        self.assertEqual(response.status_code, 200)
        return response, json.loads(response.content)

    def test_served_with_cache_and_cors(self):
        response, spec = self.spec()
        self.assertEqual(response['Content-Type'], 'application/json')
        self.assertEqual(response['Cache-Control'], 'public, max-age=3600')
        self.assertEqual(response['Access-Control-Allow-Origin'], '*')
        self.assertTrue(spec['openapi'].startswith('3.1'))

    def test_every_public_route_is_documented_and_vice_versa(self):
        _, spec = self.spec()
        self.assertEqual(set(spec['paths']), public_routes())

    def test_operations_are_get_only_with_ids_and_responses(self):
        _, spec = self.spec()
        ids = []
        for path, item in spec['paths'].items():
            self.assertEqual(list(item), ['get'], path)
            ids.append(item['get']['operationId'])
            self.assertIn('200', item['get']['responses'], path)
            declared = {name for name in re.findall(r'\{(\w+)\}', path)}
            in_path = {param['name'] for param in self.resolve(spec, item['get'].get('parameters', [])) if param['in'] == 'path'}
            self.assertEqual(declared, in_path, path)
        self.assertEqual(len(ids), len(set(ids)))

    def test_all_refs_resolve(self):
        _, spec = self.spec()
        for ref in re.findall(r'"\$ref":\s*"#/([^"]+)"', json.dumps(spec)):
            node = spec
            for part in ref.split('/'):
                node = node[part]

    def resolve(self, spec, params):
        out = []
        for param in params:
            if '$ref' in param:
                node = spec
                for part in param['$ref'][2:].split('/'):
                    node = node[part]
                param = node
            out.append(param)
        return out
