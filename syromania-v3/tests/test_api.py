"""Integration suite for the real local HTTP service, no external traffic/credentials.

From the project directory: python3 -m unittest discover -s tests -p test_api.py -v
Each test receives a new database and demo session. Prices are integer kopecks.
"""
import concurrent.futures
import hashlib
import hmac
import secrets
import http.cookiejar
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[1]
PENZA = dict(name="Тестовый покупатель", phone="+79990000001", city="Пенза",
             method="delivery", address="Тестовая улица, 10", point="", comment="Локальный тест")
MOSCOW = {**PENZA, "city": "Москва"}
PICKUP = {**PENZA, "method": "pickup", "point": "Центр", "address": ""}
NO_PROXY = urllib.request.ProxyHandler({})


class LocalServer:
    def __init__(self, mode='demo', settings=None):
        self.mode = mode
        self.settings = settings or {}
        self.temp = tempfile.TemporaryDirectory()
        self.process = None
        self.log = pathlib.Path(self.temp.name) / "server.log"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.base = f"http://127.0.0.1:{self.port}"

    def start(self):
        # Don't inherit Telegram/hosting variables from the operator's shell.
        env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "LC_ALL", "SYSTEMROOT", "TMPDIR") if k in os.environ}
        env.update(HOST="127.0.0.1", PORT=str(self.port), APP_MODE=self.mode,
                   DATA_DIR=self.temp.name, PYTHONDONTWRITEBYTECODE="1", NOTIFY_ENABLED="0")
        env.update(self.settings)
        with self.log.open("ab") as log:
            self.process = subprocess.Popen([sys.executable, "server.py"], cwd=ROOT, env=env,
                                            stdout=log, stderr=subprocess.STDOUT)
        opener = urllib.request.build_opener(NO_PROXY)
        for _ in range(120):
            if self.process.poll() is not None:
                raise RuntimeError(f"Local server stopped: {self.log.read_text()[-2500:]}")
            try:
                with opener.open(self.base + "/api/config", timeout=.4) as response:
                    if response.status == 200:
                        return
            except OSError:
                pass
            time.sleep(.05)
        raise RuntimeError(f"Local server didn't start: {self.log.read_text()[-2500:]}")

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        self.process = None

    def close(self):
        self.stop()
        self.temp.cleanup()


class Client:
    def __init__(self, base):
        self.base = base
        self.origin = base
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(NO_PROXY, urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf = ""

    def call(self, method, path, body=None, *, csrf=True):
        headers = {"Accept":"application/json", "Origin": self.origin}
        if csrf and self.csrf:
            headers["X-CSRF-Token"] = self.csrf
        data = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base+path, data=data, method=method, headers=headers)
        try:
            resp = self.opener.open(req, timeout=5)
        except urllib.error.HTTPError as error:
            resp = error
        with resp:
            raw = resp.read()
            result = json.loads(raw.decode("utf-8")) if raw else {}
            return resp.status, result

    def ok(self, method, path, body=None, **kw):
        status, data = self.call(method, path, body, **kw)
        if not (200 <= status < 300):
            raise AssertionError(f"{method} {path}: expected success, got {status}: {data}")
        return data

    def login(self, role):
        reply = self.ok("POST", "/api/session", {"demoRole": role})
        self.csrf = reply["csrf"]
        assert self.csrf and bool(reply["user"]["isOperator"]) == (role=="operator")
        assert any(c.has_nonstandard_attr("HttpOnly") for c in self.jar), "session must be HttpOnly"
        return self

    def create(self, lines, contact=PENZA, request_id=None):
        return self.ok("POST","/api/orders",{
            "lines":lines, "contact":contact, "requestId":request_id or str(uuid.uuid4())
        })["order"]

    def action(self, order, action, **args):
        return self.ok("POST",f'/api/orders/{order["id"]}/action', {
            "version":order["version"], "action":action, **args
        })["order"]


