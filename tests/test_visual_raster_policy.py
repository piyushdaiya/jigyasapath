import unittest
from tools.visual_raster_policy import bounded, evaluate, group, make_policy, validate_policy

N1='360-mr-dark-home.png'; N2='360-mr-dark-ask.png'; N3='360-mr-dark-learn.png'
ROW=[21,35,[1,2,3,255],[2,2,3,255]]
def diff(rows,w=360,h=800):
    return {'size_a':[w,h],'size_b':[w,h],'count':len(rows),'rows':rows}

class RasterPolicyTests(unittest.TestCase):
    def test_exact_direct_variant(self):
        direct={N1:{(21,35,(1,2,3,255),(2,2,3,255))}}
        self.assertEqual(evaluate(N1,diff([ROW]),direct,set()),(1,0))
        with self.assertRaisesRegex(RuntimeError,'unobserved'):evaluate(N2,diff([ROW]),direct,set())
    def test_precise_shared_not_generic_tolerance(self):
        shared={group(N1,ROW)}
        self.assertEqual(evaluate(N3,diff([ROW]),{},shared),(1,1))
        for name,row in [('360-mr-light-home.png',ROW),('390-mr-dark-home.png',ROW),(N3,[22,35,*ROW[2:]]),(N3,[21,35,ROW[2],[0,2,3,255]])]:
            with self.assertRaisesRegex(RuntimeError,'unobserved'):evaluate(name,diff([row]),{},shared)
    def test_limits_reject_even_seen(self):
        rows=[[i,40,[1,2,3,255],[2,2,3,255]] for i in range(81)]
        with self.assertRaisesRegex(RuntimeError,'budget'):bounded(diff(rows))
        with self.assertRaisesRegex(RuntimeError,'dimensions'):bounded({'size_a':[360,800],'size_b':[360,801],'count':0,'rows':[]})
        with self.assertRaisesRegex(RuntimeError,'rgba'):bounded(diff([[21,35,[1,2,3,254],[2,2,3,255]]]))
    def test_wrong_color_or_position_rejected(self):
        shared={group(N1,ROW)}
        with self.assertRaisesRegex(RuntimeError,'unobserved'):evaluate(N3,diff([[21,35,[3,2,3,255],[2,2,3,255]]]),{},shared)
    def test_policy_cross_route_requires_independent_names(self):
        names={f'{w}-{l}-{t}-{s}.png' for w in (344,360,390,768,1440) for l in ('mr','hi') for t in ('light','dark') for s in ('home','learn','ask','practice','experiments','revise','progress','settings')}
        manifest={'images':{x:'a'*64 for x in names},'environment':{'fixture':True}}
        obs={n:[] for n in names};obs[N1]=[diff([ROW]),diff([ROW])]
        receipts={k:'b'*64 for k in ('control','control1','control2')}
        pol=make_policy(manifest,'c'*64,receipts,obs)
        direct,shared=validate_policy(pol,manifest,'c'*64)
        self.assertFalse(shared)
        obs[N2]=[diff([ROW])]
        pol=make_policy(manifest,'c'*64,receipts,obs)
        direct,shared=validate_policy(pol,manifest,'c'*64)
        self.assertEqual(evaluate(N3,diff([ROW]),direct,shared),(1,1))
        with self.assertRaisesRegex(RuntimeError,'binding'):validate_policy(pol,manifest,'d'*64)
    def test_shared_header_budget(self):
        rows=[[x,35,[1,2,3,255],[2,2,3,255]] for x in range(21,26)]
        shared={group(N1,r) for r in rows}
        with self.assertRaisesRegex(RuntimeError,'cross_route_header_budget'):evaluate(N3,diff(rows),{},shared)
    def test_high_delta_not_generic(self):
        row=[100,200,[10,20,30,255],[79,20,30,255]]
        with self.assertRaisesRegex(RuntimeError,'unobserved'):evaluate(N1,diff([row]),{},set())
        direct={N1:{(100,200,(10,20,30,255),(79,20,30,255))}}
        self.assertEqual(evaluate(N1,diff([row]),direct,set()),(1,0))
    def test_supplemental_receipt_does_not_authorize_unknown_pixel(self):
        names={f'{w}-{l}-{t}-{s}.png' for w in (344,360,390,768,1440) for l in ('mr','hi') for t in ('light','dark') for s in ('home','learn','ask','practice','experiments','revise','progress','settings')}
        manifest={'images':{x:'a'*64 for x in names},'environment':{'fixture':True}}
        obs={n:[] for n in names};obs[N1]=[diff([ROW])]
        receipts={k:'b'*64 for k in ('control','control1','control2','supplemental')}
        policy=make_policy(manifest,'c'*64,receipts,obs)
        direct,shared=validate_policy(policy,manifest,'c'*64)
        with self.assertRaisesRegex(RuntimeError,'unobserved'):evaluate(N1,diff([[324,171,[1,2,3,255],[2,2,3,255]]]),direct,shared)
        with self.assertRaisesRegex(RuntimeError,'receipts'):validate_policy({**policy,'control_receipts':{**receipts,'candidate':'b'*64}},manifest,'c'*64)
    def test_owner_exceptions_are_exact_and_not_canonical(self):
        from tools import visual_raster_policy as r
        names={f'{w}-{l}-{t}-{s}.png' for w in (344,360,390,768,1440) for l in ('mr','hi') for t in ('light','dark') for s in ('home','learn','ask','practice','experiments','revise','progress','settings')}
        m={'images':{x:'a'*64 for x in names},'environment':{'fixture':True}}
        obs={n:[] for n in names}
        receipts={**{k:'b'*64 for k in ('control','control1','control2')},'supplemental':r.OWNER_SUPPLEMENTAL_SHA}
        policy=make_policy(m,'c'*64,receipts,obs)
        name='360-mr-dark-home.png'
        rows=r.OWNER_EXCEPTION_ROWS[name]
        direct,shared=validate_policy(policy,m,'c'*64)
        with self.assertRaisesRegex(RuntimeError,'unobserved'):r.evaluate_with_owner(name,diff(rows),direct,shared,{})
        policy[r.OWNER_EXCEPTION_KEY]=r.owner_exception_record()
        direct,shared=validate_policy(policy,m,'c'*64)
        owner=r.owner_map(policy,m)
        self.assertEqual(r.evaluate_with_owner(name,diff(rows),direct,shared,owner),(2,0,2))
        with self.assertRaisesRegex(RuntimeError,'unobserved'):r.evaluate_with_owner('360-hi-dark-home.png',diff(rows),direct,shared,owner)
        row=rows[0]
        for unknown in ([row[0]+1,row[1],*row[2:]], [*row[:3],[114,92,80,255]]):
            with self.assertRaisesRegex(RuntimeError,'unobserved'):r.evaluate_with_owner(name,diff([unknown]),direct,shared,owner)
    def test_owner_exception_scope_and_receipt_cannot_be_changed(self):
        from tools import visual_raster_policy as r
        names={f'{w}-{l}-{t}-{s}.png' for w in (344,360,390,768,1440) for l in ('mr','hi') for t in ('light','dark') for s in ('home','learn','ask','practice','experiments','revise','progress','settings')}
        m={'images':{x:'a'*64 for x in names},'environment':{'fixture':True}}
        obs={n:[] for n in names}
        receipts={**{k:'b'*64 for k in ('control','control1','control2')},'supplemental':r.OWNER_SUPPLEMENTAL_SHA}
        policy=make_policy(m,'c'*64,receipts,obs)
        policy[r.OWNER_EXCEPTION_KEY]=r.owner_exception_record()
        policy[r.OWNER_EXCEPTION_KEY]['variants']['360-mr-dark-home.png'][0][0]=323
        with self.assertRaisesRegex(RuntimeError,'owner_exception_exact_scope'):validate_policy(policy,m,'c'*64)
        policy[r.OWNER_EXCEPTION_KEY]=r.owner_exception_record()
        policy['control_receipts']['supplemental']='d'*64
        with self.assertRaisesRegex(RuntimeError,'failed_canonical_receipt_binding'):validate_policy(policy,m,'c'*64)
    def test_owner_exception_cannot_be_labeled_canonical(self):
        from tools import visual_raster_policy as r
        names={f'{w}-{l}-{t}-{s}.png' for w in (344,360,390,768,1440) for l in ('mr','hi') for t in ('light','dark') for s in ('home','learn','ask','practice','experiments','revise','progress','settings')}
        m={'images':{x:'a'*64 for x in names},'environment':{'fixture':True}}
        obs={n:[] for n in names};name='360-mr-dark-home.png'
        obs[name]=[diff([r.OWNER_EXCEPTION_ROWS[name][0]])]
        receipts={**{k:'b'*64 for k in ('control','control1','control2')},'supplemental':r.OWNER_SUPPLEMENTAL_SHA}
        policy=make_policy(m,'c'*64,receipts,obs)
        policy[r.OWNER_EXCEPTION_KEY]=r.owner_exception_record()
        with self.assertRaisesRegex(RuntimeError,'owner_exception_must_not_be_canonical'):validate_policy(policy,m,'c'*64)
    def test_rounding_count_and_fraction_are_both_enforced(self):
        from tools import visual_raster_policy as r
        # One opaque code-value step, arbitrary coordinates; only allowed with
        # the explicit budget, separate from direct and exact owner exceptions.
        def rows(n):return [[x,100,[10,20,30,255],[11,19,30,255]] for x in range(n)]
        self.assertEqual(r.evaluate_with_rounding('1440-mr-dark-home.png',diff(rows(16),1440,1000),{},set(),{},True),(16,0,0,16))
        with self.assertRaisesRegex(RuntimeError,'unregistered_rounding_budget'):r.evaluate_with_rounding('1440-mr-dark-home.png',diff(rows(17),1440,1000),{},set(),{},True)
        self.assertEqual(r.evaluate_with_rounding(N1,diff(rows(14)),{},set(),{},True),(14,0,0,14))
        with self.assertRaisesRegex(RuntimeError,'unregistered_rounding_budget'):r.evaluate_with_rounding(N1,diff(rows(15)),{},set(),{},True)
        with self.assertRaisesRegex(RuntimeError,'unobserved'):r.evaluate_with_rounding(N1,diff(rows(1)),{},set(),{},False)
    def test_rounding_never_accepts_larger_unknown_or_alpha_or_dimensions(self):
        from tools import visual_raster_policy as r
        for row in ([[10,30,[10,20,30,255],[12,20,30,255]]],[[10,30,[10,20,30,255],[11,20,30,254]]]):
            with self.assertRaises(RuntimeError):r.evaluate_with_rounding(N1,diff(row),{},set(),{},True)
        with self.assertRaisesRegex(RuntimeError,'dimensions'):r.evaluate_with_rounding(N1,{'size_a':[360,800],'size_b':[360,801],'count':0,'rows':[]},{},set(),{},True)
    def test_rounding_separate_from_canonical_and_owner(self):
        from tools import visual_raster_policy as r
        n='360-mr-dark-home.png'
        observed=[100,200,[10,20,30,255],[79,20,30,255]]
        owner=r.OWNER_EXCEPTION_ROWS[n][0]
        rnd=[23,99,[11,22,33,255],[12,21,33,255]]
        direct={n:{r.validated_row(observed)}}
        exceptions={n:{r.validated_row(owner)}}
        self.assertEqual(r.evaluate_with_rounding(n,diff([observed,owner,rnd]),direct,set(),exceptions,True),(3,0,1,1))
    def test_rounding_rule_cannot_be_widened(self):
        from tools import visual_raster_policy as r
        rule=r.rounding_rule()
        self.assertTrue(r.rounding_enabled({r.ROUNDING_KEY:rule}))
        self.assertFalse(r.rounding_enabled({}))
        for field,value in [('max_unregistered_pixels',17),('max_unregistered_fraction',0.0001),('max_rgb_channel_delta',2),('opaque_alpha_required',False)]:
            with self.assertRaisesRegex(RuntimeError,'rounding_rule_exact_scope'):r.rounding_enabled({r.ROUNDING_KEY:{**rule,field:value}})
    def test_canonical_pair_only_reverse_same_screen_other_language(self):
        from tools import visual_raster_policy as r
        row=[144,411,[179,125,108,255],[179,125,109,255]]
        rev=[144,411,row[3],row[2]]
        canonical={N1:{r.validated_row(row)}}
        target='360-hi-dark-home.png'
        self.assertEqual(r.evaluate_full(target,diff([rev],360,1898),canonical,set(),{},False,True),(1,0,0,0,1))
        for name,wrong in [(N1,rev),('390-hi-dark-home.png',rev),('360-hi-light-home.png',rev),
                           ('360-hi-dark-learn.png',rev),(target,row),(target,[145,411,*rev[2:]]),
                           (target,[144,411,[179,125,109,255],[179,125,107,255]])]:
            with self.assertRaisesRegex(RuntimeError,'unobserved'):
                r.evaluate_full(name,diff([wrong],390,1898),canonical,set(),{},False,True)
        with self.assertRaisesRegex(RuntimeError,'unobserved'):
            r.evaluate_full(target,diff([rev],360,1898),{},set(),{N1:canonical[N1]},False,True)

    def test_canonical_pair_rejects_larger_reverse_and_same_language(self):
        from tools import visual_raster_policy as r
        row=[144,411,[10,20,30,255],[79,20,30,255]]
        rev=[144,411,row[3],row[2]]
        with self.assertRaisesRegex(RuntimeError,'unobserved'):
            r.evaluate_full('360-hi-dark-home.png',diff([rev],360,1898),{N1:{r.validated_row(row)}},set(),{},True,True)
        with self.assertRaisesRegex(RuntimeError,'rgba'):
            r.evaluate_full('360-hi-dark-home.png',diff([[144,411,[10,20,30,254],[11,20,30,255]]],360,1898),{},set(),{},True,True)

    def test_pairs_do_not_expand_total_or_unknown_budget(self):
        from tools import visual_raster_policy as r
        def rows(n,start=0):return [[x,200,[10,20,30,255],[11,20,30,255]] for x in range(start,start+n)]
        known=rows(52)
        direct={N1:{(x,y,tuple(v),tuple(g)) for x,y,g,v in known}}
        target='360-hi-dark-home.png'
        self.assertEqual(r.evaluate_full(target,diff(known+rows(16,52),360,1898),direct,set(),{},True,True),(68,0,0,16,52))
        with self.assertRaisesRegex(RuntimeError,'unregistered_rounding_budget'):
            r.evaluate_full(target,diff(known+rows(17,52),360,1898),direct,set(),{},True,True)
        with self.assertRaisesRegex(RuntimeError,'raster_difference_budget'):
            r.evaluate_full(target,diff(known+rows(29,52),360,1898),direct,set(),{},True,True)
        with self.assertRaisesRegex(RuntimeError,'raster_difference_budget'):
            r.evaluate_full(target,diff(known,360,800),direct,set(),{},True,True)

    def test_pair_policy_cannot_expand_or_omit_rounding(self):
        from tools import visual_raster_policy as r
        rule=r.pair_rule()
        self.assertTrue(r.pair_enabled({r.PAIR_KEY:rule,r.ROUNDING_KEY:r.rounding_rule()}))
        self.assertFalse(r.pair_enabled({}))
        with self.assertRaisesRegex(RuntimeError,'requires_rounding'):
            r.pair_enabled({r.PAIR_KEY:rule})
        for field,value in [('max_rgb_channel_delta',2),('canonical_observations_only',False),('same_width_theme_route_coordinate',False)]:
            with self.assertRaisesRegex(RuntimeError,'canonical_language_pair_exact_scope'):
                r.pair_enabled({r.PAIR_KEY:{**rule,field:value},r.ROUNDING_KEY:r.rounding_rule()})

