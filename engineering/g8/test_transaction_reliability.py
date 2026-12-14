"""G8.20 transaction recovery tests. All state is temporary and synthetic."""
import datetime as dt
import json
import sqlite3
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engineering" / "g7"))
from local_core import Core, Problem, canonical, digest


class TransactionReliability(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="g8_20_tx_")
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "isolated" / "synthetic.sqlite"
        self.core = Core(self.path, "test", dt.date(2026, 11, 27))
        self.core.handle("POST", "/api/bootstrap", {"id":"OWNER-820","name":"Synthetic owner","pin":"847261"}, "")
        self.owner = self.login(self.core, "OWNER-820", "847261")
        self.core.handle("POST", "/api/users", {"id":"CASH-820","name":"Synthetic cashier","role":"Cashier","pin":"187462"}, self.owner)
        self.core.handle("POST", "/api/users", {"id":"MGR-820","name":"Synthetic manager","role":"Manager","pin":"647281"}, self.owner)
        self.cash = self.login(self.core, "CASH-820", "187462")
        self.manager = self.login(self.core, "MGR-820", "647281")
        self.catalog = self.core.handle("POST", "/api/catalog/import", (ROOT / "test" / "Restaurant_V8.xlsx").read_bytes(), self.owner)[0]
        self.core.handle("POST", "/api/settings", {"enabled_methods":["Cash","EVC Plus"]}, self.owner)

    @staticmethod
    def login(core, uid, pin):
        return "bs_session=" + core.handle("POST", "/api/login", {"id":uid,"pin":pin}, "")[1]

    def request(self, core, verb, path, payload=None, cookie=""):
        return core.handle(verb, path, payload, cookie)[0]

    def sale_payload(self, idem=None, qty=2):
        return {"idem":idem or str(uuid.uuid4()),"kind":"DINE_IN","shift":"SYNTHETIC-820",
                "status":"PLACED","catalog_hash":self.catalog["catalog_hash"],
                "lines":[{"sku":"MANGO-JUICE","qty":qty}]}

    def test_lost_order_response_restart_recovery_and_payload_conflict(self):
        payload=self.sale_payload()
        saved=self.request(self.core,"POST","/api/orders",payload,self.cash)
        # Drop the response at the client boundary, then simulate a server restart.
        reopened=Core(self.path,"test",dt.date(2026,11,27))
        owner=self.login(reopened,"OWNER-820","847261")
        cash=self.login(reopened,"CASH-820","187462")
        op=self.request(reopened,"GET","/api/operations/"+payload["idem"],cookie=cash)
        self.assertTrue(op["found"])
        self.assertEqual(op["state"],"PAYMENT_PENDING")
        replay=self.request(reopened,"POST","/api/orders",payload,cash)
        self.assertEqual(replay["id"],saved["id"])
        self.assertEqual(len(self.request(reopened,"GET","/api/orders",cookie=owner)["orders"]),1)
        conflict=self.sale_payload(payload["idem"],qty=3)
        with self.assertRaises(Problem) as err:
            self.request(reopened,"POST","/api/orders",conflict,cash)
        self.assertEqual(err.exception.status,409)

    def test_lost_payment_response_is_recovered_once_after_restart(self):
        order=self.request(self.core,"POST","/api/orders",self.sale_payload(),self.cash)
        key=str(uuid.uuid4())
        pay={"idem":key,"method":"Cash","amount_cents":100,"payer":"","reference":"","evidence":""}
        recorded=self.request(self.core,"POST",f"/api/orders/{order['id']}/payments",pay,self.cash)
        reopened=Core(self.path,"test",dt.date(2026,11,27))
        cash=self.login(reopened,"CASH-820","187462")
        manager=self.login(reopened,"MGR-820","647281")
        op=self.request(reopened,"GET","/api/operations/"+order["idem"],cookie=cash)
        self.assertEqual(op["state"],"PAYMENT_REQUIRES_VERIFICATION")
        retry=self.request(reopened,"POST",f"/api/orders/{order['id']}/payments",pay,cash)
        self.assertEqual([x["id"] for x in retry["payments"]],[recorded["payments"][0]["id"]])
        with self.assertRaises(Problem) as err:
            self.request(reopened,"POST",f"/api/orders/{order['id']}/payments",dict(pay,amount_cents=200),cash)
        self.assertEqual(err.exception.status,409)
        with self.assertRaises(Problem) as err:
            self.request(reopened,"POST",f"/api/payments/{recorded['payments'][0]['id']}/verify",{"decision":"VERIFIED"},cash)
        self.assertEqual(err.exception.status,403)
        approved=self.request(reopened,"POST",f"/api/payments/{recorded['payments'][0]['id']}/verify",{"decision":"VERIFIED"},manager)
        self.assertEqual(approved["payments"][0]["verified_by"],"MGR-820")
        # A second, explicit payment attempt has a different UUID and leaves the partial payment model intact.
        second={"idem":str(uuid.uuid4()),"method":"Cash","amount_cents":500,"payer":"","reference":"","evidence":""}
        self.request(reopened,"POST",f"/api/orders/{order['id']}/payments",second,cash)
        latest=self.request(reopened,"GET","/api/operations/"+order["idem"],cookie=manager)
        self.assertEqual(latest["state"],"PAYMENT_REQUIRES_VERIFICATION")

    def test_concurrent_same_order_and_payment_keys_are_single_records(self):
        payload=self.sale_payload()
        with ThreadPoolExecutor(max_workers=4) as pool:
            orders=list(pool.map(lambda _:self.request(self.core,"POST","/api/orders",payload,self.cash),range(4)))
        self.assertEqual(len({o["id"] for o in orders}),1)
        order=orders[0]
        pay={"idem":str(uuid.uuid4()),"method":"Cash","amount_cents":100,"payer":"","reference":"","evidence":""}
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda _:self.request(self.core,"POST",f"/api/orders/{order['id']}/payments",pay,self.cash),range(4)))
        self.assertEqual({r["payments"][0]["id"] for r in results},{results[0]["payments"][0]["id"]})
        with self.core.db() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM orders").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT count(*) FROM payments").fetchone()[0],1)
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0],"ok")
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(),[])
            rows=db.execute("SELECT seq,time,actor,action,target,payload_hash,previous,hash FROM audit ORDER BY seq").fetchall()
        prior=""
        for row in rows:
            item=dict(row);self.assertEqual(item["previous"],prior)
            actual=item.pop("hash");self.assertEqual(actual,digest(canonical(item).encode()));prior=actual

    def test_recovery_never_authenticates_another_role_or_changes_mode(self):
        p=self.sale_payload();self.request(self.core,"POST","/api/orders",p,self.cash)
        self.assertEqual(self.request(self.core,"GET","/api/operations/"+p["idem"],cookie=self.cash)["state"],"PAYMENT_PENDING")
        with self.assertRaises(Problem) as err:
            self.request(self.core,"GET","/api/operations/"+p["idem"],cookie="")
        self.assertEqual(err.exception.status,401)
        self.assertEqual(self.core.mode,"test")


if __name__ == "__main__":
    unittest.main(verbosity=2)