class StoreIntegration(unittest.TestCase):
    def setUp(self):
        self.s = LocalServer()
        self.addCleanup(self.s.close)
        self.s.start()
        self.user = Client(self.s.base).login("customer")
        self.operator = Client(self.s.base).login("operator")
        self.catalog = self.user.ok("GET","/api/catalog")["products"]
        self.mozz = next(p for p in self.catalog if p["id"]=="mozzarella")
        self.option = next(o for o in self.mozz["options"] if o["grams"] == 200)

    def lines(self, qty=3):
        return [{"id":self.mozz["id"], "option":self.option["label"], "flavor":"", "qty":qty}]

    def quote(self, lines, contact=PENZA):
        return self.user.ok("POST","/api/quote",{"lines":lines,"contact":contact})["quote"]

    def denied(self, client, method, path, body, codes=(400,401,403,404,409,422), **kw):
        status, data = client.call(method,path,body,**kw)
        self.assertIn(status,codes,(status,data))

    def test_entire_catalog_has_supported_options(self):
        self.assertEqual(len(self.catalog),70)
        self.assertEqual(len({p["id"] for p in self.catalog}),70)
        count = 0
        for p in self.catalog:
            self.assertTrue(p["name"])
            self.assertTrue(p["options"],p["id"])
            for opt in p["options"]:
                self.assertIsInstance(opt["unitKopecks"],int)
                self.assertGreater(opt["unitKopecks"],0,p["id"])
            count += len(p["options"])
        self.assertGreater(count,70)
        self.assertEqual(self.user.ok("GET","/api/config")["mode"],"demo")

    def test_every_product_is_orderable_in_its_first_supported_configuration(self):
        for p in self.catalog:
            with self.subTest(p=p["id"]):
                opt = p["options"][0]
                line = {"id":p["id"],"option":opt["label"],"qty":1,
                        "flavor":(p["flavors"] or [""])[0]}
                quote = self.quote([line],PICKUP)
                self.assertEqual(0,quote["deliveryKopecks"])
                self.assertEqual(quote["totalKopecks"],quote["lines"][0]["totalKopecks"])
                self.assertGreater(quote["totalKopecks"],0)

    def test_all_catalog_options_match_declared_prices_and_weight_discounts(self):
        # Exhaust the price matrix, not just one item in each group.
        count = 0
        cheese = {"brined", "soft", "hard", "rolls"}
        for p in self.catalog:
            for opt in p["options"]:
                with self.subTest(p=p["id"], option=opt["label"]):
                    line={"id":p["id"],"option":opt["label"],"qty":1,
                          "flavor":(p["flavors"] or [""])[0]}
                    q=self.quote([line],PICKUP)
                    grams=opt["grams"] or 0
                    pct=next((rate for lower,rate in [(1000,15),(700,10),(500,5)] if grams>=lower),0) if p["group"] in cheese else 0
                    expected=(opt["unitKopecks"]*(100-pct)+50)//100
                    self.assertEqual(q["subtotalKopecks"],expected)
                    self.assertEqual(q["totalKopecks"],expected)
                    self.assertEqual(q["lines"][0]["discountPct"],pct)
                    count+=1
        self.assertGreater(count,400)

    def test_discount_pools_only_the_same_cheese(self):
        # Two different packs of one cheese earn the combined weight discount.
        p=next(p for p in self.catalog if p["group"] in ("brined","soft","hard","rolls")
               and {200,300}.issubset({o["grams"] for o in p["options"]}))
        packs=[next(o for o in p["options"] if o["grams"]==g) for g in (200,300)]
        same=[{"id":p["id"],"option":o["label"],"flavor":(p["flavors"] or [""])[0],"qty":1} for o in packs]
        q=self.quote(same,PICKUP)
        self.assertEqual([row["discountPct"] for row in q["lines"]],[5,5])
        p2=next(p2 for p2 in self.catalog if p2["id"]!=p["id"] and p2["group"] in ("brined","soft","hard","rolls")
                and any(o["grams"]==200 for o in p2["options"]))
        different=[same[1], {"id":p2["id"],"option":next(o["label"] for o in p2["options"] if o["grams"]==200),
                             "flavor":(p2["flavors"] or [""])[0],"qty":1}]
        self.assertEqual([row["discountPct"] for row in self.quote(different,PICKUP)["lines"]],[0,0])

    def test_rounding_discount_and_delivery_thresholds(self):
        # 200 g costs 400 RUB. Cheese discounts are per SKU, not per basket.
        expected = [(1,40000,0,30000),(2,80000,0,30000),
                    (3,114000,5,20000),(4,144000,10,20000),
                    (5,170000,15,20000),(6,204000,15,0)]
        for qty,sub,pct,shipping in expected:
            with self.subTest(qty=qty):
                q=self.quote(self.lines(qty))
                self.assertEqual((q["subtotalKopecks"],q["lines"][0]["discountPct"],q["deliveryKopecks"],q["totalKopecks"]),
                                 (sub,pct,shipping,sub+shipping))
        self.assertIsNone(self.quote(self.lines(),MOSCOW)["deliveryKopecks"])
        self.assertEqual(self.quote(self.lines(),PICKUP)["totalKopecks"],114000)

    def test_penza_shipping_is_inclusive_at_1000_and_2000(self):
        p=next(p for p in self.catalog if p["id"]=="milk-topped")
        opt=next(o for o in p["options"] if o["unitKopecks"]==25000)
        for qty,delivery in [(3,30000),(4,20000),(7,20000),(8,0)]:
            q=self.quote([{"id":p["id"],"option":opt["label"],"qty":qty,"flavor":""}])
            self.assertEqual(q["subtotalKopecks"],qty*25000)
            self.assertEqual(q["deliveryKopecks"],delivery)

    def test_duplicate_submit_is_one_order_and_operator_sees_it(self):
        key=str(uuid.uuid4()); payload={"lines":self.lines(),"contact":PENZA,"requestId":key}
        order = self.user.create(self.lines(),request_id=key)
        replay = self.user.ok("POST","/api/orders",payload)["order"]
        self.assertEqual(order["id"], replay["id"])
        self.assertEqual([o["id"] for o in self.user.ok("GET","/api/orders")["orders"]],[order["id"]])
        self.assertIn(order["id"],[o["id"] for o in self.operator.ok("GET","/api/orders")["orders"]])
        self.assertEqual(order["status"],"new")

    def test_moscow_courier_requires_consent_for_fee(self):
        o=self.user.create(self.lines(),MOSCOW)
        self.assertIsNone(o["quote"]["deliveryKopecks"])
        o=self.operator.action(o,"confirm",actualGrams=[600],deliveryKopecks=27500)
        self.assertEqual(o["status"],"awaiting")
        self.assertEqual(o["quote"]["totalKopecks"],141500)
        self.denied(self.operator,"POST",f'/api/orders/{o["id"]}/action',
                    {"version":o["version"],"action":"dispatch"})
        o=self.user.action(o,"accept");self.assertEqual(o["status"],"confirmed")
        o=self.operator.action(o,"dispatch");self.assertEqual(o["status"],"dispatched")
        o=self.operator.action(o,"complete");self.assertEqual(o["status"],"done")
        self.assertGreaterEqual(len(o["history"]),5)

    def test_actual_weight_affects_discount_and_delivery(self):
        o=self.user.create(self.lines(3),PENZA)
        # 499 g is below the discount threshold and subtotal crosses below 1,000 RUB.
        # 998 + 300 = 1,298, below the original total 1,340 RUB.
        o=self.operator.action(o,"confirm",actualGrams=[499])
        self.assertEqual(o["quote"]["lines"][0]["discountPct"],0)
        self.assertEqual(o["quote"]["subtotalKopecks"],99800)
        self.assertEqual(o["quote"]["deliveryKopecks"],30000)
        self.assertEqual(o["quote"]["totalKopecks"],129800)
        self.assertEqual(o["status"],"confirmed")
        self.assertEqual(o["initialQuote"]["totalKopecks"],134000)

    def test_higher_weight_requires_customer_before_pickup(self):
        o=self.user.create(self.lines(1),PICKUP)
        o=self.operator.action(o,"confirm",actualGrams=[215])
        self.assertEqual(o["status"],"awaiting");self.assertEqual(o["quote"]["totalKopecks"],43000)
        self.denied(self.operator,"POST",f'/api/orders/{o["id"]}/action',
                    {"version":o["version"],"action":"ready"})
        o=self.user.action(o,"accept")
        o=self.operator.action(o,"ready"); self.assertEqual(o["status"],"ready")
        self.assertEqual(self.operator.action(o,"complete")["status"],"done")

    def test_edit_then_stale_write_does_not_replace_latest(self):
        o=self.user.create(self.lines(1));path=f'/api/orders/{o["id"]}'
        body={"version":o["version"],"lines":self.lines(2),"contact":PICKUP}
        updated=self.user.ok("PUT",path,body)["order"]
        self.assertGreater(updated["version"],o["version"])
        self.assertEqual(updated["quote"]["totalKopecks"],80000)
        self.denied(self.user,"PUT",path,{**body,"lines":self.lines(3)},(409,))
        self.assertEqual(self.user.ok("GET","/api/orders")["orders"][0]["lines"][0]["qty"],2)
        cancelled=self.user.action(updated,"cancel");self.assertEqual(cancelled["status"],"cancelled")

    def test_concurrent_edits_apply_only_one_version(self):
        o=self.user.create(self.lines(1));path=f'/api/orders/{o["id"]}'
        barrier=threading.Barrier(2)
        def edit(qty):
            barrier.wait(timeout=8)
            return self.user.call("PUT",path,{"version":o["version"],"lines":self.lines(qty),"contact":PICKUP})[0]
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            codes=list(pool.map(edit,[2,3]))
        self.assertEqual(len([s for s in codes if 200<=s<300]),1,codes)
        self.assertEqual(codes.count(409),1,codes)

    def test_incomplete_and_unknown_selections_dont_create_order(self):
        for lines,contact in [([],PENZA),(self.lines(0),PENZA),(self.lines(-1),PENZA),
            ([{**self.lines()[0],"option":"несуществующая фасовка"}],PENZA),
            (self.lines(),{**PENZA,"phone":""}),(self.lines(),{**PENZA,"address":""}),
            (self.lines(),{**PICKUP,"point":"несуществующая точка"})]:
            self.denied(self.user,"POST","/api/orders",{"lines":lines,"contact":contact,"requestId":str(uuid.uuid4())})
        self.assertEqual(self.user.ok("GET","/api/orders")["orders"],[])

    def test_order_scoping_and_role_gate(self):
        o=self.user.create(self.lines())
        other=Client(self.s.base).login("customer")
        self.assertNotIn(o["id"],[item["id"] for item in other.ok("GET","/api/orders")["orders"]])
        path=f'/api/orders/{o["id"]}/action'
        self.denied(other,"POST",path,{"version":o["version"],"action":"cancel"})
        self.denied(self.user,"POST",path,{"version":o["version"],"action":"confirm","actualGrams":[600]})
        self.denied(self.user,"POST",path,{"version":o["version"],"action":"cancel"},csrf=False)
        self.assertEqual(self.user.ok("GET","/api/orders")["orders"][0]["status"],"new")

    def test_durable_order_survives_process_restart(self):
        o=self.user.create(self.lines());self.s.stop();self.s.start()
        u=Client(self.s.base).login("operator")
        after=next(x for x in u.ok("GET","/api/orders")["orders"] if x["id"]==o["id"])
        self.assertEqual(after["version"],o["version"])
        self.assertEqual(after["quote"],o["quote"])
        self.assertEqual(after["contact"]["city"],"Пенза")


