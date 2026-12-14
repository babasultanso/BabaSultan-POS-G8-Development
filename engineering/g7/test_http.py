"""Run the packaged server in an isolated temp directory and probe its HTTP boundary."""
import json
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path


ROOT=Path(__file__).resolve().parents[2]
URL=''


def request(path,method='GET',body=None,origin=None):
    if origin is None: origin=URL
    headers={}
    if method=='POST':
        headers={'Origin':origin,'X-BS-Request':'1','Content-Type':'application/json'}
    data=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request(URL+path,data=data,headers=headers,method=method)
    try:
        with urllib.request.urlopen(req,timeout=3) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


with tempfile.TemporaryDirectory() as d:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
    URL=f'http://127.0.0.1:{port}'
    app=subprocess.Popen([sys.executable,str(ROOT/'START_LOCAL.py'),'--mode','test',
                          '--no-browser','--data-dir',d,'--port',str(port)],cwd=ROOT,stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    try:
        for i in range(100):
            try:
                if request('/api/health')==200:
                    break
            except (urllib.error.URLError,TimeoutError):
                time.sleep(.05)
        else:
            raise AssertionError('localhost did not start')
        checks={'Home':request('/'),'POS':request('/POS.html'),'TimeClock':request('/TimeClock.html'),
                'SyncCenter':request('/SyncCenter.html'),'Kitchen Mode':request('/Kitchen_Mode.html'),'workbook blocked':request('/test/Restaurant_V8.xlsx'),
                'database blocked':request('/runtime/test/g7.sqlite'),
                'foreign origin blocked':request('/api/bootstrap','POST',
                    {'id':'TEST','name':'Synthetic','pin':'123456'},'http://other.invalid'),
                'unauthenticated orders':request('/api/orders'),'unauthenticated print log':request('/api/print/log','POST',{'order_id':'NOPE','kind':'RECEIPT','outcome':'REQUESTED'})}
        expected={'Home':200,'POS':200,'TimeClock':200,'SyncCenter':200,'Kitchen Mode':200,'workbook blocked':404,
                  'database blocked':404,'foreign origin blocked':403,'unauthenticated orders':401,'unauthenticated print log':401}
        assert checks==expected,(checks,expected)
        print('PASS localhost HTTP boundary:',checks)
    finally:
        app.terminate()
        try:
            app.wait(timeout=4)
        except subprocess.TimeoutExpired:
            app.kill()
