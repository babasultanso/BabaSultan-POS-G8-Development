"""Replay preserved IDs against a disposable DB clone; never writes the source DB."""
from __future__ import annotations
import argparse, hashlib, json, shutil, sqlite3, tempfile, time, sys
from contextlib import closing
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'g7'))
from local_core import Core

ORDER='BSO-46953F9766B68B13E3D7D8E4'
PAYMENT='BSP-0D556BD4574D27A8D1506DC5'

def counts(path):
    with closing(sqlite3.connect(path)) as c:
        return {t:c.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in ('orders','payments','prep_usage','lot_issues','audit')}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('source_db',type=Path);a=ap.parse_args()
    before_hash=hashlib.sha256(a.source_db.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(prefix='bs-historical-idem-') as td:
        clone=Path(td)/'g7.sqlite';shutil.copy2(a.source_db,clone)
        core=Core(clone,'test')
        with core.db() as c:
            order=dict(c.execute('SELECT * FROM orders WHERE id=?',(ORDER,)).fetchone())
            pay=dict(c.execute('SELECT * FROM payments WHERE id=?',(PAYMENT,)).fetchone())
            assert c.execute('SELECT count(*) FROM orders WHERE id=?',(ORDER,)).fetchone()[0]==1
            assert c.execute('SELECT count(*) FROM payments WHERE id=?',(PAYMENT,)).fetchone()[0]==1
            user=c.execute("SELECT id FROM users WHERE role='Owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
            assert user, 'No active Owner in preserved test DB'
            actor=user['id']
        token='historical-clone-session';core.sessions[token]=(actor,time.time()+3600);cookie='bs_session='+token
        order_payload={'idem':order['idem'],'kind':order['kind'],'shift':order['shift'],'status':'PLACED',
          'catalog_hash':order['catalog_hash'],'lines':[{'sku':'MANGO-JUICE','qty':1}]}
        payment_payload={'idem':pay['idem'],'method':pay['method'],'amount_cents':pay['amount_cents'],
          'payer':pay['payer'],'reference':pay['reference'],'evidence':pay['evidence']}
        start=counts(clone)
        replay_order=core.handle('POST','/api/orders',order_payload,cookie)[0]
        replay_payment=core.handle('POST',f'/api/orders/{ORDER}/payments',payment_payload,cookie)[0]
        after_replay=counts(clone)
        assert replay_order['id']==ORDER and replay_payment['payments'][0]['id']==PAYMENT
        assert start==after_replay, (start,after_replay)
        one=core.handle('GET','/api/sync/snapshot',None,cookie)[0]
        two=core.handle('GET','/api/sync/snapshot',None,cookie)[0]
        assert one['sha256']==two['sha256']
        assert counts(clone)==start
    assert hashlib.sha256(a.source_db.read_bytes()).hexdigest()==before_hash, 'Source DB changed during clone replay'
    print('PASS preserved IDs replayed once on clone; orders/payments/prep/lot/audit counts unchanged; repeated snapshot hash stable; source DB SHA unchanged')
if __name__=='__main__': main()

