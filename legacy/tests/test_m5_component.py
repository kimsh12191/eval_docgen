import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'legacy/code/docgen_eval_scripts'))
from m5_component_diversity import pair,summarize,eligibility,component_map

def card(i='A',x=0,y=0,t='landlord'):
 return {'id':i,'type':t,'page':1,'bbox':[x,y,x+20,y+20],'anchors':{'name.value':[x,y,x+10,y+10],'address.value':[x+10,y,x+20,y+10]}}
def cand(i='a',cards=None):
 return {'id':i,'input_id':'fixed','complete':True,'page_count':1,'components':cards if cards is not None else [card()], 'damage':{},'audit':{**dict.fromkeys(('fields','values','annotation','render'),'pass'),'evidence':'controlled known fixture'}}
S={t:{'required':['name.value','address.value'],'optional':['name.label','signature']} for t in ('landlord','tenant')}
def group(cs,mode='fixed_input',contracts=None):return {'family_id':'lease','mode':mode,'schema':S,'contracts':contracts or {'fixed':{'A':'landlord'}},'candidates':cs}
class ComponentTests(unittest.TestCase):
 def test_identity(self):
  r=pair(cand(),cand());self.assertEqual([r[k] for k in ('inventory','local_pattern','placement','relation')],[0,0,0,None])
 def test_semantic_swap_same_grid(self):
  a=cand();b=copy.deepcopy(a);p=b['components'][0]['anchors'];p['name.value'],p['address.value']=p['address.value'],p['name.value'];r=pair(a,b);self.assertEqual(r['local_pattern'],1);self.assertEqual(r['placement'],0)
 def test_translation(self):
  r=pair(cand(),cand('b',[card(x=30)]));self.assertEqual(r['local_pattern'],0);self.assertEqual(r['placement'],1)
 def test_relation(self):
  a=cand(cards=[card(),card('B',25,t='tenant')]);b=cand('b',[card(),card('B',0,25,t='tenant')]);self.assertEqual(pair(a,b)['relation'],1)
 def test_same_kind_swap(self):
  a=cand(cards=[card(),card('B',25)]);b=cand('b',[card('A',25),card('B')]);r=pair(a,b);self.assertEqual((r['inventory'],r['local_pattern'],r['placement'],r['relation']),(0,0,1,1))
 def test_count(self):
  a=cand();b=cand('b',[card(),card('B',25,t='tenant')]);b['input_id']='two';g=group([a,b],'family_count',{'fixed':{'A':'landlord'},'two':{'A':'landlord','B':'tenant'}});r=summarize(g);self.assertEqual(r['n_eligible'],2);self.assertEqual(r['axes']['inventory']['mean_pairwise'],.5);self.assertIsNone(r['axes']['relation']['mean_pairwise'])
 def test_missing_not_diversity(self):
  b=cand('b',[]);b['audit']['fields']='fail';r=summarize(group([cand(),b]));self.assertEqual(r['n_eligible'],1);self.assertIsNone(r['axes']['inventory']['mean_pairwise'])
 def test_inconsistent_pass(self):
  b=cand('b',[]);self.assertEqual(eligibility(b,S,{'A':'landlord'})['state'],'unverified')
 def test_unknown_read(self):
  b=cand('b');b['complete']=False;self.assertIsNone(pair(cand(),b)['local_pattern']);self.assertEqual(eligibility(b,S,{'A':'landlord'})['state'],'unverified')
 def test_value_failure(self):
  b=cand('b');b['audit']['values']='fail';self.assertEqual(eligibility(b,S,{'A':'landlord'})['state'],'rejected')
 def test_damage(self):
  b=cand('b');b['damage']={'A':'clipped'};self.assertEqual(eligibility(b,S,{'A':'landlord'})['state'],'rejected')
 def test_no_audit(self):
  b=cand('b');del b['damage'];self.assertEqual(eligibility(b,S,{'A':'landlord'})['state'],'unverified')
 def test_fixed_input_guard(self):
  b=cand('b');b['input_id']='other';self.assertRaises(ValueError,summarize,group([cand(),b],contracts={'fixed':{'A':'landlord'},'other':{'A':'landlord'}}))
 def test_optional_anchor(self):
  b=cand('b');b['components'][0]['anchors']['name.label']=[0,10,10,20];r=pair(cand(),b);self.assertAlmostEqual(r['local_pattern'],1/3);self.assertEqual(eligibility(b,S,{'A':'landlord'})['state'],'eligible')
 def test_bad_bbox(self):
  b=cand();b['components'][0]['anchors']['name.value']=[0,0,90,10];self.assertRaises(ValueError,component_map,b)
 def test_aggregation_duplicates(self):
  a=cand();b=cand('b');d=cand('c',[card(x=30)]);r=summarize(group([a,b,d]));self.assertAlmostEqual(r['axes']['placement']['mean_pairwise'],2/3);self.assertAlmostEqual(r['axes']['placement']['mean_nearest'],1/3);self.assertAlmostEqual(r['axes']['placement']['exact_duplicate_fraction'],2/3)
 def test_symmetry(self):
  a=cand(cards=[card(),card('B',25)]);b=cand('b',[card('A',25),card('B')]);r=pair(a,b);s=pair(b,a);self.assertEqual([r[k] for k in ('inventory','local_pattern','placement','relation')],[s[k] for k in ('inventory','local_pattern','placement','relation')])
 def test_page_reorder(self):
  a=cand(cards=[card(),card('B',25)]);b=copy.deepcopy(a);b['page_count']=2;b['components'][1]['page']=2;r=pair(a,b);self.assertEqual(r['placement'],.5);self.assertEqual(r['relation'],1)
if __name__=='__main__':unittest.main()
