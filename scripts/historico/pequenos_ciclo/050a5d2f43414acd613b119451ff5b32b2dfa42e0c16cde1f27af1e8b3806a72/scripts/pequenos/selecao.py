"""Deterministic predeclared coverage shortlists, never final-set selection."""
def shortlist(rows,count):
    candidates={r['id']:r for r in rows if r['id']!='k1'}
    ordered=sorted(candidates.values(),key=lambda r:(-r['covered'],r['proposals'],r['id']))
    selected=[]
    if ordered:selected.append(ordered[0]['id'])
    remaining=[r for r in ordered if r['id'] not in selected]
    if remaining and count>1:selected.append(min(remaining,key=lambda r:(-r['small'],r['proposals'],r['id']))['id'])
    selected.extend(r['id'] for r in ordered if r['id'] not in selected)
    return selected[:count]