class TelegramModeIntegration(unittest.TestCase):
    def setUp(self):
        # Ephemeral test fixture, never a live Telegram token.
        self.key = "1000:"+secrets.token_urlsafe(27)
        self.s = LocalServer("telegram", {"STOREFRONT_BOT_TOKEN":self.key, "OPERATOR_IDS":"1042"})
        self.addCleanup(self.s.close)
        self.s.start()

    def init_data(self, user_id):
        # Fixture follows Telegram WebApp's documented initData signing contract.
        fields = {"user":json.dumps({"id":user_id,"first_name":"Тест"},separators=(",",":"),ensure_ascii=False),
                  "auth_date":str(int(time.time())),"query_id":"local-fixture"}
        canonical="\n".join(f"{key}={value}" for key,value in sorted(fields.items()))
        secret=hmac.digest(b"WebAppData",self.key.encode(),"sha256")
        fields["hash"]=hmac.new(secret, canonical.encode(), hashlib.sha256).hexdigest()
        return urllib.parse.urlencode(fields)

    def test_ephemeral_telegram_initdata_selects_server_role(self):
        for uid,is_operator in [(1031,False),(1042,True)]:
            c=Client(self.s.base)
            c.origin=self.s.base.replace("http://","https://",1)  # upstream sees a TLS-terminated request
            result=c.ok("POST","/api/session",{"initData":self.init_data(uid)})
            self.assertEqual(result["user"]["isOperator"],is_operator)
            self.assertTrue(result["csrf"])
            self.assertTrue(any(cookie.secure and cookie.has_nonstandard_attr("HttpOnly") for cookie in c.jar))

    def test_demo_operator_button_unavailable_in_telegram_mode(self):
        c=Client(self.s.base)
        c.origin=self.s.base.replace("http://","https://",1)
        self.assertEqual(c.ok("GET","/api/config")["mode"],"telegram")
        status,_=c.call("POST","/api/session",{"demoRole":"operator"})
        self.assertIn(status,(400,401,403,422))

