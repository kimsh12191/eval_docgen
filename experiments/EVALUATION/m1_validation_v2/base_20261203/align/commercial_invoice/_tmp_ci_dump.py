import json,sys
d=json.load(open('reads/%s.json'%sys.argv[1],encoding='utf-8'))
print({k:d[k] for k in ['document_id','page_count','inventory_complete','interpretation_complete']})
ev={e['id']:e for e in d['evidence']}
print('BLOCKS')
for b in d['blocks']: print(b['id'],b['parent_id'],repr(b['heading']),b['evidence_ids'])
print('ENT')
for e in d['entities']: print(e['id'],e['block_id'],e['interpretation']['role'],e['interpretation']['status'],e['interpretation'].get('reason'))
print('GROUPS')
for g in d['record_groups']: print(json.dumps(g,ensure_ascii=False))
print('RECORDS')
for g in d['records']: print(json.dumps(g,ensure_ascii=False))
print('FIELDS')
for f in d['fields']:
  o=f['observation'];i=f['interpretation']
  print(f['id'],'|',o['label'],'|',o['block_id'],o['record_id'],o['state'],repr(o['value']),[q['text'] for q in o['qualifiers']],o['value_evidence_ids'],o['value_locations'][0]['bbox'] if o['value_locations'] else None,'|',i['semantic_name'],i['owner_id'],i['status'],i.get('reason') if i['status']!='resolved' else '')
print('EXCL',json.dumps(d['exclusions'],ensure_ascii=False))
print('UNC',json.dumps(d['uncertainties'],ensure_ascii=False))
