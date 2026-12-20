"""Verify executable tool boundaries and the model/tool message exchange."""
import json
import io
import socket
import threading
import unittest
from http.server import BaseHTTPRequestHandler,HTTPServer
from unittest.mock import patch
import deck_agent
import deck_tools


class ToolTests(unittest.TestCase):
    def test_numeric_calculator_and_boundaries(self):
        self.assertEqual(deck_tools.calculate('(12 * 7) / 3.5')['result'],24)
        for expr in ["__import__('os').system('id')",'2**1000000','(1).__class__','9'*1000,'1/0','(-1)**0.5','1e300']:
            with self.assertRaises((ValueError,ZeroDivisionError,SyntaxError)):deck_tools.calculate(expr)

    def test_inventory_distinguishes_radios_and_root_buses(self):
        result=deck_tools.network_inventory()
        self.assertTrue(all(i['wireless'] for i in result['wireless_interfaces']))
        self.assertTrue(all(not i['wireless'] for i in result['other_interfaces']))
        self.assertTrue(all(not i['usb_id'].startswith('1d6b:') for i in result['usb_devices']))

    def test_unregistered_commands_and_arguments_never_run(self):
        tools=deck_tools.Toolset(lambda q:{'sources':[]})
        for name,args in [('shell',{'command':'id'}),('device_status',{'target':'pi'}),
            ('network_inventory',{'command':'id'}),('library_search',{'query':3}),
            ('calculate',{'expression':'1','extra':1})]:
            with self.assertRaises(ValueError):tools.execute(name,args)

    def test_tools_inspect_the_hosting_pi_without_remote_transport(self):
        tools=deck_tools.Toolset(lambda q:{'sources':[]})
        status=tools.execute('device_status',{})
        self.assertEqual(status['hostname'],socket.gethostname())
        self.assertNotIn('connection',status)
        self.assertIn('memory',status)
        self.assertTrue(status['filesystems'])
        inventory=tools.execute('network_inventory',{})
        self.assertNotIn('connection',inventory)
        self.assertIn('usb_devices',inventory)

    def test_model_observes_tool_result_before_answering(self):
        requests=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                requests.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                message=({'role':'assistant','content':None,'tool_calls':[{'id':'call1','type':'function',
                    'function':{'name':'calculate','arguments':'{"expression":"12*7/3.5"}'}}]}
                    if len(requests)==1 else {'role':'assistant','content':'The result is 24.'})
                output=json.dumps({'choices':[{'message':message,'finish_reason':'stop'}]}).encode()
                self.send_response(200);self.send_header('Content-Length',str(len(output)));self.end_headers();self.wfile.write(output)
        server=HTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            job={};deck_agent.run('Calculate 12*7/3.5',deck_tools.Toolset(None),job,lambda:False,
                'http://127.0.0.1:'+str(server.server_port))
            self.assertEqual(job['status'],'done');self.assertEqual(job['calls'][0]['result']['result'],24)
            reply=requests[1]['messages'][-1]
            self.assertEqual(reply['role'],'tool');self.assertEqual(reply['tool_call_id'],'call1')
            self.assertEqual(json.loads(reply['content'])['result'],24)
        finally:server.shutdown();server.server_close();thread.join()

    def test_repeated_tool_requests_stop_at_step_limit(self):
        message={'role':'assistant','content':None,'tool_calls':[{'id':'call1','type':'function',
            'function':{'name':'calculate','arguments':'{"expression":"1+1"}'}}]}
        payload=json.dumps({'choices':[{'message':message,'finish_reason':'tool_calls'}]}).encode()
        with patch('deck_agent.urlopen',side_effect=lambda *a,**k:io.BytesIO(payload)) as requests:
            job={}
            with self.assertRaisesRegex(RuntimeError,'step limit'):
                deck_agent.run('Repeat forever',deck_tools.Toolset(None),job,lambda:False)
            self.assertEqual(requests.call_count,4);self.assertEqual(len(job['calls']),3)

    def test_cancelled_job_never_runs_a_tool_or_model(self):
        with patch('deck_agent.urlopen') as requests:
            deck_agent.run('Read status',deck_tools.Toolset(None),{},lambda:True)
            requests.assert_not_called()

    def test_source_lookup_returns_verified_references_without_generated_advice(self):
        message={'role':'assistant','content':None,'tool_calls':[{'id':'call1','type':'function',
            'function':{'name':'library_search','arguments':'{"query":"tomato seeds"}'}}]}
        payload=json.dumps({'choices':[{'message':message,'finish_reason':'tool_calls'}]}).encode()
        source={'title':'Seed manual','page':6,'url':'/read/67?page=6','excerpt':'Original text.'}
        with patch('deck_agent.urlopen',side_effect=lambda *a,**k:io.BytesIO(payload)) as requests:
            job={};deck_agent.run('Find tomato seed pages',deck_tools.Toolset(lambda q:{'sources':[source.copy()]}),job,lambda:False)
            self.assertEqual(requests.call_count,1)
            self.assertEqual(job['answer_mode'],'verified_reference_list')
            self.assertEqual(job['sources'][0],{**source,'citation':'S1'})
            self.assertEqual(job['status'],'done')


if __name__=='__main__':unittest.main()
