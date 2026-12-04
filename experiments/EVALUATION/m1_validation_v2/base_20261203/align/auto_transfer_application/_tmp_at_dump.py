import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
print({k:d[k] for k in d if not isinstance(d[k],list)})
ev={e['id']:e for e in d['evidence']}
for k in ['blocks','entities','record_groups','records']:
  for x in d[k]: print(k,json.dumps(x,ensure_ascii=False))
for f in d['fields']:
  o=f['observation'];i=f['interpretation']
  print('F',f['id'],repr(o['label']),'|',o['state'],repr(o['value']),'| blk',o['block_id'],'rec',o['record_id'],o['control'],'| own',i['owner_id'],i['status'],i['semantic_name'],o['value_evidence_ids'],o['value_locations'][:1] if o['value_locations'] else None)
print('EXCL',json.dumps(d['exclusions'],ensure_ascii=False));print('UNC',json.dumps(d['uncertainties'],ensure_ascii=False))
