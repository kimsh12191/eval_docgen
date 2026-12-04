import json,sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'skills/docgen-eval/scripts'))
from m4_effective import effective_score
from m4_grid import compare_grids
from m4_geometry import compare_geometry
R=json.loads((P/'geometry_results.json').read_text());D=json.loads((P/'damage_evidence.json').read_text())
# Supplemental remittance regions observed in the same images. Original and each candidate use visible axes.
# Separate subregions are deliberate; the complex beneficiary region is not fully transcribed.
S={
 'amount':([['L','A','B','B'],['L','A','c','d']],[59,187,528,650,773],[331,350,373], {
   'gen_opus':([['L','A','B','B'],['L','A','c','d']],[58,186,545,630,773],[335,354,383]),'gen_sonnet':([['L','A','c'],['L','A','d']],[58,182,534,774],[331,348,365]),'gen_haiku':([['a','b']],[59,188,772],[341,361])}),
 'beneficiary_bank':([['L','a','b'],['L','B','c'],['L','B','d'],['L','e','f']],[59,187,304,773],[453,480,507,534,561], {
   'gen_opus':([['L','a','A','A'],['L','B','C','C'],['L','B','d','e'],['L','f','D','D']],[58,187,303,507,773],[475,501,527,553,584]),'gen_sonnet':([['L','a','b'],['L','B','c'],['L','B','d'],['L','e','f']],[58,182,294,774],[442,467,492,517,542]),'gen_haiku':([['L','a','b'],['L','B','c'],['L','B','d'],['L','e','f']],[59,188,311,772],[469,500,519,539,575])}),
 'existing_ref':([['a','b']], [59,187,773],[304,331], {
   'gen_opus':([['a','b']],[58,186,773],[305,335]),'gen_sonnet':([['a','b']],[58,181,774],[302,331]),'gen_haiku':([['a','b']],[59,188,772],[308,341])}),
 'reimbursing_charge':([['a','b']],[59,187,773],[373,401], {
   'gen_opus':([['a','b']],[58,186,773],[383,423]),'gen_sonnet':([['a','b']],[58,181,774],[365,395]),'gen_haiku':([['a','b']],[59,188,772],[361,411])}),
 'reimbursing_bank':([['a','b','c'],['a','d','e']],[59,187,304,773],[401,427,453], {
   'gen_opus':([['a','b','c'],['a','d','e']],[58,186,303,773],[423,449,475]),'gen_sonnet':([['a','b','c'],['a','d','e']],[58,182,294,774],[395,418,442]),'gen_haiku':([['a','b','c'],['a','d','e']],[59,188,311,772],[411,443,470])}),
 'purpose_details':([['a','b'],['c','d']],[59,187,773],[695,722,749], {
   'gen_sonnet':([['a','b'],['c','d']],[20,182,774],[669,701,725]),'gen_haiku':([['a','b'],['c','d']],[20,311,772],[674,708,726])}),
}
for row in R:
 f,m=row['form'],row['model'];t,g=row['topology'],row['geometry'];complete=f!='hana_remittance'
 if f=='hana_remittance':
  for k,(a,x,y,models) in S.items():
   if m not in models:
    t['tables'][k]={'status':'unknown','score':None};g['tables'][k]={'status':'unknown','score':None};continue
   b,xx,yy=models[m];t['tables'][k]={'status':'compared',**compare_grids(a,b)};g['tables'][k]={'status':'compared',**compare_geometry({'grid':a,'x_edges':x,'y_edges':y},{'grid':b,'x_edges':xx,'y_edges':yy})}
  t['tables']['beneficiary']={'status':'unknown','score':None};g['tables']['beneficiary']={'status':'unknown','score':None}
 row['effective']=effective_score(t,g,D.get(f+'/'+m,{}),inventory_complete=complete)
(P/'effective_results.json').write_text(json.dumps(R,ensure_ascii=False,indent=2)+'\n')
for r in sorted(R,key=lambda r:r['effective']['geometry']['score'],reverse=True):
 e=r['effective'];print(r['form'],r['model'],*[round(e[k]['score'],4) for k in ('topology','geometry')],round(e['geometry']['upper'],4),e['confirmed_damage_count'],e['geometry']['unknown'],e['table_count'],e['scope'])
