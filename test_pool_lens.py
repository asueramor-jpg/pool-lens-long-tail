import unittest
from decimal import Decimal
from pool_lens import WSOL, analyze, num, report

def row(address,price,reserve,side='base',name='Example pool',match=True):
    return {'attributes':{'address':address,'name':name,side+'_token_price_usd':price,
                          'reserve_in_usd':reserve,'volume_usd':{'h24':'50'}},
            'relationships':{side+'_token':{'data':{'id':'solana_'+WSOL if match else 'wrong'}}}}

class PoolLensTests(unittest.TestCase):
    def test_pool_orientation_and_reserve_weight(self):
        r=analyze([row('A'*32,'100','10000'),row('B'*32,'110','1000','quote')],WSOL,'fixture')
        self.assertEqual(r['reserve_weighted_median_usd'],Decimal('100'))
        self.assertEqual(r['spread_percent'],Decimal('10'))
        self.assertEqual(r['pools'][1]['side'],'quote')
        self.assertTrue(any('85%' in f for f in r['flags']))

    def test_duplicate_and_wrong_token(self):
        a=row('A'*32,100,1000)
        b=row('B'*32,1,50000,match=False)
        r=analyze([a,b,a],WSOL,'fixture')
        self.assertEqual(r['pool_count'],1)
        self.assertEqual(r['reserve'],1000)

    def test_thin_pool_does_not_distort_median(self):
        r=analyze([row('A'*32,50,50000),row('B'*32,10000,999)],WSOL,'fixture')
        self.assertEqual(r['priced_pool_count'],1)
        self.assertEqual(r['reserve_weighted_median_usd'],50)
        self.assertIsNone(r['spread_percent'])

    def test_invalid_missing_inputs(self):
        self.assertIsNone(num('NaN'))
        self.assertIsNone(num('-1'))
        self.assertIsNone(num('inf'))
        r=analyze([row('A'*32,None,None)],WSOL,'fixture')
        self.assertIsNone(r['reserve_weighted_median_usd'])
        self.assertTrue(any('missing reserve' in f for f in r['flags']))

    def test_report_html_escapes_source_and_pool(self):
        r=analyze([row('A'*32,10,1000,name='<script>alert(1)</script>')],WSOL,'<source>')
        r['rendered_at']='offline'
        self.assertNotIn('<script>',report(r))
        self.assertIn('&lt;source&gt;',report(r))

    def test_empty_sample_not_confused_with_valid_quote(self):
        r=analyze([],WSOL,'fixture')
        self.assertEqual(r['pool_count'],0)
        self.assertIsNone(r['reserve_weighted_median_usd'])
        self.assertTrue(any('No matching pools' in f for f in r['flags']))

if __name__=='__main__':
    unittest.main()
