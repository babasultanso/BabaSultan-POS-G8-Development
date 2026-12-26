"""G7 local POS ledger. SQLite is private; workbook writes are review copies only."""
import datetime as dt
import hashlib
import hmac
import io
import json
import os
import posixpath
import secrets
import sqlite3
import threading
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from contextlib import closing, contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path


METHODS = {'EVC Plus', 'eDahab', 'Jeeb', 'ZAAD', 'SAHAL', 'WaafiPay',
           'Bank Transfer', 'Visa', 'Mastercard', 'Cash', 'COD', 'Credit'}
ROLES = {'Owner', 'Manager', 'Accountant', 'Cashier', 'Employee'}
SCHEMA = 1
MOGADISHU = dt.timezone(dt.timedelta(hours=3))


class Problem(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message
        super().__init__(message)


def canonical(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def clock():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def money(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise Problem(400, 'Invalid amount in cents')
    if not (0 < value <= 100_000_000) or int(value) != value:
        raise Problem(400, 'Invalid amount in cents')
    return int(value)


def pin_hash(pin, salt):
    return hashlib.scrypt(pin.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


def valid_pin(pin):
    if not isinstance(pin, str) or not pin.isdigit() or not 6 <= len(pin) <= 12:
        raise Problem(400, 'PIN must be 6 to 12 digits')


XL = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


def read_catalog_sheets(raw, required):
    """Use Python's standard library to read only the approved V8 source fields."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if sum(i.file_size for i in z.infolist()) > 150_000_000 or z.testzip() is not None:
            raise Problem(409, 'Damaged or oversized workbook')
        workbook = ET.fromstring(z.read('xl/workbook.xml'))
        protection = workbook.find(XL + 'workbookProtection')
        if protection is None or protection.get('lockStructure') not in ('1','true'):
            raise Problem(409, 'Workbook structure is unprotected')
        rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        targets = {r.get('Id'):r.get('Target') for r in rels}
        strings = []
        if 'xl/sharedStrings.xml' in z.namelist():
            ss = ET.fromstring(z.read('xl/sharedStrings.xml'))
            strings = [''.join(t.text or '' for t in si.iter(XL+'t')) for si in ss.findall(XL+'si')]
        sheets = {}
        for sheet in workbook.find(XL+'sheets'):
            name = sheet.get('name')
            if name not in required:
                continue
            target = targets.get(sheet.get(REL+'id'))
            if not target:
                raise Problem(409,'Missing sheet relationship')
            path = target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/'+target)
            root = ET.fromstring(z.read(path))
            guard = root.find(XL+'sheetProtection')
            if guard is None or guard.get('sheet') not in ('1','true'):
                raise Problem(409, 'Unprotected catalog sheet: '+name)
            rows = []
            data = root.find(XL+'sheetData')
            for element in data.findall(XL+'row'):
                row_number = int(element.get('r','0'))
                if row_number < 5:
                    continue
                # Keep the source row number at index 20. Existing V8 field
                # indexes A:M remain unchanged; O:Q are needed for SaleLines.
                vals = [None]*21
                for cell in element.findall(XL+'c'):
                    col = ''.join(ch for ch in cell.get('r','') if ch.isalpha())
                    if not col or any(not ('A' <= ch <= 'Z') for ch in col):
                        continue
                    col_index = 0
                    for ch in col:
                        col_index = col_index * 26 + ord(ch) - 64
                    col_index -= 1
                    if col_index >= 20:
                        continue
                    val = cell.find(XL+'v')
                    text = val.text if val is not None else None
                    if cell.get('t') == 'inlineStr':
                        inline = cell.find(XL+'is')
                        text = ''.join(t.text or '' for t in inline.iter(XL+'t')) if inline is not None else ''
                    elif cell.get('t') == 's':
                        text = strings[int(text)] if text is not None else None
                    elif cell.get('t') not in ('str','e') and text is not None:
                        try:
                            number = float(text)
                            text = int(number) if number.is_integer() else number
                        except ValueError:
                            pass
                    vals[col_index] = text
                vals[20] = row_number
                if vals[0] or (name=='RecipeVersions' and vals[1]):
                    rows.append(vals)
            sheets[name] = rows
        if not required.issubset(sheets):
            raise Problem(409, 'Required catalog sheets missing')
        return sheets


def excel_day(value):
    if not isinstance(value, (int, float)) or value < 1:
        return None
    try:
        return dt.date(1899,12,30)+dt.timedelta(days=int(value))
    except OverflowError:
        return None


def decimal_value(value, label, *, positive=False, nonnegative=False):
    try:
        out = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise Problem(409, f'Invalid numeric value: {label}')
    if not out.is_finite() or (positive and out <= 0) or (nonnegative and out < 0):
        raise Problem(409, f'Invalid numeric value: {label}')
    return out


def decimal_text(value):
    return format(value.normalize(), 'f') if value else '0'


def row_date(value, label, *, required=True):
    parsed = excel_day(value)
    if not parsed and required:
        raise Problem(409, f'Invalid or missing date: {label}')
    return parsed.isoformat() if parsed else None


def source_issue_fingerprint(issue):
    fields = {k: issue[k] for k in ('issue_date', 'issue_type', 'source_ref',
                                     'lot_id', 'ingredient', 'qty', 'unit_cost')}
    return digest(canonical(fields).encode())


def catalog_from_v8(raw, business_date=None):
    """Read protected V8 data and construct a dated, lot-level stock snapshot."""
    if len(raw) > 12_000_000:
        raise Problem(413, 'Workbook too large')
    try:
        required = {'Products', 'Ingredients', 'Recipes', 'RecipeVersions', 'OpeningLots',
                    'Receiving', 'Bills', 'LotIssues', 'PrepUsage', 'FEFO_Review',
                    'SaleLines', 'Settings', 'CloseArchive'}
        w = read_catalog_sheets(raw, required)
        today = business_date or dt.datetime.now(MOGADISHU).date()
        settings = {str(r[0]):r[1] for r in w['Settings'] if r[0]}
        def setting(label):
            return next((v for k,v in settings.items() if label in k),None)
        start,end = excel_day(setting('Start')),excel_day(setting('End'))
        if setting('Currency') != 'USD' or not start or not end or end < start:
            raise Problem(409,'Approved USD currency and financial period required')
        closed = {excel_day(r[0]).isoformat() for r in w['CloseArchive'] if excel_day(r[0]) and r[7]}
        ingredients = {r[0]: r for r in w['Ingredients']
                       if r[0] and r[7] == 'نشط'}
        versions = defaultdict(list)
        for r in w['RecipeVersions']:
            if r[1] and r[2] and r[3] and r[6] == 'معتمد' and r[7] and r[8]:
                versions[(r[1], str(r[2]))].append({'ingredient': r[3], 'qty': r[4], 'unit': r[5]})
        current_recipes = defaultdict(list)
        for r in w['Recipes']:
            if r[0] and r[1] and r[2]:
                current_recipes[str(r[0])].append((str(r[1]),r[2]))
        lots = {}
        opening_by_ingredient = defaultdict(Decimal)
        for r in w['OpeningLots']:
            if not r[0] or r[6] != 'معتمد':
                continue
            lot_id, ingredient = str(r[0]), str(r[1] or '')
            if lot_id in lots or ingredient not in ingredients or (r[7] not in (None, '')):
                raise Problem(409, f'Invalid or duplicate approved opening lot: {lot_id}')
            qty = decimal_value(r[2], lot_id + ' opening qty', positive=True)
            unit_cost = decimal_value(r[3], lot_id + ' opening unit cost', nonnegative=True)
            received = row_date(r[4], lot_id + ' opening date')
            expiry = row_date(r[5], lot_id + ' expiry', required=False)
            if expiry and expiry < received:
                raise Problem(409, f'Opening lot expires before its start date: {lot_id}')
            lots[lot_id] = {'lot_id': lot_id, 'source_kind': 'OpeningLots',
                            'ingredient': ingredient, 'lot_code': str(r[12] or lot_id),
                            'received_date': received, 'expiry_date': expiry,
                            'quantity': decimal_text(qty), 'unit_cost': decimal_text(unit_cost)}
            opening_by_ingredient[ingredient] += qty
        for ingredient, row in ingredients.items():
            opening = decimal_value(row[4] or 0, ingredient + ' opening balance', nonnegative=True)
            if opening_by_ingredient[ingredient] > opening:
                raise Problem(409, f'Approved opening lots exceed Ingredients opening balance: {ingredient}')

        bills = {}
        for r in w['Bills']:
            if r[0]:
                bill_id = str(r[0])
                if bill_id in bills:
                    raise Problem(409, f'Duplicate supplier bill: {bill_id}')
                bills[bill_id] = {'amount': decimal_value(r[3], bill_id + ' bill amount', positive=True),
                                  'approved': r[4] == 'معتمد'}
        received_by_bill = defaultdict(Decimal)
        for r in w['Receiving']:
            if not r[0] or r[7] != 'مستلم':
                continue
            receipt_id, invoice_id = str(r[0]), str(r[2] or '')
            ingredient = str(r[3] or '')
            if receipt_id in lots or ingredient not in ingredients or (r[9] not in (None, '')):
                raise Problem(409, f'Invalid or duplicate received lot: {receipt_id}')
            bill = bills.get(invoice_id)
            if not bill or not bill['approved']:
                raise Problem(409, f'Receipt does not reference one approved bill: {receipt_id}')
            qty = decimal_value(r[4], receipt_id + ' received qty', positive=True)
            unit_cost = decimal_value(r[5], receipt_id + ' unit cost', nonnegative=True)
            received = row_date(r[1], receipt_id + ' received date')
            expiry = row_date(r[11], receipt_id + ' expiry', required=False)
            if expiry and expiry < received:
                raise Problem(409, f'Received lot expires before receipt: {receipt_id}')
            amount = qty * unit_cost
            received_by_bill[invoice_id] += amount
            if received_by_bill[invoice_id] > bill['amount'] + Decimal('0.000001'):
                raise Problem(409, f'Receiving exceeds approved bill amount: {invoice_id}')
            lots[receipt_id] = {'lot_id': receipt_id, 'source_kind': 'Receiving',
                                'ingredient': ingredient, 'lot_code': str(r[10] or receipt_id),
                                'received_date': received, 'expiry_date': expiry,
                                'quantity': decimal_text(qty), 'unit_cost': decimal_text(unit_cost)}

        # Validate frozen prepared usage against the exact SaleLines row and recipe version.
        sale_lines = {}
        for r in w['SaleLines']:
            if r[0]:
                line_id = str(r[0])
                if line_id in sale_lines:
                    raise Problem(409, f'Duplicate SaleLine: {line_id}')
                sale_lines[line_id] = {'order_id': str(r[1] or ''), 'sku': str(r[2] or ''),
                                       'qty': decimal_value(r[3], line_id + ' units', positive=True),
                                       'status': str(r[5] or ''), 'recipe_version': str(r[14] or '')}
        recipe_lookup = {(str(r[1]), str(r[2]), str(r[3])): decimal_value(
                          r[4], f'{r[1]} {r[2]} {r[3]} recipe qty', positive=True)
                         for r in w['RecipeVersions'] if r[1] and r[2] and r[3] and r[6] == 'معتمد'}
        prep_usage = {}
        prep_expected_by_line = defaultdict(dict)
        for r in w['PrepUsage']:
            if not r[0]:
                continue
            prep_id, line_id, ingredient = str(r[0]), str(r[1] or ''), str(r[2] or '')
            if prep_id in prep_usage:
                raise Problem(409, f'Duplicate PrepUsage ID: {prep_id}')
            line = sale_lines.get(line_id)
            if not line or line['status'] not in ('تم التحضير', 'مباع', 'تالف بعد التحضير'):
                raise Problem(409, f'PrepUsage references an unprepared or missing SaleLine: {prep_id}')
            qty_per_unit = decimal_value(r[3], prep_id + ' qty per unit', positive=True)
            expected_per_unit = recipe_lookup.get((line['sku'], line['recipe_version'], ingredient))
            if expected_per_unit is None or expected_per_unit != qty_per_unit:
                raise Problem(409, f'PrepUsage does not match the frozen approved recipe: {prep_id}')
            prep_date = row_date(r[11], prep_id + ' preparation date')
            expected_qty = qty_per_unit * line['qty']
            prep_usage[prep_id] = {'prep_id': prep_id, 'line_id': line_id,
                                   'ingredient': ingredient, 'qty_per_unit': decimal_text(qty_per_unit),
                                   'expected_qty': decimal_text(expected_qty), 'prep_date': prep_date,
                                   'unit_cost': decimal_text(decimal_value(r[4], prep_id + ' frozen unit cost', nonnegative=True))}
            prep_expected_by_line[line_id][ingredient] = expected_qty
        for line_id, line in sale_lines.items():
            if line['status'] not in ('تم التحضير', 'مباع', 'تالف بعد التحضير'):
                continue
            expected = {ing: qty * line['qty'] for (sku, version, ing), qty in recipe_lookup.items()
                        if sku == line['sku'] and version == line['recipe_version']}
            if not expected or prep_expected_by_line.get(line_id) != expected:
                raise Problem(409, f'Prepared SaleLine has incomplete PrepUsage: {line_id}')

        review_by_row = {int(r[20]): r for r in w['FEFO_Review'] if r[20]}
        source_issues = {}
        issue_qty_by_prep = defaultdict(Decimal)
        issue_cost_by_prep = defaultdict(Decimal)
        reserved_by_lot = defaultdict(Decimal)
        for r in w['LotIssues']:
            if not r[0]:
                continue
            issue_id, issue_type = str(r[0]), str(r[2] or '')
            issue_date = row_date(r[1], issue_id + ' issue date')
            source_ref, lot_id = str(r[3] or ''), str(r[4] or '')
            qty = decimal_value(r[6], issue_id + ' issue qty', positive=True)
            unit_cost = decimal_value(r[7], issue_id + ' issue unit cost', nonnegative=True)
            lot = lots.get(lot_id)
            if not lot:
                raise Problem(409, f'LotIssue references an unknown lot: {issue_id}')
            if issue_date < lot['received_date'] or (lot['expiry_date'] and issue_date > lot['expiry_date']):
                raise Problem(409, f'LotIssue date is outside lot validity: {issue_id}')
            if unit_cost != Decimal(lot['unit_cost']):
                raise Problem(409, f'LotIssue unit cost differs from source lot: {issue_id}')
            ingredient = lot['ingredient']
            if r[5] not in (None, '', ingredient):
                raise Problem(409, f'LotIssue ingredient formula does not match the lot: {issue_id}')
            status = str(r[9] or 'معلق')
            if status not in ('معلق', 'معتمد', 'مرفوض'):
                raise Problem(409, f'Invalid LotIssue decision: {issue_id}')
            issue = {'issue_id': issue_id, 'issue_date': issue_date, 'issue_type': issue_type,
                     'source_ref': source_ref, 'lot_id': lot_id, 'ingredient': ingredient,
                     'qty': decimal_text(qty), 'unit_cost': decimal_text(unit_cost), 'status': status}
            if issue_id in source_issues:
                raise Problem(409, f'Duplicate LotIssue ID: {issue_id}')
            if issue_type == 'تحضير':
                prep = prep_usage.get(source_ref)
                if not prep or prep['ingredient'] != ingredient or prep['prep_date'] != issue_date:
                    raise Problem(409, f'Preparation issue does not match PrepUsage: {issue_id}')
                issue_row = int(r[20])
                review = review_by_row.get(issue_row)
                if not review or str(review[0] or '') != issue_id:
                    raise Problem(409, f'FEFO_Review must match LotIssues on the same row: {issue_id}')
                decision, reviewer, reason = str(review[6] or ''), str(review[7] or '').strip(), str(review[8] or '').strip()
                if status == 'معتمد':
                    if decision not in ('مطابق', 'استثناء معتمد') or not reviewer:
                        raise Problem(409, f'Approved preparation issue lacks a human FEFO decision: {issue_id}')
                    if decision == 'استثناء معتمد' and not reason:
                        raise Problem(409, f'FEFO exception requires a reason: {issue_id}')
                    if not lot['expiry_date'] and decision != 'استثناء معتمد':
                        raise Problem(409, f'No-expiry lot requires an approved FEFO exception: {issue_id}')
                issue['review_decision'] = decision
                issue['reviewer'] = reviewer
                issue['review_reason'] = reason
                issue_qty_by_prep[source_ref] += qty
                issue_cost_by_prep[source_ref] += qty * unit_cost
            # Pending issues reserve source stock too; they are not posted to Excel balances yet.
            # A rejected source row is not reserved unless it corresponds to a local POS issue
            # already recorded in SQLite (reconciled during import below).
            if status in ('معلق', 'معتمد'):
                reserved_by_lot[lot_id] += qty
            source_issues[issue_id] = issue

        for prep_id, prep in prep_usage.items():
            if issue_qty_by_prep[prep_id] != Decimal(prep['expected_qty']):
                raise Problem(409, f'LotIssues do not exactly cover prepared quantity: {prep_id}')
            expected_cost = Decimal(prep['expected_qty']) * Decimal(prep['unit_cost'])
            if issue_cost_by_prep[prep_id] != expected_cost:
                raise Problem(409, f'LotIssues cost does not reconcile to PrepUsage: {prep_id}')

        for lot_id, lot in lots.items():
            qty = Decimal(lot['quantity'])
            reserved = reserved_by_lot[lot_id]
            if reserved > qty:
                raise Problem(409, f'LotIssues exceed source lot quantity: {lot_id}')
            available = qty - reserved
            if lot['expiry_date'] and lot['expiry_date'] < today.isoformat():
                available = Decimal(0)
            lot['base_available'] = decimal_text(available)
        stock = defaultdict(Decimal)
        for lot in lots.values():
            stock[lot['ingredient']] += Decimal(lot['base_available'])
        products = []
        seen = set()
        for r in w['Products']:
            if not r[0] or r[6] != 'نشط':
                continue
            sku = str(r[0])
            recipe = sorted(versions.get((sku, str(r[7])), []), key=lambda x: x['ingredient'])
            if sku in seen or not r[1] or not r[2] or not isinstance(r[3], (int, float)) or r[3] <= 0:
                raise Problem(409, f'Invalid or duplicate active product: {sku}')
            price = Decimal(str(r[3])) * 100
            if price != int(price) or price > 100_000_000:
                raise Problem(409, f'Product price must be exact USD cents: {sku}')
            if not r[7] or not recipe or any(not isinstance(x['qty'], (int, float)) or
                   x['qty'] <= 0 or x['ingredient'] not in ingredients or
                   x['unit'] != ingredients[x['ingredient']][3] for x in recipe):
                raise Problem(409, f'No approved complete recipe for: {sku}')
            if sorted(current_recipes[sku]) != sorted((x['ingredient'],x['qty']) for x in recipe):
                raise Problem(409, f'Current recipe differs from approved version: {sku}')
            seen.add(sku)
            products.append({'sku': sku, 'name': str(r[1]), 'category': str(r[2]),
                             'price_cents': int(price), 'recipe_version': str(r[7]),
                             'recipe': recipe})
        products.sort(key=lambda x: x['sku'])
        if not products:
            raise Problem(409, 'No approved active products; clean source awaits owner data')
        return {'products': products, 'catalog_hash': digest(canonical(products).encode()),
                'source_sha256': digest(raw), 'stock': {k: decimal_text(v) for k,v in stock.items()},
                'lots': list(lots.values()), 'source_issues': source_issues,
                'period_start': start.isoformat(), 'period_end': end.isoformat(),
                'closed_dates': sorted(closed)}
    except (KeyError, ValueError, zipfile.BadZipFile, ET.ParseError, InvalidOperation) as e:
        raise Problem(409, 'Invalid or damaged workbook') from e


DDL = """
CREATE TABLE IF NOT EXISTS users (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL, salt TEXT NOT NULL,
 pin_hash TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS catalog (
 sku TEXT PRIMARY KEY, data TEXT NOT NULL, active INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
 id TEXT PRIMARY KEY, idem TEXT UNIQUE NOT NULL, request_hash TEXT NOT NULL,
 revision INTEGER NOT NULL, cashier TEXT NOT NULL, shift TEXT NOT NULL,
 kind TEXT NOT NULL, status TEXT NOT NULL, payment_state TEXT NOT NULL,
 sync_state TEXT NOT NULL, created TEXT NOT NULL, total_cents INTEGER NOT NULL,
 source_hash TEXT NOT NULL, catalog_hash TEXT NOT NULL, lines TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS payments (
 id TEXT PRIMARY KEY, idem TEXT UNIQUE NOT NULL, request_hash TEXT NOT NULL,
 order_id TEXT NOT NULL REFERENCES orders(id), method TEXT NOT NULL, amount_cents INTEGER NOT NULL,
 payer TEXT NOT NULL, reference TEXT NOT NULL, evidence TEXT NOT NULL,
 state TEXT NOT NULL, recorded_by TEXT NOT NULL, verified_by TEXT,
 created TEXT NOT NULL, verified_at TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS payment_ref ON payments(method, reference) WHERE reference <> '';
CREATE UNIQUE INDEX IF NOT EXISTS payment_no_ref ON payments(method, payer, amount_cents, evidence)
 WHERE reference = '' AND method NOT IN ('Cash','COD','Credit');
CREATE TABLE IF NOT EXISTS print_events (
 id TEXT PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders(id),
 kind TEXT NOT NULL, outcome TEXT NOT NULL, actor TEXT NOT NULL, created TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS print_events_order ON print_events(order_id,created);
CREATE TABLE IF NOT EXISTS returns (
 id TEXT PRIMARY KEY, idem TEXT UNIQUE NOT NULL, request_hash TEXT NOT NULL,
 order_id TEXT NOT NULL REFERENCES orders(id),
 amount_cents INTEGER NOT NULL, reason TEXT NOT NULL, actor TEXT NOT NULL, created TEXT NOT NULL,
 state TEXT NOT NULL DEFAULT 'REVIEW');
CREATE TABLE IF NOT EXISTS inventory_lots (
 lot_id TEXT PRIMARY KEY, ingredient TEXT NOT NULL, source_kind TEXT NOT NULL,
 lot_code TEXT NOT NULL, received_date TEXT NOT NULL, expiry_date TEXT,
 quantity TEXT NOT NULL, unit_cost TEXT NOT NULL, base_available TEXT NOT NULL,
 active INTEGER NOT NULL DEFAULT 1);
CREATE INDEX IF NOT EXISTS inventory_lots_by_ingredient
 ON inventory_lots(ingredient,active,expiry_date,received_date);
CREATE TABLE IF NOT EXISTS prep_usage (
 prep_id TEXT PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders(id),
 line_id TEXT NOT NULL, ingredient TEXT NOT NULL, qty_per_unit TEXT NOT NULL,
 prepared_units TEXT NOT NULL, consumed_qty TEXT NOT NULL, unit_cost TEXT NOT NULL,
 consumed_cost TEXT NOT NULL, prep_date TEXT NOT NULL, prepared_at TEXT NOT NULL,
 state TEXT NOT NULL DEFAULT 'PENDING_REVIEW', UNIQUE(line_id,ingredient));
CREATE TABLE IF NOT EXISTS lot_issues (
 issue_id TEXT PRIMARY KEY, prep_id TEXT NOT NULL REFERENCES prep_usage(prep_id),
 order_id TEXT NOT NULL REFERENCES orders(id), line_id TEXT NOT NULL,
 ingredient TEXT NOT NULL, lot_id TEXT NOT NULL, qty TEXT NOT NULL,
 unit_cost TEXT NOT NULL, amount TEXT NOT NULL, issue_date TEXT NOT NULL,
 sync_state TEXT NOT NULL DEFAULT 'LOCAL', created TEXT NOT NULL,
 UNIQUE(prep_id,lot_id));
CREATE TABLE IF NOT EXISTS audit (
 seq INTEGER PRIMARY KEY, time TEXT NOT NULL, actor TEXT NOT NULL,
 action TEXT NOT NULL, target TEXT NOT NULL, payload_hash TEXT NOT NULL,
 previous TEXT NOT NULL, hash TEXT NOT NULL);
"""


def restore_backup(path, target, mode):
    if target.exists() or target.with_name(target.name + '-wal').exists():
        raise Problem(409, 'Restore requires an empty separate runtime directory')
    with zipfile.ZipFile(path) as z:
        if set(z.namelist()) != {'manifest.json', 'g7.sqlite'}:
            raise Problem(409, 'Not a private G7 backup')
        meta = json.loads(z.read('manifest.json'))
        member = z.getinfo('g7.sqlite')
        if member.file_size > 80_000_000 or member.compress_size > 80_000_000:
            raise Problem(413, 'Backup exceeds safe size')
        data = z.read(member)
    if meta.get('mode') != mode or meta.get('schema') != SCHEMA or digest(data) != meta.get('sha256'):
        raise Problem(409, 'Backup mode, schema or SHA256 mismatch')
    target.parent.mkdir(parents=True, exist_ok=True)
    staged = target.with_suffix('.restore.tmp')
    try:
        staged.write_bytes(data)
        # sqlite3.Connection.__exit__ commits/rolls back but does not close the handle.
        # Wrap it in closing so restore never leaks a file handle (especially on Windows).
        with closing(sqlite3.connect(staged)) as conn:
            with conn:
                if conn.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                    raise Problem(409, 'Backup database integrity failed')
                count = conn.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='orders'").fetchone()[0]
                if not count:
                    raise Problem(409, 'Backup schema invalid')
        os.replace(staged, target)
    finally:
        staged.unlink(missing_ok=True)


class Core:
    def __init__(self, path, mode, business_date=None):
        self.path, self.mode = Path(path), mode
        self.business_date = business_date
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.path.parent.chmod(0o700)
        except OSError:
            pass
        self.sessions = {}
        self.backup_lock = threading.RLock()
        with self.db() as conn:
            conn.executescript(DDL)
            conn.execute("INSERT OR IGNORE INTO settings VALUES ('methods','[]')")

    @contextmanager
    def db(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('PRAGMA busy_timeout=10000')
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def audit(self, c, actor, action, target, payload):
        last = c.execute('SELECT seq,hash FROM audit ORDER BY seq DESC LIMIT 1').fetchone()
        seq, prev = (last['seq'] + 1, last['hash']) if last else (1, '')
        item = {'seq': seq, 'time': clock(), 'actor': actor, 'action': action,
                'target': target, 'payload_hash': digest(canonical(payload).encode()), 'previous': prev}
        item['hash'] = digest(canonical(item).encode())
        c.execute('INSERT INTO audit VALUES (?,?,?,?,?,?,?,?)',
                  tuple(item[k] for k in ('seq','time','actor','action','target','payload_hash','previous','hash')))

    def _actor(self, c, cookies):
        token = next((x.split('=', 1)[1] for x in cookies.split('; ') if x.startswith('bs_session=')), '')
        entry = self.sessions.get(token)
        if not entry or entry[1] < dt.datetime.now().timestamp():
            raise Problem(401, 'Sign in first')
        user = c.execute('SELECT id,name,role FROM users WHERE id=? AND active=1', (entry[0],)).fetchone()
        if not user:
            raise Problem(401, 'Session expired')
        return dict(user)

    @staticmethod
    def role(user, *roles):
        if user['role'] not in roles:
            raise Problem(403, 'Role not authorized')

    def login(self, c, p):
        user = c.execute('SELECT * FROM users WHERE id=? AND active=1', (str(p.get('id', '')).strip(),)).fetchone()
        pin = str(p.get('pin', ''))
        if not user or not (6 <= len(pin) <= 12 and pin.isdigit()) or not hmac.compare_digest(pin_hash(pin, user['salt']), user['pin_hash']):
            raise Problem(401, 'Invalid credentials')
        token = secrets.token_urlsafe(32)
        self.sessions[token] = (user['id'], dt.datetime.now().timestamp() + 28800)
        return {'id': user['id'], 'name': user['name'], 'role': user['role']}, token

    def order(self, c, p, actor):
        self.role(actor, 'Cashier', 'Manager', 'Owner')
        if not isinstance(p, dict) or not isinstance(p.get('lines'), list) or not 1 <= len(p['lines']) <= 100:
            raise Problem(400, 'Cart is empty')
        idem = str(p.get('idem', ''))
        if not 8 <= len(idem) <= 100:
            raise Problem(400, 'Missing unique request key')
        req = digest(canonical(p).encode())
        existing = c.execute('SELECT * FROM orders WHERE idem=?', (idem,)).fetchone()
        if existing:
            if existing['request_hash'] != req:
                raise Problem(409, 'Request key reused with different cart')
            return self.view_order(c, existing)
        cat_hash = self.setting(c, 'catalog_hash')
        if not cat_hash or p.get('catalog_hash') != cat_hash:
            raise Problem(409, 'Catalog changed; reload menu')
        day = (self.business_date or dt.datetime.now(MOGADISHU).date()).isoformat()
        if (day < self.setting(c, 'period_start') or day > self.setting(c, 'period_end') or
                day in json.loads(self.setting(c, 'closed_dates') or '[]')):
            raise Problem(409, 'Current business date is outside the approved open V8 period')
        kind, shift = p.get('kind'), str(p.get('shift', '')).strip()
        if kind not in ('DINE_IN', 'TAKEAWAY', 'DELIVERY') or not 1 <= len(shift) <= 48:
            raise Problem(400, 'Order type or cashier shift missing')
        if p.get('status') not in ('HELD', 'PLACED'):
            raise Problem(400, 'Invalid order state')
        lines, total, seen_skus = [], 0, set()
        for line in p['lines']:
            if not isinstance(line, dict):
                raise Problem(400, 'Invalid order line')
            sku, qty = line.get('sku'), line.get('qty')
            if not isinstance(sku, str) or sku in seen_skus:
                raise Problem(400, 'Invalid or repeated product')
            seen_skus.add(sku)
            if not isinstance(qty, int) or isinstance(qty, bool) or not 1 <= qty <= 500:
                raise Problem(400, 'Invalid quantity')
            row = c.execute('SELECT data FROM catalog WHERE sku=? AND active=1', (sku,)).fetchone()
            if not row:
                raise Problem(409, 'Inactive or unknown product')
            item = json.loads(row['data'])
            lines.append({'id': 'BSL-' + secrets.token_hex(10).upper(), 'sku': sku, 'name': item['name'],
                          'qty': qty, 'price_cents': item['price_cents'],
                          'recipe_version': item['recipe_version'], 'recipe': item['recipe']})
            total += qty * item['price_cents']
        if total > 100_000_000:
            raise Problem(400, 'Order exceeds local limit')
        oid = 'BSO-' + secrets.token_hex(12).upper()
        c.execute('INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                  (oid, idem, req, 1, actor['id'], shift, kind, p['status'], 'UNPAID', 'NEW',
                   clock(), total, self.setting(c, 'source_sha256'), cat_hash, canonical(lines)))
        self.audit(c, actor['id'], 'ORDER_CREATE', oid, {'total': total, 'status': p['status']})
        return self.view_order(c, c.execute('SELECT * FROM orders WHERE id=?', (oid,)).fetchone())

    def held_lines(self, c, row, proposed):
        """Revise an unsubmitted cart while preserving each existing line's price and recipe."""
        if row['catalog_hash'] != self.setting(c,'catalog_hash') or row['source_hash'] != self.setting(c,'source_sha256'):
            raise Problem(409,'Menu source changed; review the held cart before making a new order')
        if not isinstance(proposed,list) or not 1 <= len(proposed) <= 100:
            raise Problem(400,'Invalid held cart')
        originals = {x['sku']:x for x in json.loads(row['lines'])}
        lines,seen,total = [],set(),0
        for x in proposed:
            if not isinstance(x,dict):
                raise Problem(400,'Invalid held line')
            sku,qty=x.get('sku'),x.get('qty')
            if not isinstance(sku,str) or sku in seen or not isinstance(qty,int) or isinstance(qty,bool) or not 1<=qty<=500:
                raise Problem(400,'Invalid or repeated held line')
            seen.add(sku)
            if sku in originals:
                item=dict(originals[sku]);item['qty']=qty
            else:
                r=c.execute('SELECT data FROM catalog WHERE sku=? AND active=1',(sku,)).fetchone()
                if not r: raise Problem(409,'Inactive or unknown added product')
                product=json.loads(r['data'])
                item={'id':'BSL-'+secrets.token_hex(10).upper(),'sku':sku,'name':product['name'],
                      'qty':qty,'price_cents':product['price_cents'],
                      'recipe_version':product['recipe_version'],'recipe':product['recipe']}
            total+=item['qty']*item['price_cents']
            lines.append(item)
        if total>100_000_000: raise Problem(400,'Order exceeds local limit')
        return lines,total

    def setting(self, c, key):
        r = c.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        return r['value'] if r else ''

    def view_order(self, c, row):
        out = dict(row)
        out['lines'] = json.loads(out['lines'])
        out['payments'] = [dict(x) for x in c.execute('SELECT * FROM payments WHERE order_id=? ORDER BY created,id', (row['id'],))]
        out['returns'] = [dict(x) for x in c.execute('SELECT * FROM returns WHERE order_id=? ORDER BY created,id', (row['id'],))]
        prep = c.execute("SELECT time FROM audit WHERE action='ORDER_KITCHEN' AND target=? ORDER BY seq LIMIT 1",
                         (row['id'],)).fetchone()
        out['prepared_at'] = prep['time'] if prep else None
        verified = sum(x['amount_cents'] for x in out['payments'] if x['state'] == 'VERIFIED')
        out['verified_cents'] = verified
        out['remaining_cents'] = max(0, out['total_cents'] - verified)
        return out

    def operation_view(self, c, idem):
        """Return a cashier-safe recovery view indexed by the durable sale key."""
        row = c.execute('SELECT * FROM orders WHERE idem=?', (idem,)).fetchone()
        if not row:
            return {'found': False, 'idem': idem, 'state': 'NOT_FOUND',
                    'lifecycle': [], 'next_action': 'RETRY_SAME_KEY'}
        order = self.view_order(c, row)
        lifecycle = ['ORDER_CREATED']
        payments = order['payments']
        if not payments:
            lifecycle.append('PAYMENT_PENDING')
            state, action = 'PAYMENT_PENDING', 'RECORD_PAYMENT'
        else:
            lifecycle.append('PAYMENT_RECORDED')
            if any(x['state'] == 'RECORDED' for x in payments):
                lifecycle.append('PAYMENT_REQUIRES_VERIFICATION')
                state, action = 'PAYMENT_REQUIRES_VERIFICATION', 'WAIT_FOR_AUTHORIZED_VERIFICATION'
            elif order['remaining_cents'] == 0 and order['payment_state'] == 'VERIFIED':
                lifecycle.append('PAYMENT_APPROVED')
                state, action = 'PAYMENT_APPROVED', 'START_NEW_SALE'
            else:
                lifecycle.append('PAYMENT_PENDING')
                state, action = 'PAYMENT_PENDING', 'RECORD_REMAINING_PAYMENT'
        if order['status'] == 'CANCELLED':
            lifecycle.append('CANCELLED')
            state, action = 'CANCELLED', 'REVIEW_CANCELLATION'
        return {'found': True, 'idem': idem, 'state': state, 'lifecycle': lifecycle,
                'next_action': action, 'order': order}

    def import_inventory_catalog(self, c, cat):
        """Replace the source lot snapshot while preserving local physical-use reservations."""
        c.execute('UPDATE inventory_lots SET active=0')
        for lot in cat['lots']:
            existing = c.execute('SELECT * FROM inventory_lots WHERE lot_id=?', (lot['lot_id'],)).fetchone()
            if existing:
                immutable = ('ingredient', 'source_kind', 'lot_code', 'received_date',
                             'expiry_date', 'quantity', 'unit_cost')
                if any(existing[k] != lot[k] for k in immutable) and c.execute(
                        'SELECT 1 FROM lot_issues WHERE lot_id=? LIMIT 1', (lot['lot_id'],)).fetchone():
                    raise Problem(409, f'Source lot changed after local preparation: {lot["lot_id"]}')
            c.execute('''INSERT INTO inventory_lots
                (lot_id,ingredient,source_kind,lot_code,received_date,expiry_date,quantity,
                 unit_cost,base_available,active) VALUES (?,?,?,?,?,?,?,?,?,1)
                 ON CONFLICT(lot_id) DO UPDATE SET ingredient=excluded.ingredient,
                 source_kind=excluded.source_kind,lot_code=excluded.lot_code,
                 received_date=excluded.received_date,expiry_date=excluded.expiry_date,
                 quantity=excluded.quantity,unit_cost=excluded.unit_cost,
                 base_available=excluded.base_available,active=1''',
                tuple(lot[k] for k in ('lot_id','ingredient','source_kind','lot_code','received_date',
                                       'expiry_date','quantity','unit_cost','base_available')))
        source_issues = cat['source_issues']
        for row in c.execute('SELECT * FROM lot_issues').fetchall():
            source = source_issues.get(row['issue_id'])
            if not source:
                c.execute("UPDATE lot_issues SET sync_state='LOCAL' WHERE issue_id=?", (row['issue_id'],))
                continue
            local = {'issue_date': row['issue_date'], 'issue_type': 'تحضير',
                     'source_ref': row['prep_id'], 'lot_id': row['lot_id'],
                     'ingredient': row['ingredient'], 'qty': row['qty'], 'unit_cost': row['unit_cost']}
            if source_issue_fingerprint(local) != source_issue_fingerprint(source):
                raise Problem(409, f'Source LotIssue conflicts with local preparation record: {row["issue_id"]}')
            sync_state = {'معلق':'SOURCE_PENDING','معتمد':'SOURCE_APPROVED',
                          'مرفوض':'SOURCE_REJECTED'}[source['status']]
            c.execute('UPDATE lot_issues SET sync_state=? WHERE issue_id=?', (sync_state,row['issue_id']))
        c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES ('stock',?)",
                  (canonical(cat['stock']),))

    def _lot_available(self, c, lot):
        reserved = c.execute("""SELECT qty FROM lot_issues WHERE lot_id=?
                               AND sync_state IN ('LOCAL','SOURCE_REJECTED')""", (lot['lot_id'],)).fetchall()
        used = sum((Decimal(r['qty']) for r in reserved), Decimal(0))
        return Decimal(lot['base_available']) - used

    def prepare_order(self, c, row):
        """Allocate every recipe component FEFO-first in one SQLite transaction."""
        if c.execute('SELECT 1 FROM prep_usage WHERE order_id=? LIMIT 1', (row['id'],)).fetchone():
            raise Problem(409, 'Preparation stock reservation already exists; reconcile before retrying')
        day = (self.business_date or dt.datetime.now(MOGADISHU).date()).isoformat()
        available_lots = [dict(r) for r in c.execute('SELECT * FROM inventory_lots WHERE active=1')]
        if not available_lots:
            raise Problem(409, 'No verified lot-level stock imported; refresh V8 lots before preparation')
        staged_prep, staged_issues = [], []
        for line in json.loads(row['lines']):
            for component in line['recipe']:
                ingredient = component['ingredient']
                per_unit = Decimal(str(component['qty']))
                required = per_unit * Decimal(line['qty'])
                candidates = []
                for lot in available_lots:
                    if lot['ingredient'] != ingredient or lot['received_date'] > day:
                        continue
                    if lot['expiry_date'] and lot['expiry_date'] < day:
                        continue
                    balance = self._lot_available(c, lot)
                    # Account for allocations staged earlier in this same order.
                    balance -= sum((Decimal(x['qty']) for x in staged_issues if x['lot_id'] == lot['lot_id']), Decimal(0))
                    if balance > 0:
                        candidates.append((lot, balance))
                candidates.sort(key=lambda pair: (pair[0]['expiry_date'] is None,
                                                  pair[0]['expiry_date'] or '9999-12-31',
                                                  pair[0]['received_date'], pair[0]['lot_id']))
                remaining = required
                allocations = []
                for lot, balance in candidates:
                    if remaining <= 0:
                        break
                    take = min(remaining, balance)
                    allocations.append((lot, take))
                    remaining -= take
                if remaining > 0:
                    raise Problem(409, f'Insufficient FEFO lot stock for {ingredient}; short {decimal_text(remaining)}')
                prep_id = 'G7-PREP-' + secrets.token_hex(10).upper()
                issue_date = day
                costs = [(qty, Decimal(lot['unit_cost'])) for lot, qty in allocations]
                total_cost = sum((qty * cost for qty, cost in costs), Decimal(0))
                weighted_cost = total_cost / required
                staged_prep.append({'prep_id': prep_id, 'order_id': row['id'], 'line_id': line['id'],
                    'ingredient': ingredient, 'qty_per_unit': decimal_text(per_unit),
                    'prepared_units': str(line['qty']), 'consumed_qty': decimal_text(required),
                    'unit_cost': decimal_text(weighted_cost), 'consumed_cost': decimal_text(total_cost),
                    'prep_date': issue_date, 'prepared_at': clock(), 'state': 'PENDING_REVIEW'})
                for lot, qty in allocations:
                    issue_id = 'G7-ISS-' + secrets.token_hex(12).upper()
                    unit_cost = Decimal(lot['unit_cost'])
                    staged_issues.append({'issue_id': issue_id, 'prep_id': prep_id,
                        'order_id': row['id'], 'line_id': line['id'], 'ingredient': ingredient,
                        'lot_id': lot['lot_id'], 'qty': decimal_text(qty),
                        'unit_cost': decimal_text(unit_cost), 'amount': decimal_text(qty * unit_cost),
                        'issue_date': issue_date, 'sync_state': 'LOCAL', 'created': clock(),
                        'lot_code': lot['lot_code'], 'expiry_date': lot['expiry_date'],
                        'received_date': lot['received_date'], 'fefo_exception_required': lot['expiry_date'] is None})
        # All ingredients have adequate stock; only now write the complete reservation set.
        for item in staged_prep:
            c.execute('''INSERT INTO prep_usage
                (prep_id,order_id,line_id,ingredient,qty_per_unit,prepared_units,consumed_qty,
                 unit_cost,consumed_cost,prep_date,prepared_at,state)
                 VALUES (?,?,?,?,?,?,?,?,?,?,?,?)''',
                tuple(item[k] for k in ('prep_id','order_id','line_id','ingredient','qty_per_unit',
                    'prepared_units','consumed_qty','unit_cost','consumed_cost','prep_date','prepared_at','state')))
        for item in staged_issues:
            c.execute('''INSERT INTO lot_issues
                (issue_id,prep_id,order_id,line_id,ingredient,lot_id,qty,unit_cost,amount,
                 issue_date,sync_state,created) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)''',
                tuple(item[k] for k in ('issue_id','prep_id','order_id','line_id','ingredient','lot_id',
                    'qty','unit_cost','amount','issue_date','sync_state','created')))
        return staged_prep, staged_issues

    def set_payment_state(self, c, order_id):
        row = c.execute('SELECT total_cents FROM orders WHERE id=?', (order_id,)).fetchone()
        paid = c.execute("SELECT coalesce(sum(amount_cents),0) FROM payments WHERE order_id=? AND state='VERIFIED'", (order_id,)).fetchone()[0]
        state = 'VERIFIED' if paid >= row['total_cents'] else 'PARTIAL' if paid else 'UNPAID'
        c.execute('UPDATE orders SET payment_state=? WHERE id=?', (state, order_id))

    def pay(self, c, order_id, p, actor):
        self.role(actor, 'Cashier', 'Manager', 'Owner')
        row = c.execute('SELECT * FROM orders WHERE id=?', (order_id,)).fetchone()
        if not row or row['status'] in ('HELD', 'CANCELLED', 'CANCEL_REVIEW'):
            raise Problem(409, 'Order not payable')
        idem, req = str(p.get('idem', '')), digest(canonical(p).encode())
        if not 8 <= len(idem) <= 100:
            raise Problem(400, 'Payment request key missing')
        prior = c.execute('SELECT * FROM payments WHERE idem=?', (idem,)).fetchone()
        if prior:
            if prior['request_hash'] != req or prior['order_id'] != order_id:
                raise Problem(409, 'Payment request key conflict')
            return self.view_order(c, row)
        method = str(p.get('method', ''))
        if method not in json.loads(self.setting(c, 'methods')):
            raise Problem(409, 'Payment method disabled')
        amount = money(p.get('amount_cents'))
        remaining = self.view_order(c, row)['remaining_cents']
        pending = c.execute("SELECT coalesce(sum(amount_cents),0) FROM payments WHERE order_id=? AND state='RECORDED'", (order_id,)).fetchone()[0]
        if amount > remaining - pending:
            raise Problem(409, 'Payment exceeds unpaid balance')
        payer, ref, evidence = (str(p.get(k, '')).strip() for k in ('payer', 'reference', 'evidence'))
        if any(len(x) > 240 for x in (payer, ref, evidence)):
            raise Problem(400, 'Payment field too long')
        if method not in ('Cash','COD','Credit') and (not payer or not evidence):
            raise Problem(400, 'Payer and evidence are required for non-cash methods')
        if method in ('COD', 'Credit') and not payer:
            raise Problem(400, 'Payer required for deferred payment')
        payment_id = 'BSP-' + secrets.token_hex(12).upper()
        try:
            c.execute('INSERT INTO payments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                      (payment_id, idem, req, order_id, method, amount, payer, ref, evidence,
                       'RECORDED', actor['id'], None, clock(), None))
        except sqlite3.IntegrityError as e:
            raise Problem(409, 'Reference or no-reference evidence already used') from e
        self.audit(c, actor['id'], 'PAYMENT_RECORD', payment_id, {'order': order_id, 'amount': amount, 'method': method})
        return self.view_order(c, row)

    def snapshot(self, c):
        rows = [self.view_order(c, r) for r in c.execute("SELECT * FROM orders WHERE status<>'HELD' ORDER BY created,id")]
        tip = c.execute('SELECT time FROM audit ORDER BY seq DESC LIMIT 1').fetchone()
        prep_rows = [dict(r) for r in c.execute('SELECT * FROM prep_usage ORDER BY prep_date,prepared_at,prep_id')]
        issue_rows = []
        for r in c.execute('''SELECT li.*,il.lot_code,il.expiry_date,il.received_date
                              FROM lot_issues li LEFT JOIN inventory_lots il ON il.lot_id=li.lot_id
                              ORDER BY li.issue_date,li.order_id,li.prep_id,
                                       (il.expiry_date IS NULL),il.expiry_date,
                                       il.received_date,li.lot_id'''):
            item = dict(r)
            item['fefo_exception_required'] = item['expiry_date'] is None
            issue_rows.append(item)
        body = {'schema': 'BS-G7-POS-SNAPSHOT-1', 'mode': self.mode,
                'catalog_hash': self.setting(c, 'catalog_hash'),
                'source_sha256': self.setting(c, 'source_sha256'),
                'created': tip['time'] if tip else '',
                'orders': rows, 'inventory': {'prep_usage': prep_rows, 'lot_issues': issue_rows}}
        return {'snapshot': body, 'sha256': digest(canonical(body).encode())}

    def order_history(self, c, p, actor):
        self.role(actor,'Cashier','Manager','Accountant','Owner')
        if not isinstance(p,dict): raise Problem(400,'Invalid history filter')
        date,shift=p.get('date',''),p.get('shift','')
        offset=p.get('offset',0)
        if date:
            try:
                if not isinstance(date,str) or len(date)!=10 or dt.date.fromisoformat(date).isoformat()!=date:
                    raise ValueError('date')
            except ValueError as e:
                raise Problem(400,'Invalid shift date') from e
        if not isinstance(shift,str) or len(shift)>48 or not isinstance(offset,int) or isinstance(offset,bool) or not 0<=offset<=1_000_000:
            raise Problem(400,'Invalid history filter')
        where,params=[],[]
        if date:
            start=dt.datetime.combine(dt.date.fromisoformat(date),dt.time.min,MOGADISHU).astimezone(dt.timezone.utc)
            end=start+dt.timedelta(days=1)
            where.append('o.created>=? AND o.created<?')
            params.extend([start.isoformat(),end.isoformat()])
        if shift:
            where.append('o.shift=?');params.append(shift)
        clause=' WHERE '+' AND '.join(where) if where else ''
        query=' FROM orders o'+clause
        count=c.execute('SELECT count(*)'+query,params).fetchone()[0]
        gross=c.execute("SELECT coalesce(sum(CASE WHEN status IN ('PLACED','KITCHEN','DELIVERED') THEN total_cents ELSE 0 END),0)"+query,params).fetchone()[0]
        cancelled=c.execute("SELECT count(*)"+query+(' AND ' if where else ' WHERE ')+
                            "o.status IN ('CANCELLED','CANCEL_REVIEW')",params).fetchone()[0]
        paid=c.execute("SELECT coalesce(sum(p.amount_cents),0) FROM payments p JOIN orders o ON o.id=p.order_id"+
                       clause+(' AND ' if where else ' WHERE ')+"p.state='VERIFIED'",params).fetchone()[0]
        rows=c.execute('SELECT o.*'+query+' ORDER BY o.created DESC,o.id DESC LIMIT 100 OFFSET ?',params+[offset]).fetchall()
        return {'orders':[self.view_order(c,r) for r in rows], 'total_count':count,
                'gross_cents':gross,'verified_cents':paid,'cancelled_count':cancelled,
                'offset':offset,'has_more':count>offset+len(rows),'date':date,'shift':shift}

    def backup(self, c):
        target = sqlite3.connect(':memory:')
        c.backup(target)
        tmp = io.BytesIO()
        disk = sqlite3.connect(':memory:')
        target.backup(disk)
        # SQLite serialize avoids copying the live WAL without a consistent transaction.
        data = disk.serialize()
        disk.close()
        target.close()
        manifest = {'schema': SCHEMA, 'mode': self.mode, 'sha256': digest(data), 'created': clock(),
                    'private': True}
        with zipfile.ZipFile(tmp, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('manifest.json', canonical(manifest))
            z.writestr('g7.sqlite', data)
        return tmp.getvalue()

    def auto_backup(self):
        """Refresh today's private, consistent backup after a successful POST commit."""
        with self.backup_lock:
            directory = self.path.parent / 'backups'
            directory.mkdir(parents=True, exist_ok=True)
            final = directory / ('BabaSultan_PRIVATE_' + dt.datetime.now(MOGADISHU).date().isoformat() + '.zip')
            with self.db() as c:
                content = self.backup(c)
            temporary = directory / ('.backup-' + secrets.token_hex(8) + '.tmp')
            try:
                with temporary.open('xb') as stream:
                    try:
                        os.chmod(temporary, 0o600)
                    except OSError:
                        pass
                    stream.write(content)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, final)
            finally:
                temporary.unlink(missing_ok=True)
            return final

    def handle(self, verb, path, p, cookies):
        if verb == 'POST' and path != '/api/catalog/import' and not isinstance(p, dict):
            raise Problem(400, 'JSON object required')
        with self.db() as c:
            if verb == 'POST':
                c.execute('BEGIN' if path == '/api/orders/history' else 'BEGIN IMMEDIATE')
            if verb == 'GET' and path == '/api/health':
                return {'mode': self.mode, 'schema': SCHEMA}, None
            if verb == 'GET' and path == '/api/bootstrap':
                return {'needs_owner': c.execute('SELECT count(*) FROM users').fetchone()[0] == 0}, None
            if verb == 'POST' and path == '/api/bootstrap':
                if c.execute('SELECT count(*) FROM users').fetchone()[0]:
                    raise Problem(409, 'Owner already configured')
                valid_pin(p.get('pin'))
                uid, name = str(p.get('id','')).strip().upper(), str(p.get('name','')).strip()
                if not uid or not name or len(uid) > 40 or len(name) > 90:
                    raise Problem(400, 'Owner ID and name required')
                salt = secrets.token_hex(16)
                c.execute('INSERT INTO users VALUES (?,?,?,?,?,1)',
                          (uid, name, 'Owner', salt, pin_hash(p['pin'], salt)))
                self.audit(c, uid, 'OWNER_SETUP', uid, {})
                return {'owner': uid}, None
            if verb == 'POST' and path == '/api/login':
                return self.login(c, p)
            actor = self._actor(c, cookies)
            if verb == 'GET' and path == '/api/me':
                return {**actor, 'mode': self.mode}, None
            if verb == 'POST' and path == '/api/print/log':
                self.role(actor, 'Cashier', 'Manager', 'Owner')
                oid, kind, outcome = (str(p.get(k, '')).strip() for k in ('order_id', 'kind', 'outcome'))
                if kind not in ('RECEIPT', 'KITCHEN', 'KITCHEN_TEST') or outcome not in ('REQUESTED', 'FAILED'):
                    raise Problem(400, 'Invalid print event')
                if kind == 'KITCHEN_TEST' and self.mode != 'test':
                    raise Problem(403, 'Test kitchen preview is available only in test mode')
                row = c.execute('SELECT status FROM orders WHERE id=?', (oid,)).fetchone()
                if not row or row['status'] in ('HELD', 'CANCELLED'):
                    raise Problem(409, 'Order is not available for printing')
                if outcome == 'FAILED' and not c.execute(
                        "SELECT 1 FROM print_events WHERE order_id=? AND kind=? AND outcome='REQUESTED' LIMIT 1",
                        (oid, kind)).fetchone():
                    raise Problem(409, 'No print request exists to report as failed')
                if kind == 'KITCHEN' and row['status'] not in ('KITCHEN', 'DELIVERED', 'CANCEL_REVIEW'):
                    raise Problem(409, 'Kitchen ticket requires a prepared order')
                if kind == 'KITCHEN_TEST' and row['status'] != 'PLACED':
                    raise Problem(409, 'Test kitchen preview requires a placed order')
                event_id = 'BSPRT-' + secrets.token_hex(10).upper()
                c.execute('INSERT INTO print_events VALUES (?,?,?,?,?,?)',
                          (event_id, oid, kind, outcome, actor['id'], clock()))
                self.audit(c, actor['id'], 'PRINT_'+outcome, event_id,
                           {'order': oid, 'kind': kind, 'outcome': outcome})
                return {'id': event_id, 'order_id': oid, 'kind': kind, 'outcome': outcome}, None
            if verb == 'POST' and path == '/api/logout':
                token = next((x.split('=',1)[1] for x in cookies.split('; ') if x.startswith('bs_session=')), '')
                self.sessions.pop(token, None)
                return {'ok': True}, None
            if verb == 'GET' and path == '/api/catalog':
                self.role(actor, 'Cashier', 'Manager', 'Accountant', 'Owner')
                return {'products': [json.loads(r['data']) for r in c.execute('SELECT data FROM catalog WHERE active=1 ORDER BY sku')],
                        'catalog_hash': self.setting(c, 'catalog_hash'),
                        'source_sha256': self.setting(c, 'source_sha256')}, None
            if verb == 'GET' and path == '/api/pos/methods':
                self.role(actor, 'Cashier', 'Manager', 'Accountant', 'Owner')
                return {'methods': json.loads(self.setting(c, 'methods'))}, None
            if verb == 'POST' and path == '/api/catalog/import':
                self.role(actor, 'Owner')
                cat = catalog_from_v8(p, self.business_date)
                c.execute('UPDATE catalog SET active=0')
                for item in cat['products']:
                    c.execute('INSERT OR REPLACE INTO catalog VALUES (?,?,1)', (item['sku'], canonical(item)))
                self.import_inventory_catalog(c, cat)
                for key in ('catalog_hash','source_sha256','period_start','period_end','closed_dates'):
                    val = canonical(cat[key]) if key == 'closed_dates' else cat[key]
                    c.execute('INSERT OR REPLACE INTO settings VALUES (?,?)', (key, val))
                self.audit(c, actor['id'], 'CATALOG_IMPORT', cat['source_sha256'],
                           {'catalog_hash': cat['catalog_hash'], 'lots': len(cat['lots']),
                            'source_issues': len(cat['source_issues'])})
                return {k: cat[k] for k in ('catalog_hash','source_sha256','products')} | {
                    'lot_count': len(cat['lots']), 'source_issue_count': len(cat['source_issues'])}, None
            if verb == 'GET' and path == '/api/settings':
                self.role(actor, 'Owner', 'Manager', 'Accountant')
                return {'enabled_methods': json.loads(self.setting(c, 'methods')), 'all_methods': sorted(METHODS)}, None
            if verb == 'POST' and path == '/api/settings':
                self.role(actor, 'Owner')
                methods = p.get('enabled_methods')
                if not isinstance(methods, list) or any(not isinstance(x,str) for x in methods) or not set(methods).issubset(METHODS):
                    raise Problem(400, 'Invalid payment methods')
                c.execute("UPDATE settings SET value=? WHERE key='methods'", (canonical(sorted(set(methods))),))
                self.audit(c, actor['id'], 'METHODS_UPDATE', 'settings', {'methods': sorted(set(methods))})
                return {'enabled_methods': sorted(set(methods))}, None
            if verb == 'POST' and path == '/api/users':
                self.role(actor, 'Owner')
                valid_pin(p.get('pin'))
                uid, name, role = str(p.get('id','')).strip().upper(), str(p.get('name','')).strip(), p.get('role')
                if not uid or len(uid) > 40 or not name or len(name) > 90 or role not in ROLES:
                    raise Problem(400, 'Invalid user')
                salt = secrets.token_hex(16)
                try:
                    c.execute('INSERT INTO users VALUES (?,?,?,?,?,1)', (uid,name,role,salt,pin_hash(p['pin'],salt)))
                except sqlite3.IntegrityError as e:
                    raise Problem(409, 'User already exists') from e
                self.audit(c, actor['id'], 'USER_ADD', uid, {'role': role})
                return {'id':uid,'name':name,'role':role}, None
            if verb == 'GET' and path == '/api/orders':
                self.role(actor, 'Cashier', 'Manager', 'Accountant', 'Owner')
                return {'orders':[self.view_order(c, row) for row in c.execute('SELECT * FROM orders ORDER BY created DESC,id DESC LIMIT 150')]}, None
            if verb == 'POST' and path == '/api/orders/history':
                return self.order_history(c,p,actor),None
            if verb == 'GET' and path.startswith('/api/operations/'):
                self.role(actor, 'Cashier', 'Manager', 'Accountant', 'Owner')
                idem = path.rsplit('/', 1)[-1]
                if not 8 <= len(idem) <= 100 or '/' in idem:
                    raise Problem(400, 'Invalid operation key')
                return self.operation_view(c, idem), None
            if verb == 'POST' and path == '/api/orders':
                return self.order(c, p, actor), None
            parts = path.split('/')
            if len(parts) == 5 and parts[:3] == ['', 'api', 'orders']:
                oid, action = parts[3:]
                row = c.execute('SELECT * FROM orders WHERE id=?', (oid,)).fetchone()
                if not row:
                    raise Problem(404, 'Order not found')
                if verb == 'POST' and action == 'payments':
                    return self.pay(c, oid, p, actor), None
                if verb == 'POST' and action == 'revise':
                    self.role(actor,'Cashier','Manager','Owner')
                    if row['status']!='HELD' or (actor['id']!=row['cashier'] and actor['role'] not in ('Owner','Manager')) or p.get('revision')!=row['revision']:
                        raise Problem(409,'Held order changed or cannot be edited by this cashier')
                    lines,total=self.held_lines(c,row,p.get('lines'))
                    c.execute('UPDATE orders SET lines=?,total_cents=?,revision=revision+1 WHERE id=?',
                              (canonical(lines),total,oid))
                    self.audit(c,actor['id'],'ORDER_HELD_REVISE',oid,{'total':total,'revision':row['revision']+1})
                    return self.view_order(c,c.execute('SELECT * FROM orders WHERE id=?',(oid,)).fetchone()),None
                if verb == 'POST' and action == 'transition':
                    self.role(actor, 'Cashier', 'Manager', 'Owner')
                    target = p.get('status')
                    possible = {'HELD':['PLACED','CANCELLED'], 'PLACED':['KITCHEN','CANCELLED','CANCEL_REVIEW'],
                                'KITCHEN':['DELIVERED','CANCEL_REVIEW']}
                    if target not in possible.get(row['status'], []):
                        raise Problem(409, 'Order transition requires review')
                    if target in ('CANCELLED','CANCEL_REVIEW'):
                        self.role(actor, 'Manager', 'Owner')
                        if not str(p.get('reason','')).strip():
                            raise Problem(400, 'Cancellation reason required')
                    if target=='CANCELLED' and c.execute("SELECT count(*) FROM payments WHERE order_id=? AND state<>'REJECTED'",(oid,)).fetchone()[0]:
                        raise Problem(409,'Payment recorded; use CANCEL_REVIEW, retain original claim')
                    if target=='CANCEL_REVIEW' and row['status']=='PLACED' and not c.execute("SELECT count(*) FROM payments WHERE order_id=? AND state<>'REJECTED'",(oid,)).fetchone()[0]:
                        raise Problem(409,'Unpaid unprepared order can be cancelled directly')
                    if row['status']=='HELD' and target=='PLACED':
                        if actor['id']!=row['cashier'] and actor['role'] not in ('Owner','Manager'):
                            raise Problem(403,'Only the cashier or manager can submit this held order')
                        if p.get('revision',row['revision'])!=row['revision']:
                            raise Problem(409,'Held order changed; reload before submitting')
                        if 'lines' in p:
                            lines,total=self.held_lines(c,row,p['lines'])
                            c.execute('UPDATE orders SET lines=?,total_cents=?,revision=revision+1 WHERE id=?',
                                      (canonical(lines),total,oid))
                            self.audit(c,actor['id'],'ORDER_HELD_REVISE',oid,{'total':total})
                        elif row['catalog_hash']!=self.setting(c,'catalog_hash') or row['source_hash']!=self.setting(c,'source_sha256'):
                            raise Problem(409,'Menu source changed; create a new order after review')
                    if target == 'KITCHEN':
                        if row['payment_state'] != 'VERIFIED':
                            raise Problem(409, 'Full payment verification required before preparation')
                        staged_prep, staged_issues = self.prepare_order(c, row)
                    c.execute('UPDATE orders SET status=?,revision=revision+1 WHERE id=?', (target, oid))
                    audit_payload = {'reason': p.get('reason','')}
                    if target == 'KITCHEN':
                        audit_payload.update({'prep_ids':[x['prep_id'] for x in staged_prep],
                                              'issue_ids':[x['issue_id'] for x in staged_issues],
                                              'inventory_state':'LOCAL_RESERVED_PENDING_FEFO'})
                    self.audit(c, actor['id'], 'ORDER_'+target, oid, audit_payload)
                    return self.view_order(c, c.execute('SELECT * FROM orders WHERE id=?',(oid,)).fetchone()), None
                if verb == 'POST' and action == 'return':
                    self.role(actor, 'Manager', 'Owner')
                    if row['status'] != 'DELIVERED':
                        raise Problem(409, 'Only delivered orders may request returns')
                    idem, req = str(p.get('idem','')), digest(canonical(p).encode())
                    if not 8 <= len(idem) <= 100:
                        raise Problem(400, 'Return request key missing')
                    old = c.execute('SELECT * FROM returns WHERE idem=?',(idem,)).fetchone()
                    if old:
                        if old['order_id'] != oid or old['request_hash'] != req:
                            raise Problem(409, 'Return key reused with different request')
                        return {'id':old['id'],'state':old['state']}, None
                    if c.execute("SELECT count(*) FROM returns WHERE order_id=? AND state='REVIEW'",(oid,)).fetchone()[0]:
                        raise Problem(409,'A return request is already awaiting review')
                    amount = money(p.get('amount_cents'))
                    prior = c.execute('SELECT coalesce(sum(amount_cents),0) FROM returns WHERE order_id=?',(oid,)).fetchone()[0]
                    if amount + prior > row['total_cents'] or not str(p.get('reason','')).strip():
                        raise Problem(409, 'Invalid return amount or reason')
                    rid = 'BSR-' + secrets.token_hex(12).upper()
                    c.execute('INSERT INTO returns(id,idem,request_hash,order_id,amount_cents,reason,actor,created) VALUES (?,?,?,?,?,?,?,?)',
                              (rid,idem,req,oid,amount,str(p['reason']),actor['id'],clock()))
                    self.audit(c, actor['id'], 'RETURN_REVIEW', rid, {'order':oid,'amount':amount})
                    return {'id':rid,'state':'REVIEW'}, None
            if len(parts) == 5 and parts[:3] == ['', 'api', 'payments'] and parts[4] == 'verify' and verb == 'POST':
                self.role(actor, 'Manager', 'Accountant', 'Owner')
                pay = c.execute('SELECT * FROM payments WHERE id=?',(parts[3],)).fetchone()
                if not pay or pay['state'] != 'RECORDED' or pay['recorded_by'] == actor['id']:
                    raise Problem(409, 'Independent verification required, or payment already decided')
                if p.get('decision') not in ('VERIFIED','REJECTED'):
                    raise Problem(400, 'Invalid verification decision')
                if pay['method'] in ('COD','Credit') and p['decision']=='VERIFIED':
                    raise Problem(409, 'COD or credit is not received money; owner/accountant policy pending')
                c.execute('UPDATE payments SET state=?, verified_by=?, verified_at=? WHERE id=?',
                          (p['decision'],actor['id'],clock(),pay['id']))
                self.set_payment_state(c, pay['order_id'])
                self.audit(c, actor['id'], 'PAYMENT_'+p['decision'], pay['id'], {'order':pay['order_id']})
                return self.view_order(c,c.execute('SELECT * FROM orders WHERE id=?',(pay['order_id'],)).fetchone()), None
            if verb == 'GET' and path == '/api/sync/snapshot':
                self.role(actor, 'Owner','Manager','Accountant')
                return self.snapshot(c), None
            if verb == 'GET' and path == '/api/backup':
                self.role(actor, 'Owner')
                return self.backup(c), None
            if verb == 'GET' and path == '/api/audit':
                self.role(actor, 'Owner','Accountant')
                rows = [dict(r) for r in c.execute('SELECT * FROM audit ORDER BY seq')]
                prev = ''
                for row in rows:
                    if row['previous'] != prev or digest(canonical({k:v for k,v in row.items() if k!='hash'}).encode()) != row['hash']:
                        raise Problem(409, 'Audit chain damaged')
                    prev = row['hash']
                return {'count':len(rows),'tip':prev}, None
            raise Problem(404, 'Unknown API route')
