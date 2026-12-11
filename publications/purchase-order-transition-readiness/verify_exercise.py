"""Private synthetic desk exercise; not an ERP migration tool. Standard library only."""
import csv, json, re, copy, unittest
from decimal import Decimal
from pathlib import Path
ROOT = Path(__file__).resolve().parent
FIELDS = 'order_id cutoff supplier_id intent authorized_usd relief_usd source_open_usd owner reviewer receipts_clear invoices_clear scope_confirmed mapping_verified completion_verified record_version reviewed_version evidence_ref'.split()
FLAGS = 'receipts_clear invoices_clear scope_confirmed mapping_verified completion_verified'.split()
MONEY = 'authorized_usd relief_usd source_open_usd'.split()
GROUPS = ('MIGRATE_CANDIDATE','CLOSE_CANDIDATE','HOLD')
def money(v):
    if not isinstance(v,str) or not re.fullmatch(r'(0|[1-9][0-9]{0,11})\.[0-9]{2}',v):
        raise ValueError('Invalid or missing USD amount')
    return Decimal(v)
def load():
    with (ROOT/'purchase_orders.csv').open(newline='',encoding='utf-8') as f:
        reader=csv.DictReader(f,strict=True)
        if reader.fieldnames!=FIELDS: raise ValueError('Unexpected header')
        rows=list(reader)
        if any(None in r or any(v is None for v in r.values()) for r in rows): raise ValueError('Malformed row')
    return rows,json.loads((ROOT/'expected_controls.json').read_text())
def classify(r):
    reasons=[]
    for field,label in [('supplier_id','Missing supplier ID'),('owner','Missing owner'),('reviewer','Missing reviewer'),('evidence_ref','Missing evidence reference')]:
        if not r[field].strip(): reasons.append(label)
    if r['owner'].strip().casefold()==r['reviewer'].strip().casefold(): reasons.append('Reviewer not distinct from owner')
    for k,reason in [('receipts_clear','Receiving issue not cleared'),('invoices_clear','Invoice issue not cleared'),('scope_confirmed','Remaining scope not confirmed')]:
        if r[k]!='YES': reasons.append(reason)
    if r['record_version']!=r['reviewed_version']: reasons.append('Review version stale')
    if r['intent']=='MIGRATE':
        if r['mapping_verified']!='YES': reasons.append('Destination mapping not verified')
        if money(r['source_open_usd'])<=0: reasons.append('Zero open balance outside migration example')
    elif r['intent']=='CLOSE':
        if r['completion_verified']!='YES': reasons.append('Completion not verified')
        if money(r['source_open_usd'])!=0: reasons.append('Nonzero open balance')
    else: reasons.append('Disposition intent unresolved')
    return ('HOLD',reasons) if reasons else (r['intent']+'_CANDIDATE',[])
def evaluate(rows,c):
    # Structural and monetary failure stops the whole prepared batch; no partial release.
    if any(set(r)!=set(FIELDS) or any(not isinstance(v,str) for v in r.values()) for r in rows): raise ValueError('Malformed row')
    ids=[r['order_id'] for r in rows]
    if len(set(ids))!=len(ids) or sorted(ids)!=sorted(c['ids']): raise ValueError('Source ID inventory mismatch')
    for r in rows:
        if r['cutoff']!=c['cutoff']: raise ValueError('Cutoff mismatch')
        if any(r[k] not in ('YES','NO','UNKNOWN') for k in FLAGS): raise ValueError('Unrecognized evidence status')
        if any(not re.fullmatch(r'[1-9][0-9]{0,8}',r[k]) for k in ('record_version','reviewed_version')): raise ValueError('Invalid version')
        a,b,o=(money(r[k]) for k in MONEY)
        if a-b!=o: raise ValueError('Open amount mismatch')
    totals={k:sum((money(r[k]) for r in rows),Decimal(0)) for k in MONEY}
    for k,ck in zip(MONEY,('authorized_usd','relief_usd','open_usd')):
        if totals[k]!=money(c[ck]): raise ValueError('Control total mismatch: '+k)
    groups={g:{'count':0,'open_usd':Decimal(0)} for g in GROUPS}; results=[]
    for r in rows:
        g,reasons=classify(r); groups[g]['count']+=1; groups[g]['open_usd']+=money(r['source_open_usd'])
        results.append({'order_id':r['order_id'],'disposition':g,'open_usd':r['source_open_usd'],'reason':'; '.join(reasons) or 'Prepared evidence conditions satisfied'})
    if sum(g['count'] for g in groups.values())!=len(ids) or sum(g['open_usd'] for g in groups.values())!=totals['source_open_usd']: raise ValueError('Disposition reconciliation failed')
    return results,{g:{'count':v['count'],'open_usd':format(v['open_usd'],'.2f')} for g,v in groups.items()}
