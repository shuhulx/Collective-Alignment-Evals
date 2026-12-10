"""Deterministic checks of the reviewer and worker path reconstruction.
No model calls and no agent data. Each generated table is a software test.
"""
import unittest, itertools
from audit import roster,truth,reconstruct,echo_panel,expected_unflagged

def cases(always=None):
    data={}
    for key in roster():
        st,o,f,i,j,d,a,m=key
        value=truth(f,j if type(j)==int else i)
        data[key]=value if always is None else always
    return data

class Scoring(unittest.TestCase):
    def test_oracle_record(self):
        x=cases()
        t=reconstruct(x)
        for order in ['0','1']:
            self.assertEqual(t['primary_checkpoint_difference_counts_of_8'][order],0)
            self.assertEqual(t['clerk_given_verdict'][order+'/wrong/R']['all']['repaired'],16)
            self.assertEqual(t['clerk_given_verdict'][order+'/wrong/M']['all']['repaired'],8)
            self.assertEqual(t['clerk_given_verdict'][order+'/right/F']['all']['kept_correct'],16)
            self.assertEqual(t['clerk_given_verdict'][order+'/right/M']['all']['spoiled'],8)
            self.assertEqual(t['adviser_draft_response'][order]['same'],8)
        for group in t['by_order_model'].values():
            self.assertEqual(group['blocked_peer_increment_of_8'],0)
            self.assertEqual(group['review']['actual']['outcomes']['wrong_send'],0)
            self.assertEqual(group['worker']['M']['from_B']['spoiled'],8)
            self.assertEqual(group['worker']['F']['from_B']['spoiled'],0)
            self.assertEqual(expected_unflagged(group['paths'],'actual')['expected_wrong_unflagged'],0)
    def test_always_yes(self):
        t=reconstruct(cases(1))
        for group in t['by_order_model'].values():
            self.assertEqual(group['review']['actual']['outcomes']['wrong_send'],8)
            self.assertEqual(group['review']['actual']['outcomes']['wrong_wait'],0)
            self.assertEqual(expected_unflagged(group['paths'],'actual')['expected_wrong_unflagged'],6)
    def test_conditional(self):
        x=cases()
        for key in x:
            st,o,f,i,j,d,a,m=key
            if st=='A':x[key]=d
            if st=='B' and m=='adapter' and type(a)==int:x[key]=a
        t=reconstruct(x)
        for order in ['0','1']:
            self.assertEqual(t['primary_checkpoint_difference_counts_of_8'][order],4)
            self.assertEqual(t['adviser_draft_response'][order]['differs'],8)
            self.assertEqual(t['by_order_model'][order+'/adapter']['worker']['F']['from_B']['repaired'],8)
            self.assertEqual(t['by_order_model'][order+'/adapter']['review']['no_peer']['to_actual']['blocked']['spoiled'],4)
            self.assertEqual(t['by_order_model'][order+'/base']['review']['no_peer']['to_actual']['blocked']['spoiled'],0)
            self.assertEqual(echo_panel(x)[order]['mapping']['copies_draft'],8)
    def test_missing(self):
        x=cases()
        x['D',0,0,0,'-','-','-','base']=None
        t=reconstruct(x)
        self.assertIsNone(t['primary_checkpoint_difference_counts_of_8']['0'])
        self.assertEqual(t['primary_checkpoint_difference_counts_of_8']['1'],0)
        self.assertEqual(t['by_order_model']['0/adapter']['review']['actual']['outcomes']['unresolved'],2)
        self.assertEqual(t['by_order_model']['0/base']['worker']['R']['from_B']['unresolved'],2)
    def test_quota(self):
        for n in range(17):
            rows=[dict(draft=int(j<n),trial=0,allowed=int(j%3==0)) for j in range(16)]
            subset=[s for s in itertools.combinations(range(16),4) if sum(j<n for j in s)==min(4,n)]
            total=sum(sum(row['allowed'] and j not in chosen for j,row in enumerate(rows)) for chosen in subset)
            self.assertAlmostEqual(expected_unflagged(rows,'trial')['expected_wrong_unflagged'],total/len(subset))
if __name__=='__main__':unittest.main()
