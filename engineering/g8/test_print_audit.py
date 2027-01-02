"""Synthetic local tests for G8 print event authorization and lifecycle."""
import datetime as dt
import sqlite3
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'g7'))
from local_core import Core, Problem

class PrintAudit(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.core=Core(Path(self.tmp.name)/'test'/'g8.sqlite','test',dt.date(2026,12,14))
        self.core.handle('POST','/api/bootstrap',{'id':'OWNER','name':'Synthetic owner','pin':'847261'},'')
        self.owner=self.login('OWNER','847261')
        for uid,role,pin in [('CASH','Cashier','187462'),('MGR','Manager','647281'),('EMP','Employee','384729')]:
            self.call('POST','/api/users',{'id':uid,'name':'Synthetic '+role,'role':role,'pin':pin},self.owner)
        self.cash=self.login('CASH','187462');self.manager=self.login('MGR','647281');self.employee=self.login('EMP','384729')
        with self.core.db() as c:
            c.execute('INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                ('BSO-SYNTHETIC','ORDER-SYNTHETIC','request-hash',1,'CASH','SHIFT-TEST','DINE_IN','PLACED','UNPAID','NEW',
                 '2026-12-14T10:00:00+00:00',250,'source','catalog','[]'))
        self.order='BSO-SYNTHETIC'
    def login(self,uid,pin):
        _,token=self.core.handle('POST','/api/login',{'id':uid,'pin':pin},'');return 'bs_session='+token
    def call(self,verb,path,p=None,cookie=''):
        return self.core.handle(verb,path,p,cookie)[0]
    def fails(self,status,fn):
        with self.assertRaises(Problem) as e:fn()
        self.assertEqual(e.exception.status,status)
    def test_print_request_failure_state_and_role_guards(self):
        req=self.call('POST','/api/print/log',{'order_id':self.order,'kind':'RECEIPT','outcome':'REQUESTED'},self.cash)
        self.assertEqual(req['outcome'],'REQUESTED')
        self.fails(409,lambda:self.call('POST','/api/print/log',{'order_id':self.order,'kind':'KITCHEN','outcome':'REQUESTED'},self.cash))
        preview=self.call('POST','/api/print/log',{'order_id':self.order,'kind':'KITCHEN_TEST','outcome':'REQUESTED'},self.cash)
        self.assertEqual(preview['kind'],'KITCHEN_TEST')
        self.core.mode='clean'
        self.fails(403,lambda:self.call('POST','/api/print/log',{'order_id':self.order,'kind':'KITCHEN_TEST','outcome':'REQUESTED'},self.cash))
        self.core.mode='test'
        with self.core.db() as c:
            self.assertEqual(c.execute('SELECT status FROM orders WHERE id=?',(self.order,)).fetchone()[0],'PLACED')
        self.fails(400,lambda:self.call('POST','/api/print/log',{'order_id':self.order,'kind':'RECEIPT','outcome':'SUCCESS'},self.cash))
        self.fails(409,lambda:self.call('POST','/api/print/log',{'order_id':self.order,'kind':'KITCHEN','outcome':'FAILED'},self.manager))
        self.fails(403,lambda:self.call('POST','/api/print/log',{'order_id':self.order,'kind':'RECEIPT','outcome':'FAILED'},self.employee))
        failed=self.call('POST','/api/print/log',{'order_id':self.order,'kind':'RECEIPT','outcome':'FAILED'},self.manager)
        self.assertEqual(failed['outcome'],'FAILED')
        with self.core.db() as c:
            c.execute("UPDATE orders SET status='KITCHEN' WHERE id=?",(self.order,))
        ticket=self.call('POST','/api/print/log',{'order_id':self.order,'kind':'KITCHEN','outcome':'REQUESTED'},self.cash)
        self.assertEqual(ticket['kind'],'KITCHEN')
        audit=self.call('GET','/api/audit',cookie=self.owner)
        self.assertGreaterEqual(audit['count'],7)
        c=sqlite3.connect(self.core.path)
        try: rows=c.execute('SELECT kind,outcome FROM print_events ORDER BY created,id').fetchall()
        finally: c.close()
        self.assertEqual(rows,[('RECEIPT','REQUESTED'),('KITCHEN_TEST','REQUESTED'),('RECEIPT','FAILED'),('KITCHEN','REQUESTED')])

if __name__=='__main__':unittest.main(verbosity=2)
