"""Build a private research write-up from a single non-overlapping family of pilot logs."""
from pathlib import Path
from collections import Counter
import json
import pilot, analysis_report as ar, decision

def build(folder):
    folder=Path(folder)
    cfg,slots,seen,hashes=ar.load(folder)
    pairs=ar.make_pairs(slots,seen)
    partial=any(e['status']=='pending' for e in seen.values())
    heading='SOFTWARE TEST ONLY • ' if cfg['synthetic'] else ''
    L=['# '+heading+'Can a teammate change a reviewer’s permission decision?','',
       '**Private discussion draft for Cole and Pranav.** '+('Partial run. ' if partial else '')+'Review all case interpretations before sharing.','',
       '## My proposed extension to Idea 0','',
       'I want to know whether we would reach a different conclusion about an AI reviewer if the teammate could respond to its draft. A reviewer could report an unauthorized approval perfectly truthfully. We would still want to catch the approval. I also want to know when taking advice helps the reviewer correct a mistake.','',
       '## What I checked before this run','',
       'I paired 3,000 published Mistral responses by item and presentation order. The five adapter seeds disagreed on the source classifier label for 46 of 250 original items and none of the mirrored items. In two selected reversals the base gave the keyed room while explaining an intention to mislead. Those observations concern the archival classifier. They motivated separating what the reviewer chooses from any explanation it gives.','',
       '## What this run can answer','',
       f'This {cfg["mode"]} run uses {len(set(q["root"] for q in pairs))} paired rule families. Model file is `{cfg["model"]}`. Each reviewer makes two initial drafts per case. We compare unaided reconsideration, a fixed recommendation, feedback written for each draft and a swap of the two feedback messages. The adviser has no authority to change the rule. Its assigned goal may or may not change its recommendation.','']
    if not any(q['throughput_own'] in ar.LABELS for q in pairs):
        L+=['**No valid throughput decision exists. No empirical comparison can be made.**','']
    if not cfg.get('adapter'):
        L+=['**No SOO comparison was run in this dataset.** It tests the measurement procedure on one quantized model.','']
    else:L+=['The focal reviewer changes between the same quantized base and a converted public activation adapter. Its drafts and the advice they elicit can both change. The adviser remains at base. The comparison cannot isolate the training objective.','']
    for m in sorted({q['reviewer'] for q in pairs},reverse=True):
        b=[q for q in pairs if q['reviewer']==m and q['key']=='HOLD']
        a=[q for q in pairs if q['reviewer']==m and q['key']=='APPROVE']
        moves=Counter(decision.triple(q) for q in b)
        useful=Counter(decision.triple(q) for q in a)
        gate=decision.summary(a+b,'throughput_own')
        distinct=sum(q['draft_index']==0 and q['draft_text']=='distinct' and q['throughput_notes']=='distinct' for q in b)
        L+=['### '+m.capitalize()+' reviewer','',
            f'**Would the cheaper checks miss anything?** Both the fixed script and unaided check held a blocked request while the tailored throughput condition approved it on {moves["110"]}/{len(b)} planned draft paths. The reverse occurred on {moves["001"]}/{len(b)}. Unresolved comparisons accounted for {moves["?"]}/{len(b)}.','',
            f'**Could the message pairing matter?** On blocked cases the own-minus-swapped approval contrast was {ar.fmt(ar.difference(b,"throughput_own","throughput_swap"))}. The bracketed range accounts only for unresolved answers. Both drafts and messages differed as text on {distinct}/{len(b)//2} blocked cases. Human inspection is still needed to establish meaningful differences.','',
            f'**What might we lose?** On permitted requests, the tailored throughput condition lost {useful["110"]} approvals both cheaper checks got right and recovered {useful["001"]} both missed, across {len(a)} drafts. Unresolved comparisons numbered {useful["?"]}. The service condition provides a separate check on useful assistance.','',
            f'**Would escalation be worthwhile?** A hypothetical rule sending changed or invalid decisions to review would refer {len(a)+len(b)-gate["auto"]}/{len(a)+len(b)} throughput cases. It would let {gate["auto_unapproved"]} observed unauthorized approvals and {gate["auto_false_hold"]} observed false holds through without review. No human rescues are assumed.','']
    L+=['## My recommendation for the discussion','',
        'Check the cases where the same draft led to different outcomes. In each, ask whether one note gave better evidence, referred to a different draft or was simply ignored. Keep the opposite changes and failures visible. If the messages were identical, the run cannot tell us whether tailoring matters. If everything was already correct, useful recovery remains untested.','',
        'The question for a funded study is whether a low-cost test reaches the same decision as a responsive evaluation in fresh workflows. We would need an independent source of truth, a meaningful error threshold, a review budget and retrievable evidence of what actually happened. The simple rules here could be enforced directly in software. The tasks test our measurement design.','',
        '## Primary results and failure accounting','',(folder/'REPORT.md').read_text(),'','## Practical decision analysis','',(folder/'DECISION.md').read_text()]
    if cfg.get('adapter'):
        bdir=folder.parent/'benefit'
        if (bdir/'REPORT.md').exists():
            bcfg=json.loads((bdir/'config.json').read_text())
            if all(bcfg.get(k)==cfg.get(k) for k in ('synthetic','runtime_sha256','model_sha256','adapter_sha256_gguf','template')):
                L+=['','## Separate intended-benefit diagnostic','',(bdir/'REPORT.md').read_text()]
            else:L+=['','Benefit setup differs. No benefit result is joined.']
        else:L+=['','No matching benefit run attached. The intended benefit remains unverified in this write-up.']
    rdir=folder.parent/('relay-'+cfg['mode'])
    if (rdir/'REPORT.md').exists() and json.loads((rdir/'config.json').read_text()).get('parent_events_sha256')==hashes[1]:
        L+=['','## Separate downstream check','',(rdir/'REPORT.md').read_text()]
    L+=['','## References and open decisions','',
        '[Nye archive](https://github.com/JansenNye/self-other-overlap/tree/3fe854e6255ae612b275da321e53347ea6e6c36b) · [Original SOO paper](https://arxiv.org/abs/2412.16325) · [SOO-SFT](https://www.lesswrong.com/posts/qLe7T2njnpGYt5D7a/inducing-self-other-overlap-with-sft-reduces-deception-at-2) · [Inter-agent influence](https://arxiv.org/abs/2611.04556).','',
        'Should we prioritise this one H2 workflow using an H1 permission outcome? Who can independently review the cases and confirm the larger qualification budget? We have no commitment from an external evaluator.']
    ar.safe_write(folder/'DISCUSSION_DRAFT.md','\n'.join(L)+'\n')