class NotificationBoundary(unittest.TestCase):
    def test_operator_and_customer_notifications_use_distinct_routes(self):
        # Exercise the durable outbox and actual Telegram request constructor;
        # replace urllib's transport before deliver() is invoked. No remote call.
        import importlib.util
        import io
        from contextlib import closing
        from unittest.mock import patch
        class EndOfQueue(BaseException):
            pass
        fixtures = []
        def fake_send(request, timeout):
            fixtures.append((request.full_url,json.loads(request.data)))
            return io.BytesIO(b'{"ok":true,"result":{}}')
        with tempfile.TemporaryDirectory() as d:
            customer_key=secrets.token_urlsafe(24)
            operator_key=secrets.token_urlsafe(24)
            env={"APP_MODE":"telegram","DATA_DIR":d,"NOTIFY_ENABLED":"1","OPERATOR_IDS":"1042",
                 "STOREFRONT_BOT_TOKEN":customer_key,"ORDER_BOT_TOKEN":operator_key,"ADMIN_CHAT_ID":"-100123400"}
            old_mask=os.umask(0o077)
            sys.path.insert(0,str(ROOT))
            try:
                with patch.dict(os.environ,env,clear=True):
                    spec=importlib.util.spec_from_file_location("syromania_event_fixture",ROOT/"server.py")
                    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
                p=next(x for x in mod.CATALOG["products"] if x["id"]=="mozzarella")
                order=mod.new_order("1031",{"lines":[{"id":p["id"],"option":p["options"][0]["label"],"qty":3,"flavor":""}],"contact":MOSCOW})
                with closing(mod.conn()) as db:
                    with mod.tx(db): mod.notice(db,order,"new")
                with patch.object(mod.urllib.request,"urlopen",side_effect=fake_send),patch.object(mod.time,"sleep",side_effect=EndOfQueue):
                    with self.assertRaises(EndOfQueue): mod.deliver()
                self.assertEqual(len(fixtures),2)
                for url,payload in fixtures:
                    chat=str(payload["chat_id"])
                    if chat=="1031": self.assertTrue(url.endswith("/bot"+customer_key+"/sendMessage"))
                    elif chat=="-100123400": self.assertTrue(url.endswith("/bot"+operator_key+"/sendMessage"))
                    else: self.fail("Unexpected fixture chat")
                    self.assertIn(order["id"][-8:].upper(),payload["text"])
                    self.assertNotIn(MOSCOW["phone"],payload["text"])
                    self.assertNotIn(MOSCOW["address"],payload["text"])
                self.assertEqual({str(p["chat_id"]) for _,p in fixtures},{"1031","-100123400"})
                with closing(mod.conn()) as db:
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM outbox WHERE delivered=1").fetchone()[0],2)
            finally:
                sys.path.remove(str(ROOT));os.umask(old_mask)

if __name__=="__main__":
    unittest.main(verbosity=2)
