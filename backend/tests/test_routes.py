import unittest
import warnings
from collections import Counter
from fastapi.routing import APIRoute
from app.main import create_app


class RouteTest(unittest.TestCase):
 def test_routes_and_openapi_operation_ids_are_unique(self):
  app=create_app('sqlite:///:memory:',cookie_secure=False)
  self.addCleanup(app.state.engine.dispose)
  registrations=Counter(
   (method,route.path)
   for route in app.routes if isinstance(route,APIRoute)
   for method in route.methods
  )
  with self.subTest(check='route registrations'):
   self.assertEqual({key:count for key,count in registrations.items() if count>1},{})
  with warnings.catch_warnings(record=True) as captured:
   warnings.simplefilter('always')
   schema=app.openapi()
  with self.subTest(check='OpenAPI generation'):
   self.assertEqual([str(item.message) for item in captured if 'Duplicate Operation ID' in str(item.message)],[])
  operation_ids=[
   operation['operationId']
   for path in schema['paths'].values()
   for method,operation in path.items()
   if method in {'get','post','put','patch','delete','head','options','trace'}
  ]
  with self.subTest(check='OpenAPI operation IDs'):
   self.assertEqual(len(operation_ids),len(set(operation_ids)))


if __name__=='__main__':unittest.main()
