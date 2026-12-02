"""Experimental conservative M4 usability score; never silently turn unknown into observed damage."""

def effective_score(top, geo, defects, *, inventory_complete):
    ids=set(top['tables']) | set(geo['tables'])
    if not set(defects)<=ids: raise ValueError('defect outside declared table inventory')
    out={}
    for k in sorted(ids):
        t=top['tables'].get(k,{}).get('score'); g=geo['tables'].get(k,{}).get('score')
        if k in defects:
            reason=defects[k]
            if not isinstance(reason,str) or not reason.strip(): raise ValueError('defect needs visual evidence')
            status='confirmed_damage'; et=eg=0.0
        elif top['tables'].get(k,{}).get('status') in ('missing','extra'):
            status=top['tables'][k]['status']; et=eg=0.0; reason='inventory mismatch'
        else:
            status='reader_unknown' if t is None else 'geometry_unknown' if g is None else 'compared'
            et=t;eg=g;reason=None
        out[k]={'status':status,'evidence':reason,'raw_topology':t,'raw_geometry':g,'topology':et,'geometry':eg}
    n=len(out)
    def aggregate(key):
        v=[x[key] for x in out.values()]; known=[x for x in v if x is not None]
        return {'score':sum(known)/n if n else None,'upper':(sum(known)+(n-len(known)))/n if n else None,'coverage':len(known)/n if n else None,'unknown':n-len(known)}
    return {'topology':aggregate('topology'),'geometry':aggregate('geometry'),'tables':out,'table_count':n,'scope':'closed_inventory' if inventory_complete else 'declared_partial_scope','validated':False,'confirmed_damage_count':len(defects),'policy':'zero credit for confirmed structurally damaged/missing regions; unknown gets zero credit in conservative score but remains unknown; equal region weights, not calibrated'}