class R10D0R3ExactRasterTests(unittest.TestCase):
    def retained(self):
        import copy
        import json
        from pathlib import Path
        from tools import visual_raster_policy as r
        base = Path(__file__).resolve().parents[1] / 'docs/design/browser-r3'
        m = json.loads((base / 'manifest.json').read_text())
        policy = json.loads((base / 'raster-variance-policy.json').read_text())
        d,s = r.validate_policy(policy,m,r.sha(base / 'manifest.json'))
        record = policy[r.D0R3_KEY]
        rows = copy.deepcopy(record['variants'] + record['context_rows'])
        return r,m,policy,d,s,{'size_a':record['size'],'size_b':record['size'],'count':58,'rows':rows}

    def test_exact_control_exception(self):
        r,m,p,d,s,f = self.retained()
        self.assertEqual(r.evaluate_full(r.D0R3_TARGET,f,d,s,r.owner_map(p,m),True,True)[2:4],(54,0))
        self.assertEqual(sum(map(len,r.owner_map(p,m).values())),64)
        self.assertEqual((r.ROUNDING_MAX_PIXELS,r.ROUNDING_FRACTION_DENOMINATOR,r.MAX_PIXELS),(16,20000,80))

    def test_changed_record_rejected(self):
        import copy
        r,m,p,d,s,f = self.retained()
        for field,value in [('baseline_control_summary_sha256','0'*64),('image','360-hi-light-home.png'),('golden_sha256','0'*64)]:
            q=copy.deepcopy(p);q[r.D0R3_KEY][field]=value
            with self.assertRaises(RuntimeError):r.owner_map(q,m)
        for col in (0,1,2,3):
            q=copy.deepcopy(p);row=q[r.D0R3_KEY]['variants'][0]
            if col < 2:row[col]+=1
            else:row[col][0]=(row[col][0]+1)%256
            with self.assertRaises(RuntimeError):r.owner_map(q,m)

    def test_altered_differential_does_not_receive_exception(self):
        import copy
        r,m,p,d,s,f = self.retained();owners=r.owner_map(p,m)
        for idx in (0,54):
            g=copy.deepcopy(f);g['rows'][idx][0]=(g['rows'][idx][0]+1)%g['size_a'][0]
            self.assertFalse(r.d0r3_full_match(g))
            with self.assertRaises(RuntimeError):
                r.evaluate_full(r.D0R3_TARGET,g,d,s,owners,True,True)
        with self.assertRaises(RuntimeError):
            r.evaluate_full('360-hi-light-home.png',f,{},set(),owners,False,False)

    def test_removing_amendment_retains_original_hold(self):
        r,m,p,d,s,f = self.retained();p.pop(r.D0R3_KEY)
        with self.assertRaisesRegex(RuntimeError,'unregistered_rounding_budget'):
            r.evaluate_full(r.D0R3_TARGET,f,d,s,r.owner_map(p,m),True,True)
