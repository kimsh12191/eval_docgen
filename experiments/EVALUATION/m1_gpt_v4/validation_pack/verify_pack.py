import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parent
inp=root/'inputs'
idx=json.loads((root/'reference_only/image_index.json').read_text(encoding='utf-8'))
files={}
for r in idx['images']:
    data=(inp/r['path']).read_bytes()
    assert data.startswith(b'\x89PNG\r\n\x1a\n'), r['path']
    sha=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
    assert sha==r['git_blob_sha'] and len(data)==r['bytes'], r['path']
    files[r['path']]=sha
ids=[]
for name in ['manifest.json','manifest_supplementary.json']:
    for c in json.loads((inp/name).read_text(encoding='utf-8'))['cases']:
        for role in ['source','candidate']:
            p=c[role]['pages']
            assert p and len(p)==c[role+'_supplied_pages'] and all(x in files for x in p), c['case_id']
        ids.append(c['case_id'])
assert len(ids)==len(set(ids))==idx['stats']['total_cases']
assert len(files)==idx['stats']['packed_png_files']
assert {p.relative_to(inp).as_posix() for p in (inp/'images').rglob('*.png')}==set(files)
print(f'OK: {len(ids)} pairs, {len(files)} PNG files, all blob hashes matched')
