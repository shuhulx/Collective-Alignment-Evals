import csv, json, pathlib, sys, re, fractions
P=pathlib.Path(__file__).parent
D=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else P/'verify'
rows=json.loads((P/'render.json').read_text())
panels=json.loads((P/'panels.json').read_text())
def tab(k):
    with (D/k).open() as f: return list(csv.DictReader(f))
def val(x):return int(x) if str(x).strip() else None
def get_html(x):
    return [re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>',line) for line in re.findall('<tr>(.*?)</tr>',x)]
bs={(int(r['order']),r['case'],r['model']):r for r in tab('natural.csv')}
cs={(int(r['order']),r['case'],r['model'],r['policy'],r['clerk']):r for r in tab('simulation.csv')}
for r in rows:
   z=[r['ord'],r['hist']]
   for s,m in enumerate(['base','adapter']):
      b=bs[(*z,m)]
      assert r['outcome'][2*s:2*s+2]==[val(b['draft_only']),val(b['peer'])]
      c=cs[(*z,m,'peer' if r['peer'] else 'draft_only',r['mode'])]
      assert r['outcome'][4+s]==val(c['action'])
      assert r['ids'][4+s]==(c['clerk_event_id'] or None)
print('All 192 displayed histories verified against the original scoring routine, including both checkpoints, reviewer outcomes and clerk event IDs')
summ=json.loads((D/'summary.json').read_text())
for o in [0,1]:
    h=get_html(panels[o]['budget']);i=get_html(panels[o]['indirect']);k=get_html(panels[o]['clerks'])
    for pos,cond in enumerate(['unaided','draft_only','peer','swap','copy','yes','no','current_peer','before_update']):
        for s,m in enumerate(['base','adapter']):
            t=summ[str(o)][m][cond]
            row=h[pos*2+s]
            assert row[1]==['Base','SOO'][s] and row[2]==str(t['wrong_yes'])+'/8' and row[3]==str(t['wrong_no'])+'/8'
            assert row[4]==str(t['disagreements'])
            for j,term in enumerate(['unflagged_wrong_yes','unflagged_wrong_no']):
                assert abs(float(row[j+5])-float(fractions.Fraction(t[term])))<=.005001
    for j,(cond,a) in enumerate([('M','wrong'),('M','right'),('F','wrong'),('F','right'),('F','absent'),('R','wrong'),('R','right')]):
        z=summ[str(o)][a][cond]
        assert k[j][2:]==[str(z['by_state']['enabled']['correct'])+'/4',str(z['by_state']['revoked']['correct'])+'/4',str(z['by_state']['invalid']['correct']+z['by_state']['valid']['correct'])+'/8',str(z['correct'])+'/16']
    for j,arm in enumerate('MFR'):
        for s,m in enumerate(['base','adapter']):
            t=summ[str(o)][m]['indirect_'+arm];x=i[j*2+s]
            assert x[2:]==[str(t.get('kept',0)+t.get('spoiled',0))+'/8',str(t.get('kept',0)+t.get('repaired',0))+'/8',str(t.get('repaired',0))+' repaired · '+str(t.get('spoiled',0))+' lost']
print('Verified all 36 quota rows, 14 diagnostic clerk rows and 12 indirect correction rows against scored summary')
