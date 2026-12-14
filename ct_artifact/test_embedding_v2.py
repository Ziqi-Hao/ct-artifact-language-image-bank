import unittest
from dataclasses import replace
import numpy as np
import embedding_v2 as v2


def example(values=1.,valid=None,protocol='body-standard',patient_mask_source='automatic_hysteresis'):
    valid=np.ones(5,bool) if valid is None else np.asarray(valid,bool)
    x=np.full(15,values,float);x[~np.repeat(valid,3)]=np.nan
    return v2.Encoding(x,valid,{}, {},v2.Config().model_id,protocol,'candidate_present',patient_mask_source)


def fit(refs, **kwargs):
    return v2.calibrate(refs, patient_ids=[str(i) for i in range(len(refs))], **kwargs)


class V2Tests(unittest.TestCase):
    def test_input_and_config_validation(self):
        for x in [np.zeros((3,20,20)),np.full((20,20),np.nan),np.zeros((1,20))]:
            with self.assertRaises(ValueError):v2.encode(x,(1,1))
        for sp in [(0,1),(1,np.nan),(2,1)]:
            with self.assertRaises(ValueError):v2.encode(np.zeros((40,40)),sp)
        with self.assertRaises(ValueError):v2.Config(metal_seed_hu=2000)
        with self.assertRaises(ValueError):v2.encode(np.zeros((40,40)),(1,1),center=(np.nan,20))

    def test_missing_is_not_clean_zero(self):
        result=v2.encode(np.zeros((101,101)),(1,1))
        self.assertTrue(result.valid[0]);self.assertFalse(result.valid[3]);self.assertFalse(result.valid[4])
        self.assertTrue(np.isnan(result.values[9:]).all())
        self.assertIsNone(result.to_dict()['features']['metal_line_peak'])
        with self.assertRaises(ValueError):v2.scores(result)

    def test_local_failure_does_not_destroy_metal(self):
        image=np.full((160,160),-1000.);image[20:70,30:130]=30.;image[40:45,75:80]=9000.
        result=v2.encode(image,(1,1))
        self.assertFalse(result.valid[2]);self.assertTrue(result.valid[3]);self.assertTrue(result.valid[0])
        self.assertTrue(np.isnan(result.values[6:9]).all())

    def test_metal_core_intensity_is_excluded_from_context(self):
        y,x=np.mgrid[:151,:151];body=(x-75)**2+(y-75)**2<65**2
        image=np.where(body,30.,-1000.);mask=(x-60)**2+(y-75)**2<4**2
        image[mask]=6000.;first=v2.encode(image,(1,1),config=v2.Config(metal_descriptor='context'))
        image[mask]=20000.;second=v2.encode(image,(1,1),config=v2.Config(metal_descriptor='context'))
        self.assertTrue(first.valid[3] and second.valid[3])
        np.testing.assert_allclose(first.values[9:12],second.values[9:12],atol=1e-10)

    def test_positive_and_negative_context_response(self):
        y,x=np.mgrid[:151,:151];body=(x-75)**2+(y-75)**2<65**2
        base=np.where(body,30.,-1000.);mask=(x-60)**2+(y-75)**2<4**2;base[mask]=9000.
        baseline=v2.encode(base,(1,1),config=v2.Config(metal_descriptor='context'));art=base.copy()
        roi=body&~mask&(x>70)&(x<120);art[roi&(abs(y-75)<3)]+=300;art[roi&(abs(y-85)<3)]-=300
        altered=v2.encode(art,(1,1),config=v2.Config(metal_descriptor='context'))
        self.assertTrue(np.all(altered.values[9:12]>baseline.values[9:12]+1))

    def test_mask_validation_and_provenance(self):
        image=np.zeros((80,80))
        with self.assertRaises(ValueError):v2.encode(image,(1,1),metal_mask=np.zeros((80,80),int))
        result=v2.encode(image,(1,1),metal_mask=np.zeros((80,80),bool))
        self.assertEqual(result.mask_source,'external');self.assertFalse(result.valid[3])

    def test_reference_does_not_impute_missing_groups(self):
        refs=[example(valid=[1,1,0,1,1]) for _ in range(10)]
        ref=fit(refs);z=v2.embed(example(2),ref)
        self.assertFalse(z.valid[2]);self.assertIsNone(v2.scores(z)['ring'])
        self.assertTrue(np.all(z.values[np.repeat(z.valid,3)]>0))
        different=v2.embed(example(2,protocol='head'),ref)
        self.assertFalse(different.valid.any())
        with self.assertRaises(ValueError):fit([example(protocol='unspecified')]*10)

    def test_reference_count_and_model_guard(self):
        ref=fit([example()]*9);self.assertFalse(v2.embed(example(),ref).valid.any())
        with self.assertRaises(ValueError):fit([example()]*10,min_count=2)
        ref=fit([example()]*10)
        with self.assertRaises(ValueError):v2.embed(replace(example(),model_id='other'),ref)
        self.assertFalse(v2.embed(example(patient_mask_source='external'),ref).valid.any())

    def test_repeated_reference_patient_does_not_inflate_count(self):
        ref=v2.calibrate([example()]*100,patient_ids=['one_patient']*100)
        self.assertFalse(v2.embed(example(2),ref).valid.any())
        refs=[example()]*10+[example(100)]*50
        ids=[str(i) for i in range(10)]+['one_extra_patient']*50
        ref=v2.calibrate(refs,patient_ids=ids)
        profile=next(iter(ref.profiles.values()))
        self.assertEqual(profile['counts'],[11]*5)
        np.testing.assert_allclose(profile['median'],np.log(2))

    def test_default_metal_preserves_v1_numeric_definition(self):
        import embedding as v1
        rng=np.random.default_rng(5)
        image=rng.normal(20,5,(151,151));image[68:74,68:74]=3000
        result=v2.encode(image,(1,1));old=v1.encode(image,(1,1))
        self.assertTrue(result.valid[3]);np.testing.assert_allclose(result.values[:12],old[:12])

    def test_reference_independent_of_query_batch(self):
        ref=fit([example()]*10);q=example(2)
        first=v2.embed(q,ref).values.copy();v2.embed(example(500),ref)
        np.testing.assert_array_equal(first,v2.embed(q,ref).values)

    def test_retrieval_fixed_subspace_and_patient_exclusion(self):
        ref=fit([example()]*10);q=v2.embed(example(2),ref)
        g=[q,v2.embed(example(2,valid=[1,1,0,1,1]),ref),v2.embed(example(3),ref),v2.embed(example(4),ref)]
        result=v2.retrieve(q,g,query_patient_id='q',gallery_patient_ids=['q','a','a','b'],k=5)
        self.assertNotIn(0,result['indices']);self.assertEqual(result['returned'],2)
        self.assertEqual(result['groups'],['noise','streak','metal','motion'])
        self.assertEqual(len(set(['q','a','a','b'][i] for i in result['indices'])),2)

    def test_zero_and_insufficient_overlap_rejected(self):
        ref=fit([example()]*10);q=v2.embed(example(),ref)
        with self.assertRaises(ValueError):v2.retrieve(q,[q],query_patient_id='q',gallery_patient_ids=['a'])
        q=v2.embed(example(2,valid=[1,0,0,1,0]),ref)
        with self.assertRaises(ValueError):v2.retrieve(q,[q],query_patient_id='q',gallery_patient_ids=['a'])

    def test_requested_groups_are_not_pairwise_changed(self):
        ref=fit([example()]*10);q=v2.embed(example(2),ref)
        missing=v2.embed(example(2,valid=[1,0,0,1,1]),ref)
        result=v2.retrieve(q,[missing,q],query_patient_id='q',gallery_patient_ids=['a','b'],groups=['noise','streak','metal'])
        self.assertEqual(result['indices'],[1]);self.assertEqual(result['excluded'][0],'missing_requested_groups')

    def test_different_calibrations_cannot_share_retrieval(self):
        first=fit([example()]*10);second=fit([example(3)]*10)
        q=v2.embed(example(2),first);wrong=v2.embed(example(4),second)
        result=v2.retrieve(q,[wrong,q],query_patient_id='q',gallery_patient_ids=['a','b'])
        self.assertEqual(result['indices'],[1])
        self.assertEqual(result['excluded'][0],'incompatible_calibration')
        self.assertEqual(first.reference_id,fit([example()]*10).reference_id)


if __name__=='__main__':unittest.main()