class Checks(unittest.TestCase):
    def setUp(self): self.rows,self.c=load()
    def change(self,i,**kw): self.rows[i].update(kw); return evaluate(self.rows,self.c)[0][i]
    def test_01_baseline(self):
        r,g=evaluate(self.rows,self.c); self.assertEqual({x['order_id']:x['disposition'] for x in r},self.c['expected']); self.assertEqual(g,self.c['dispositions'])
    def test_02_zero_dispute(self): self.assertIn('Invoice issue',evaluate(self.rows,self.c)[0][2]['reason'])
    def test_03_mapping(self): self.assertEqual(self.change(3,mapping_verified='YES')['disposition'],'MIGRATE_CANDIDATE')
    def test_04_stale_review(self): self.assertEqual(self.change(4,reviewed_version='2')['disposition'],'MIGRATE_CANDIDATE')
    def test_05_unknown(self): self.assertEqual(self.change(0,invoices_clear='UNKNOWN')['disposition'],'HOLD')
    def test_06_same_reviewer(self): self.assertEqual(self.change(0,reviewer=' per-001 ')['disposition'],'HOLD')
    def test_07_missing_evidence(self): self.assertEqual(self.change(0,evidence_ref='')['disposition'],'HOLD')
    def test_08_missing_amount(self):
        with self.assertRaisesRegex(ValueError,'Invalid or missing USD'): self.change(0,source_open_usd='')
    def test_09_wrong_amount(self):
        with self.assertRaisesRegex(ValueError,'Open amount mismatch'): self.change(0,source_open_usd='7999.99')
    def test_10_duplicate(self):
        with self.assertRaisesRegex(ValueError,'Source ID'): self.change(1,order_id='PO-101')
    def test_11_missing_id(self):
        with self.assertRaisesRegex(ValueError,'Source ID'): evaluate(self.rows[:-1],self.c)
    def test_12_wrong_cutoff(self):
        with self.assertRaisesRegex(ValueError,'Cutoff'): self.change(0,cutoff='2026-12-01')
    def test_13_wrong_total(self):
        with self.assertRaisesRegex(ValueError,'Control total'): self.change(0,authorized_usd='12001.00',source_open_usd='8001.00')
    def test_14_completion(self): self.assertEqual(self.change(1,completion_verified='UNKNOWN')['disposition'],'HOLD')
    def test_15_nonzero_closure(self): self.assertEqual(self.change(0,intent='CLOSE',completion_verified='YES')['disposition'],'HOLD')
    def test_16_bad_flag(self):
        with self.assertRaisesRegex(ValueError,'Unrecognized'): self.change(0,invoices_clear='')
    def test_17_resolved_dispute(self): self.assertEqual(self.change(2,invoices_clear='YES')['disposition'],'CLOSE_CANDIDATE')
    def test_18_missing_owner(self): self.assertEqual(self.change(0,owner='')['disposition'],'HOLD')
    def test_19_scope_confirmed(self):
        for flag in ('NO','UNKNOWN'):
            with self.subTest(flag=flag):
                result=self.change(0,scope_confirmed=flag)
                self.assertEqual(result['disposition'],'HOLD')
                self.assertEqual(result['reason'],'Remaining scope not confirmed')
        result=self.change(0,scope_confirmed='YES')
        self.assertEqual(result['disposition'],'MIGRATE_CANDIDATE')
    def test_20_zero_balance_migration(self):
        result=self.change(1,intent='MIGRATE',mapping_verified='YES')
        self.assertEqual(result['disposition'],'HOLD')
        self.assertEqual(result['reason'],'Zero open balance outside migration example')
    def test_21_unknown_intent(self):
        self.rows[0]['intent']='UNKNOWN'
        self.assertEqual(classify(self.rows[0]),('HOLD',['Disposition intent unresolved']))
        result=self.change(0,intent='UNKNOWN')
        self.assertEqual(result['disposition'],'HOLD')
        self.assertEqual(result['reason'],'Disposition intent unresolved')
    def test_22_known_limit_offsetting_amounts(self):
        # Deliberately document a limitation, NOT a source-accuracy control.
        self.rows[0].update(authorized_usd='13000.00',source_open_usd='9000.00')
        self.rows[3].update(authorized_usd='8000.00',source_open_usd='6000.00')
        results,groups=evaluate(self.rows,self.c)
        self.assertEqual({x['order_id']:x['disposition'] for x in results},self.c['expected'])
        self.assertEqual(groups,{'MIGRATE_CANDIDATE':{'count':1,'open_usd':'9000.00'},'CLOSE_CANDIDATE':{'count':1,'open_usd':'0.00'},'HOLD':{'count':3,'open_usd':'11000.00'}})
        self.assertNotEqual(groups,self.c['dispositions'])
if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    run=unittest.TextTestRunner(verbosity=2).run(suite)
    if not run.wasSuccessful(): raise SystemExit(1)
    rows,c=load(); results,groups=evaluate(rows,c)
    print(json.dumps({'results':results,'dispositions':groups},indent=2))
