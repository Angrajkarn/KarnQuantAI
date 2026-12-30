import unittest
from fastapi.testclient import TestClient
from backend.api import app
class API(unittest.TestCase):
    def test_read(self):
        c=TestClient(app)
        self.assertEqual(c.get('/').status_code,200)
        self.assertEqual(len(c.get('/summary').json()['skill']),6)
        self.assertEqual(c.post('/orders').status_code,404)
        with c.websocket_connect('/replay/Logistic') as ws:
            self.assertEqual(ws.receive_json()['mode'],'HISTORICAL_REPLAY')
