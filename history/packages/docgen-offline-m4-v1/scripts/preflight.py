import argparse,json,sys
from render import browser_path
p=argparse.ArgumentParser();p.add_argument('--chromium');p.add_argument('--evaluation-only',action='store_true');a=p.parse_args()
r={'python':sys.version.split()[0],'dependencies':'stdlib only','vision':'verify actual image input to configured model'}
if sys.version_info<(3,10):raise SystemExit('Python 3.10+ required')
try:r['chromium']=browser_path(a.chromium)
except Exception as e:
 r['chromium_error']=str(e);print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(0 if a.evaluation_only else 1)
print(json.dumps(r,ensure_ascii=False,indent=2))
