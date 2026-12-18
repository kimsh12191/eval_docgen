from astra_eval.core.vision import OCR, observe
import sys
o=OCR()
for s in sys.argv[1:]:
    for side in ['src','gen']:
        p=observe('../html_docgen_eval/dataset_research/'+side+'/E'+s+'/p01.png',1,o)
        print(s,side,len(p['words']),p['error'],len(p['blocks']))
        for r in p['blocks'][:14]:
            if r['cells'] or len(p['blocks'])<9:print(r['box'],len(r['cells']),' '.join(a['text'] for a in r['labels'])[:90])
o.close()
