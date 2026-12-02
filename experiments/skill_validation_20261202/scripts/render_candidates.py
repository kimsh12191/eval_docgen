"""candidates/*/*.html 을 PNG로 렌더한다(생성 파이프라인 역할; 평가기는 HTML을 실행하지 않는다). 쪽 수 기록."""
import json, glob, os, subprocess
ROOT = os.path.abspath('datasets/validation_20261202')
jobs = []
for h in sorted(glob.glob(f'{ROOT}/candidates/*/*.html')):
    form = h.split('/')[-2]
    jobs.append({'html': h, 'png': h[:-5] + '.png', 'w': 1123 if form == 'building_register' else 794})
json.dump(jobs, open('/tmp/jobs_c.json', 'w'))
env = dict(os.environ, NODE_PATH=subprocess.check_output(['npm', 'root', '-g'], text=True).strip())
print(subprocess.run(['node', 'experiments/skill_validation_20261202/scripts/shot.js', '/tmp/jobs_c.json'], env=env, capture_output=True, text=True).stdout)
from PIL import Image
for j in jobs:
    print(os.path.relpath(j['png'], ROOT), Image.open(j['png']).size)
