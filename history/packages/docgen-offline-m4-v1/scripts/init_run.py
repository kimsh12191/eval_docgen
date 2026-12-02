import argparse,json,shutil,hashlib
from pathlib import Path
def main():
 p=argparse.ArgumentParser();p.add_argument('--input',default='input');p.add_argument('--run',required=True);a=p.parse_args()
 src=Path(a.input);out=Path(a.run)
 files=sorted(x for x in src.iterdir() if x.is_file() and x.suffix.lower() in ('.png','.jpg','.jpeg','.webp'))
 if not files:raise SystemExit('no input images')
 out.mkdir(parents=True,exist_ok=False);cases=[]
 for i,x in enumerate(files,1):
  ident=f'doc_{i:03}';d=out/ident;d.mkdir();dest=d/('original'+x.suffix.lower());shutil.copyfile(x,dest)
  cases.append({'id':ident,'source_name':x.name,'original':dest.relative_to(out).as_posix(),'source_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'generated':ident+'/generated.png','html':ident+'/generated.html','scores':ident+'/scores.json','status':'pending'})
 (out/'experiment.json').write_text(json.dumps({'cases':cases,'intent':'reproduce','generator_model':'record exact model','reader_model':'record exact model'},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
