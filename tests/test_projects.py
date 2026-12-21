"""Local regression suite. No external service calls."""
import os
import secrets
import tempfile
import unittest
from unittest.mock import patch,Mock
import server
from catalog import defaults,tools
from fastapi.testclient import TestClient
from projects import markets,brief,provider,vision
import numpy as np
import math
import base64
import json
from backup import snapshot


class Projects(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env=patch.dict(os.environ,STATE_DB=self.tmp.name+'/test.sqlite3')
        self.env.start()
        self.addCleanup(self.env.stop)
        server.limits.clear()
        self.client=TestClient(server.app,headers={'X-Lab':'1'})
        self.addCleanup(self.client.close)

    def send(self,key,status=200,**kw):
        resp=self.client.post('/api/'+key,json={**defaults(key),**kw})
        self.assertEqual(resp.status_code,status,resp.text[:300])
        return resp.json()

    def test_endpoints(self):
        self.assertEqual(self.client.get('/healthz').json(),{'ok':True})
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertEqual(len(self.client.get('/api/tools').json()['tools']),10)
        for key in tools:
            with self.subTest(key=key):
                self.assertTrue(self.send(key)['metrics'])

    def test_origin(self):
        self.assertEqual(self.client.post('/api/brief',json={},headers={'Origin':'https://example.invalid'}).status_code,403)
        self.assertEqual(self.client.get('/.env').status_code,404)

    def test_auth(self):
        pw=secrets.token_hex(16)
        with patch.object(server,'private',True),patch.object(server,'users',{'one':{'password':pw,'customer':'sample-2'}}),patch.dict(os.environ,PUBLIC_ORIGIN='https://lab.example'):
            self.assertEqual(self.client.get('/').status_code,401)
            self.client.auth=('one',pw)
            self.send('support',422,_customer='sample-1')
            self.assertEqual(self.send('support',order='A2011')['title'],'Pencil case')

    def test_bad_pdf(self):
        self.assertEqual(self.client.post('/api/pdf',content=b'this is not a PDF').status_code,422)

    def test_retrieval(self):
        self.assertIn("21 days",self.send("library")['body'])
        self.assertEqual(self.send("library",question="quantum orbits")['metrics']['Matches'],0)
        self.assertIn('[2.1.1]',self.send("library",source='Spring.\fReturns are available for 10 days.',question='Returns?')['body'])

    def test_bad_citation(self):
        with patch.object(provider,'ask',return_value='Invented [99.4.4]'):
            self.assertNotIn('Invented',self.send('library',model=True)['body'])

    def test_brief(self):
        self.assertIn("28 minutes",self.send("brief")["body"])
        self.assertTrue(brief.review("99 hours [1.1.1]",[("1.1.1","12 hours",1)]))
        self.assertTrue(brief.review("12 hours [9]",[("1.1.1","12 hours",1)]))

    def test_model_contract_and_daily_limit(self):
        mock=Mock()
        mock.json.return_value={"choices":[{"message":{"content":"Within 21 days [1.1.1]"}}]}
        with patch.dict(os.environ,CHAT_MODEL='test',CHAT_KEY='fixture',CHAT_CALLS_PER_DAY='1'),patch.object(provider.httpx,'post',return_value=mock) as call:
            self.assertEqual(self.send('library',model=True)['metrics']['Method'],'Model draft')
            self.send('library',422,model=True)
            self.assertEqual(call.call_count,1)

    def test_direction(self):
        frames=[base64.b64encode(a.tobytes()).decode() for a in vision.scene()]
        result=self.send('vision',frames=frames)
        self.assertEqual([result['metrics'][k] for k in ['Tracks','Right','Left']],[3,2,1])
        self.send('vision',422,frames=['bad','bad'])

    def test_realtime(self):
        events=[]
        vision.process(vision.scene(),64,170,8,emit=events.append)
        self.assertEqual(len(events),80)
        self.assertEqual((events[-1]['right'],events[-1]['left']),(2,1))

    def test_return(self):
        self.send('support',422,order='A2011')
        self.send('support',422,order='A1043',message='return')
        self.send('support',422,confirm='not-issued')
        pending=self.send('support',message='return')
        self.assertEqual(self.send('support')['title'],'Field notebook')
        result=self.send('support',confirm=pending['confirm'])
        self.assertEqual(self.send('support',confirm=pending['confirm'])['body'],result['body'])
        with provider.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM returns").fetchone()[0],1)

    def test_orders_contract(self):
        receipt=dict(order_id='A1042',product='Test',customer_id='sample-1',status='Delivered',eligible=True)
        with patch.dict(os.environ,ORDERS_URL='https://example.invalid',ORDERS_KEY='fixture'),patch.object(provider.httpx,'get') as get,patch.object(provider.httpx,'post') as post:
            get.return_value.json.return_value={**receipt,'customer_id':'other'}
            self.send('support',422)
            get.return_value.json.return_value=receipt
            code=self.send('support',message='return')['confirm']
            post.assert_not_called()
            post.return_value.json.return_value={**receipt,'return_id':'R1'}
            self.assertEqual(self.send('support',confirm=code)['body'],'R1')
            self.assertTrue(post.call_args.kwargs['headers']['Idempotency-Key'])
            self.send('support',422,confirm=code)
            post.assert_called_once()

    def test_matching(self):
        seen={r.split(',')[1] for r in defaults('match')['events'].splitlines() if r.startswith('S2,')}
        self.assertTrue(seen.isdisjoint(r[0] for r in self.send('match')['tables'][0]['rows']))
        self.assertEqual(self.send('match',shopper='new')['metrics']['Mode'],'Popularity')

    def test_no_future_leak(self):
        before=self.send('demand')
        rows=defaults('demand')['series'].splitlines()
        rows[-1]=rows[-1].split(',')[0]+',9999'
        from projects import demand
        with patch.object(demand,'predict',wraps=demand.predict) as spy:
            self.send('demand',series='\n'.join(rows))
            self.assertTrue(all(9999 not in c.args[0] for c in spy.call_args_list[:-1]))
            self.assertIn(9999,spy.call_args_list[-1].args[0])
        self.assertEqual(len(before['tables'][1]['rows']),28)

    def test_shap(self):
        result=self.send('churn')
        for i,prob in enumerate(result['probabilities']):
            total=sum(r[-1] for r in result['tables'][1]['rows'] if r[0]==['C11','C30','C41'][i])
            self.assertAlmostEqual(1/(1+math.exp(-result['baseline']-total)),prob,places=5)

    def test_segmentation(self):
        result=self.send('segments')
        self.assertEqual(len(result['tables'][1]['rows']),90)
        self.assertEqual(sum(r[1] for r in result['tables'][0]['rows']),90)

    def test_experiments(self):
        self.send('experiment',422,wins_b=99999)
        self.assertEqual(self.send('experiment',visits_b=6200,wins_b=616)['metrics']['Two-sided p'],'1')
        self.assertIn("allocation",self.send('experiment',visits_b=10000)['title'])

    def test_strategy(self):
        prices=np.array([[10],[50],[60],[60]],dtype=float)
        eq,_=markets.simulate(prices,np.ones_like(prices),.01)
        self.assertAlmostEqual(eq[-1],1.2*.99)
        eq,_=markets.simulate(prices,np.array([[0],[1],[1],[1]]),0)
        self.assertEqual(eq[-1],1)

    def test_backup(self):
        code=self.send('support',message='return')['confirm']
        receipt=self.send('support',confirm=code)['body']
        snapshot(os.environ['STATE_DB'],self.tmp.name+'/copy.db')
        snapshot(self.tmp.name+'/copy.db',self.tmp.name+'/restored.db')
        with self.assertRaises(FileExistsError):
            snapshot(self.tmp.name+'/copy.db',self.tmp.name+'/restored.db')
        with patch.dict(os.environ,STATE_DB=self.tmp.name+'/restored.db'):
            self.assertEqual(self.send('support')['body'],receipt)
