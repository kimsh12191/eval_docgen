import json
E_ = '../..'
contract = json.load(open('contract.json', encoding='utf-8'))
html = json.load(open('html_analysis.json', encoding='utf-8'))
hkeys = {f['declared_key']: f for f in html['fields'] if f['declared_key']}


def dump(o, fn):
    json.dump(o, open(fn, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


L0 = 'line0'   # first visible line
RS = 'rest'    # remaining visible lines joined by space
L1 = 'line1'
ALL = 'all'

ITEM5 = ['description', 'model', 'quantity', 'unit_price', 'amount']
ITEM4NM = ['description', 'quantity', 'unit_price', 'amount']          # no model line at all
ITEM4C = [[('description', L0), ('model', L1)], 'quantity', 'unit_price', 'amount']  # description+model in one cell

# top-level maps: cand field id -> [(canonical, part)]
def top(pairs):
    return {k: ([(v, ALL)] if isinstance(v, str) else v) for k, v in pairs.items()}


CFG = {}
CFG['D59WMY'] = dict(top=top({
    'F1': [('shipper.name', L0), ('shipper.address', RS)], 'F2': [('consignee.name', L0), ('consignee.address', RS)],
    'F3': 'notify', 'F4': 'final_destination', 'F5': 'port_of_loading', 'F6': 'sailing_date', 'F7': 'carrier',
    'F8': [('invoice_no', L0), ('invoice_date', L1)], 'F9': 'lc_no_date', 'F10': 'lc_issuing_bank',
    'F11': 'terms.delivery', 'F12': 'terms.payment', 'F13': 'origin', 'F14': 'EXTRA:contract_no', 'F15': 'marks',
    'F36': 'price_term', 'F37': 'total_quantity', 'F38': 'total_amount', 'F39': 'signed_by', 'F40': 'signer'}),
    items=('F16', 'F35', ITEM5))
CFG['D7DJDV'] = dict(top=top({
    'F1': 'shipper.name', 'F2': 'shipper.address', 'F3': 'consignee.name', 'F4': 'consignee.address', 'F5': 'notify',
    'F6': 'port_of_loading', 'F7': 'final_destination', 'F8': 'carrier', 'F9': 'sailing_date', 'F10': 'invoice_no', 'F11': 'invoice_date',
    'F12': 'lc_no_date', 'F13': 'lc_issuing_bank', 'F14': 'terms.delivery', 'F15': 'terms.payment', 'F16': 'origin',
    'F17': 'EXTRA:contract_no', 'F18': 'marks', 'F39': 'price_term', 'F40': 'total_quantity', 'F41': 'total_amount',
    'F42': 'signed_by', 'F43': 'signer'}), items=('F19', 'F38', ITEM5))
CFG['D95ZSB'] = dict(top=top({
    'F1': [('consignee.name', L0), ('consignee.address', RS)], 'F2': [('shipper.name', L0), ('shipper.address', RS)],
    'F3': 'notify', 'F4': 'port_of_loading', 'F5': 'final_destination', 'F6': 'carrier', 'F7': 'sailing_date',
    'F8': [('invoice_no', L0), ('invoice_date', L1)], 'F9': 'lc_no_date', 'F10': 'lc_issuing_bank',
    'F11': 'terms.delivery', 'F12': 'terms.payment', 'F13': 'origin', 'F14': 'EXTRA:contract_no', 'F15': 'marks',
    'F16': 'price_term', 'F33': 'total_quantity', 'F34': 'total_amount', 'F35': 'signed_by', 'F36': 'signer'}),
    items=('F17', 'F32', ITEM4C))
CFG['DCKGYE'] = dict(top=top({
    'F1': [('shipper.name', L0), ('shipper.address', RS)], 'F2': [('consignee.name', L0), ('consignee.address', RS)],
    'F3': 'notify', 'F4': 'port_of_loading', 'F5': 'final_destination', 'F6': [('invoice_no', L0), ('invoice_date', L1)],
    'F7': 'lc_no_date', 'F8': 'lc_issuing_bank', 'F9': 'terms.delivery', 'F10': 'origin', 'F11': 'marks', 'F12': 'price_term',
    'F29': 'total_quantity', 'F30': 'total_amount', 'F31': 'signed_by', 'F32': 'signer'}), items=('F13', 'F28', ITEM4NM))
CFG['DG9PUA'] = dict(top=top({
    'F1': 'shipper.name', 'F2': 'shipper.address', 'F3': 'consignee.name', 'F4': 'consignee.address', 'F5': 'notify',
    'F6': 'port_of_loading', 'F7': 'final_destination', 'F8': 'carrier', 'F9': 'sailing_date', 'F10': 'invoice_no', 'F11': 'invoice_date',
    'F12': 'lc_no_date', 'F13': 'lc_issuing_bank', 'F14': 'terms.delivery', 'F15': 'terms.payment', 'F16': 'origin',
    'F17': 'EXTRA:contract_no', 'F18': 'marks', 'F19': 'price_term', 'F40': 'total_quantity', 'F41': 'total_amount',
    'F42': 'signed_by', 'F43': 'signer'}), items=('F20', 'F39', ITEM5))
CFG['DWPXS3'] = dict(top=top({
    'F1': 'shipper.name', 'F2': 'shipper.address', 'F3': 'consignee.name', 'F4': 'consignee.address', 'F5': 'notify',
    'F6': 'port_of_loading', 'F7': 'final_destination', 'F8': 'carrier', 'F9': 'sailing_date', 'F10': 'invoice_no', 'F11': 'invoice_date',
    'F12': 'lc_no_date', 'F13': 'lc_issuing_bank', 'F14': 'terms.delivery', 'F15': 'terms.payment', 'F16': 'origin',
    'F17': 'EXTRA:contract_no', 'F18': 'marks', 'F19': 'price_term', 'F40': 'total_quantity', 'F41': 'total_amount',
    'F42': 'signed_by', 'F43': 'signer'}), items=('F20', 'F39', ITEM5))
CFG['DYRCE8'] = dict(top=top({
    'F1': 'shipper.name', 'F2': 'shipper.address', 'F3': 'consignee.name', 'F4': 'consignee.address', 'F5': 'notify',
    'F6': 'port_of_loading', 'F7': 'final_destination', 'F8': 'carrier', 'F9': 'sailing_date', 'F10': 'invoice_no', 'F11': 'invoice_date',
    'F12': 'lc_no_date', 'F13': 'lc_issuing_bank', 'F14': 'terms.delivery', 'F15': 'terms.payment', 'F16': 'origin',
    'F17': 'marks', 'F18': 'price_term', 'F35': 'total_quantity', 'F36': 'total_amount', 'F37': 'signed_by', 'F38': 'signer'}),
    items=('F19', 'F34', ITEM4C))

ROLE_KW = [('consignee', 'consignee'), ('shipper', 'shipper'), ('signed by', 'signatory')]


def classify(txt):
    t = (txt or '').lower()
    for k, v in ROLE_KW:
        if k in t:
            return v
    return None


def split_part(val, part):
    lines = [x for x in val.split('\n')]
    if part == ALL:
        return val
    if part == L0:
        return lines[0].strip()
    if part == L1:
        return lines[1].strip() if len(lines) > 1 else None
    if part == RS:
        return ' '.join(x.strip() for x in lines[1:])
    raise ValueError(part)


def inside(a, b):
    return a[0] >= b[0] - 0.003 and a[1] >= b[1] - 0.003 and a[2] <= b[2] + 0.003 and a[3] <= b[3] + 0.003


def build(cid):
    d = json.load(open('%s/reads/%s.json' % (E_, cid), encoding='utf-8'))
    ev = {e['id']: e for e in d['evidence']}
    ents = {e['id']: e for e in d['entities']}
    fl = {f['id']: f for f in d['fields']}
    cfg = CFG[cid]
    # record order: by min y of its fields
    recs = {}
    for f in d['fields']:
        r = f['observation']['record_id']
        if r:
            recs.setdefault(r, []).append(f['observation']['value_locations'][0]['bbox'][1])
    order = sorted(recs, key=lambda r: min(recs[r]))
    ridx = {r: i for i, r in enumerate(order)}
    # item mapping
    first, last, seq = cfg['items']
    fnums = [int(x[1:]) for x in fl]
    mapping = dict(cfg['top'])
    ids_items = ['F%d' % i for i in range(int(first[1:]), int(last[1:]) + 1)]
    byrec = {}
    for fid in ids_items:
        byrec.setdefault(fl[fid]['observation']['record_id'], []).append(fid)
    assert sorted(byrec) == sorted(order), (cid, byrec.keys(), order)
    for r, fids in byrec.items():
        assert len(fids) == len(seq), (cid, r, fids)
        # order by field id (positional)
        for fid, s in zip(fids, seq):
            for nm, part in ([(s, ALL)] if isinstance(s, str) else s):
                mapping.setdefault(fid, []).append(('items.%d.%s' % (ridx[r], nm), part))
    mapped = set(mapping)
    unmapped = [f for f in fl if f not in mapped]
    assert not unmapped, (cid, unmapped)
    facts, relations, emap, rmap, htmlmap, extras = [], [], [], [], [], []
    canon_seen = set()
    for fid in fl:
        f = fl[fid]
        o = f['observation']
        it = f['interpretation']
        for canon, part in mapping[fid]:
            is_extra = canon.startswith('EXTRA:')
            cname = canon[6:] if is_extra else canon
            val = o['value']
            if o['state'] == 'filled':
                val = split_part(o['value'], part)
            bbox = o['value_locations'][0]['bbox']
            page = o['value_locations'][0]['page']
            evs = sorted(set(o['value_evidence_ids'] + o['label_evidence_ids'] + o['context_evidence_ids']))
            estr = '%s:%s value=%s label=%s context=%s%s' % (cid, fid, ','.join(o['value_evidence_ids']), ','.join(o['label_evidence_ids']) or '-',
                                                              ','.join(o['context_evidence_ids']) or '-',
                                                              '' if part == ALL else '; visible-line split (%s) of a combined cell, enclosing box of the cell' % part)
            facts.append({'id': cname, 'state': o['state'], 'value': val, 'page': page, 'bbox': bbox, 'evidence': estr})
            canon_seen.add(cname)
            gk = canon.replace('EXTRA:', '')
            gen = 'items.*.' + canon.split('.')[2] if canon.startswith('items.') else canon
            emap.append({'canonical_id': cname if not canon.startswith('items.') else canon, 'contract_pattern': ('extra (not in contract)' if is_extra else gen),
                         'source_field_ids': [], 'candidate_field_ids': [fid], 'status': 'extra' if is_extra else 'matched',
                         'source_evidence_ids': [], 'candidate_evidence_ids': evs,
                         'basis': 'candidate label "%s" / block "%s" / semantic "%s"%s' % (o['label'], o['block_id'], it['semantic_name'],
                                                                                         '' if part == ALL else '; value split by visible line (%s)' % part),
                         'alternatives': [], 'split': part})
            # relation
            rule = None
            if cname in ('shipper.name', 'shipper.address', 'consignee.name', 'consignee.address', 'signed_by', 'signer'):
                rule = cname + '.role'
            elif cname.startswith('items.'):
                rule = 'item.%s.owner' % cname.split('.')[2]
            if rule:
                if cname.startswith('items.'):
                    rr = o['record_id']
                    state = 'observed' if rr else 'unreadable'
                    tgt = 'items.%d' % ridx[rr] if rr else None
                    basis = 'record %s boundary evidence %s' % (rr, ','.join(next(r for r in d['records'] if r['id'] == rr)['evidence_ids']))
                    owner = rr
                    actual = 'item record %s (visual row %d)' % (rr, ridx[rr])
                else:
                    tgt = None
                    owner = it['owner_id']
                    txt = ents[owner]['interpretation']['role'] if owner in ents else None
                    tgt = classify(txt)
                    src_of = 'entity %s' % owner
                    if not tgt:
                        labtxt = ' '.join(ev[x]['text'] for x in o['label_evidence_ids'])
                        tgt = classify(labtxt)
                        src_of = 'label ' + ','.join(o['label_evidence_ids'])
                    if not tgt:
                        ctxtxt = ' '.join(ev[x]['text'] for x in o['context_evidence_ids'])
                        tgt = classify(ctxtxt)
                        src_of = 'context text ' + ','.join(o['context_evidence_ids'])
                    if not tgt:
                        # label contained in the context containment box
                        found = set()
                        for x in o['context_evidence_ids']:
                            for e in d['evidence']:
                                if e['kind'] in ('label', 'heading') and inside(e['bbox'], ev[x]['bbox']):
                                    c2 = classify(e['text'])
                                    if c2:
                                        found.add((c2, e['id']))
                        roles = {a for a, b in found}
                        if len(roles) == 1:
                            tgt = roles.pop()
                            src_of = 'label(s) %s inside containment %s' % (','.join(sorted(b for a, b in found)), ','.join(o['context_evidence_ids']))
                    # honour reader's explicit unknown
                    if it['status'] == 'unknown' or not tgt:
                        state, tgt = 'unreadable', None
                        basis = 'owner not resolved in candidate observation (%s)' % (it.get('reason') or 'no label/context evidence')
                    else:
                        state = 'observed'
                        basis = src_of
                    actual = tgt
                relations.append({'rule_id': rule, 'field_id': cname, 'state': state, 'target': tgt,
                                  **({'page': page, 'bbox': bbox, 'evidence': estr + '; role/owner basis: ' + basis} if state == 'observed' else {})})
                rmap.append({'rule_id': rule, 'candidate_field_id': fid, 'canonical_field_id': cname, 'candidate_owner_id': owner,
                             'actual_role': actual, 'canonical_actual_target': tgt, 'candidate_evidence_ids': evs,
                             'status': 'observed' if state == 'observed' else 'unreadable', 'shared_evidence': True, 'basis': basis})
            if not is_extra and gk in hkeys or (gk.startswith('items.') and ('items.0.' + gk.split('.')[2]) in hkeys):
                hk = gk if gk in hkeys else 'items.0.' + gk.split('.')[2]
                htmlmap.append({'declared_key': hk, 'declared_value_in_template': hkeys[hk]['declared_value'], 'code_refs': hkeys[hk]['code_refs'],
                                'candidate_field_id': fid, 'actual_candidate_meaning': it['semantic_name'], 'canonical_id': cname,
                                'candidate_evidence_ids': evs, 'conflict': None})
    # missing contract fields
    present_generic = set()
    for fx in facts:
        present_generic.add(fx['id'] if not fx['id'].startswith('items.') else 'items.*.' + fx['id'].split('.')[2])
    missing = []
    for f in contract['fields']:
        if f['id'] not in present_generic:
            missing.append(f['id'])
            emap.append({'canonical_id': f['id'], 'contract_pattern': f['id'], 'source_field_ids': [], 'candidate_field_ids': [], 'status': 'missing',
                         'source_evidence_ids': [], 'candidate_evidence_ids': [],
                         'basis': 'no field with this wording/role in the candidate observation (inventory_complete=%s)' % d['inventory_complete'], 'alternatives': []})
    # relation completeness
    unread = [r for r in relations if r['state'] != 'observed']
    rel_complete = (not unread) and d['inventory_complete'] and d['interpretation_complete']
    complete = d['inventory_complete']
    unresolved = [{'id': u.get('affected_ids'), 'reason': u['reason']} for u in d['uncertainties']]
    for r in unread:
        unresolved.append({'id': r['field_id'], 'reason': 'relation owner unreadable: ' + str(r['rule_id'])})
    observed = {'schema_version': 'docgen-semantic-v1', 'input_id': 'commercial_invoice', 'document_id': cid, 'complete': complete, 'page_count': 1,
                'facts': facts, 'relations_complete': rel_complete, 'relations': relations}
    alignment = {'schema_version': 'docgen-semantic-alignment-v1', 'source_document_id': 'DLBKLW', 'candidate_document_id': cid,
                 'element_mappings': emap, 'relation_mappings': rmap, 'html_binding_mappings': htmlmap, 'unresolved': unresolved,
                 'adapter_limitations': ['Combined cells (name+address, invoice no+date, description+MODEL) were split by their visible line breaks; split facts share the enclosing box of the cell.',
                                         'Relation and element checks share the same observation evidence (shared_evidence=true); not independent confirmations.',
                                         'Candidate observations contain no explicit owner entities for several blocks; roles come from block label text / containment of the label.']}
    dump(observed, 'observed_%s.json' % cid)
    dump(alignment, 'alignment_%s.json' % cid)
    n_extra = [f['id'] for f in facts if f['id'] in ('contract_no',)]
    return dict(id=cid, complete=complete, rel_complete=rel_complete, facts=len(facts), missing=missing, extras=n_extra, unread=[r['field_id'] for r in unread],
                records=len(order))


if __name__ == '__main__':
    out = []
    for cid in CFG:
        out.append(build(cid))
        print(out[-1])
    dump(out, '_tmp_ci_summary.json')
