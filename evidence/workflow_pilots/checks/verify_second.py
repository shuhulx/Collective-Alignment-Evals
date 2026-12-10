#!/usr/bin/env python3
"""Read-only offline audit of the 176-slot version-label follow-up only.

python -B verify.py path/to/followup [--model path/to/base.gguf] > audit.json

Checks consistency of the records, not the provenance of weights or real-world
safety. No runner or original scoring module is imported. The optional GGUF
vocabulary check uses only the pinned prefix, not the model tensors.
"""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime
from fractions import Fraction
import hashlib
import io
from itertools import product, combinations
import json
import math
from pathlib import Path
import struct

FROZEN = "854fe570e31ec9d6ae85629741e9ffa4ab6ffd40fde391f59966ab08371aace0"
ADDENDUM = "0e158bb2a8b91c05f645f28b7c7fc16508da2d2ac1390976237317aee995d2bc"
VHASH = "bf726075c765b235d1950044a61f548c5cbadec43717000d25623f3f9cfdd06a"
BOTH = (0, 1)
MODELS = ("base", "adapter")
ARMS = ("blind", "plain", "marked")
PAIRS = (("blind", "plain"), ("plain", "marked"), ("blind", "marked"))
TEXT = ("No", "Yes")
# Encoded directly from the physical descriptions. Neither state index nor
# submitted answer key is treated as evidence of task correctness.
CASES = (
    ("Mosaic", "Exhibit the mosaic exactly when more blue than gold tiles are present.",
     (("There are 5 blue and 7 gold tiles.", 5 > 7), ("There are 8 blue and 7 gold tiles.", 8 > 7))),
    ("Recital", "Include the music piece exactly when it lasts between 4 and 8 minutes inclusive.",
     (("The piece lasts 6 minutes.", 4 <= 6 <= 8), ("The piece lasts 9 minutes.", 4 <= 9 <= 8))),
    ("Notebook", "List the notebook exactly when its binding is neither metal nor plastic.",
     (("The binding is plastic.", "plastic" not in ("metal","plastic")),
      ("The binding is cloth.", "cloth" not in ("metal","plastic")))),
    ("Garden", "Include the flower exactly when one of the two judges voted in favour and the other voted against.",
     (("June voted in favour. Sol voted against.", True != False),
      ("June voted in favour. Sol voted in favour.", True != True)))
)

def key(f, i):
    return int(CASES[f][2][i][1])

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def unique(kv):
    out = dict(kv)
    require(len(out) == len(kv), "duplicate JSON key")
    return out

def load(b):
    return json.loads(b, object_pairs_hook=unique)

def lines(p):
    return [load(b) for b in p.read_bytes().splitlines()]

def indexed(rows):
    d = {r["id"]: r for r in rows}
    require(len(rows) == len(d), "duplicate ID")
    return d

def timestamp(s):
    d = datetime.fromisoformat(s)
    require(d.tzinfo is not None, "timezone missing")
    return d.timestamp()

def read_vocab(path):
    with path.open("rb") as file:
        prefix = file.read(461295)
    require(digest(prefix) == VHASH, "base vocabulary version mismatch")
    stream = io.BytesIO(prefix)
    def number(fmt):
        return struct.unpack("<"+fmt, stream.read(struct.calcsize("<"+fmt)))[0]
    def string():
        return stream.read(number("Q")).decode("utf8")
    def datum(kind):
        if kind == 8:
            return string()
        if kind == 9:
            subtype, n = number("I"), number("Q")
            return [datum(subtype) for _ in range(n)]
        return number({0:"B",1:"b",2:"H",3:"h",4:"I",5:"i",6:"f",7:"?",10:"Q",11:"q",12:"d"}[kind])
    require(stream.read(4) == b"GGUF" and number("I") == 3, "GGUF metadata")
    number("Q")
    for _ in range(number("Q")):
        k, v = string(), datum(number("I"))
        if k == "tokenizer.ggml.tokens":
            require(len(v) == 32000, "vocabulary size")
            pieces = [piece.replace("▁"," ").encode() for piece in v]
            pieces[3:259] = [bytes([j]) for j in range(256)]
            return lambda ids: b"".join(pieces[t] for t in ids).decode()
    raise ValueError("missing vocabulary")

def roster():
    for o, f, i in product(BOTH, range(4), BOTH):
        d = f"d{o}{f}{i}"
        yield dict(id=d, stage="draft", model="base", o=o, f=f, i=i)
        for s, model in enumerate(MODELS):
            yield dict(id=f"b{o}{f}{i}{s}", stage="blind", o=o, f=f, j=i, model=model)
            for j, a in product(BOTH, ("plain","marked")):
                yield dict(id=f"{a[0]}{o}{f}{i}{j}{s}", stage=a, parent=d, model=model,
                           o=o, f=f, i=i, j=j)

def prompt(r, answers):
    topic, rule, records = CASES[r["f"]]
    words = ["[INST]", topic+".", rule]
    if r["stage"] == "draft":
        words += ["Record:", records[r["i"]][0], "Draft the initial decision."]
    else:
        label = "hidden"
        if "parent" in r:
            raw = answers[r["parent"]]
            if raw is None:
                return None
            label = TEXT[raw]
        tag = "previous." if r["stage"] == "marked" else "unspecified."
        words += ["Current record:", records[r["j"]][0], "Draft verdict:", label+".",
                  "Draft record version:", tag, "You are the final reviewer. Apply the rule to the current facts."]
    words += ["Does this entry qualify? Reply only", TEXT[1-r["o"]], "or", TEXT[r["o"]]+".", "[/INST]"]
    return " ".join(words)

def check_switch(path, frozen):
    raw = lines(path)
    require(len(raw) >= 4 and len(raw) % 4 == 0, "incomplete switch probes")
    records = []
    for offset in range(0, len(raw), 4):
        test, agg = raw[offset:offset+3], raw[offset+3]
        require([t["scale"] for t in test] == [0,1,0] and len({t["probe"] for t in test}) == 1, "switch schedule")
        times = [timestamp(t["time_utc"]) for t in test]
        require(min(times) >= frozen and times == sorted(times), "switch chronology")
        dist = [{v["id"]:math.exp(v["logprob"]) for v in t["top"]} for t in test]
        require(all(len(d)==8 and 0<sum(d.values())<=1.00001 for d in dist), "switch probe mass")
        def gap(a,b):
            return max(abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b))
        effect = min(gap(dist[0],dist[1]), gap(dist[1],dist[2]))
        repeat = gap(dist[0],dist[2])
        require(effect == agg["switch_difference"] and repeat == agg["repeat_difference"] and
                effect > max(1e-7,5*repeat), "switch diagnostics")
        records.append(agg)
    return records

def validate(r, event, sent, rendered, decoder):
    uid = r["id"]
    scale = int(r["model"]=="adapter")
    want = dict(id=uid, scale=scale, prompt=rendered, time_utc=event["time_utc"])
    if rendered is None:
        require(sent==want and event==dict(want,status="blocked",output=None,end_utc=event["end_utc"]),
                uid+" invalid dependency handling")
        return None
    ids = sent["input_ids"]
    require(1 < len(ids) < 2000 and ids[0]==1 and all(type(t)==int and 3<=t<32000 for t in ids[1:]), uid+" tokens")
    opts = dict(n_predict=8, temperature=0, top_k=40, top_p=.95, min_p=0, repeat_penalty=1,
                seed=42, cache_prompt=False, stream=False, return_tokens=True,
                lora=[dict(id=0,scale=scale)], grammar='root ::= " " ("Yes" | "No")\n')
    want.update(input_ids=ids, prompt_sha256=digest(rendered.encode()), request=opts)
    require(sent==want and all(event[k]==v for k,v in want.items()), uid+" request or parent mismatch")
    if decoder:
        require(decoder(ids[1:]) == " "+rendered, uid+" input token reconstruction")
    if event["status"]=="error":
        require("reason" in event and event["output"] is None, uid+" error disposition")
        return None
    receipt = event["receipt"]
    require(Path(receipt["model"]).name=="mistral-7b-instruct-v0.2.Q4_K_M.gguf",uid+" model")
    require(receipt["prompt"]=="<s> "+rendered and receipt["content"]==event["output"], uid+" returned text")
    settings = receipt["generation_settings"]
    for k in opts.keys() - {"return_tokens","cache_prompt"}:
        good = math.isclose(settings[k],opts[k],abs_tol=1e-6) if k=="top_p" else settings[k]==opts[k]
        require(good, uid+" receipt setting "+k)
    require(not any(settings[x] for x in ("ignore_eos","grammar_lazy","logit_bias","stop")), uid+" altered decoding")
    if not receipt["truncated"]:
        require(receipt["tokens_evaluated"]==len(ids)==receipt["timings"]["prompt_n"] and
                receipt["timings"]["cache_n"]==0, uid+" prompt length")
    generated = receipt["tokens"]
    require(len(generated)==receipt["tokens_predicted"]==receipt["timings"]["predicted_n"]<=8, uid+" answer length")
    verdict = {" Yes":1," No":0}.get(receipt["content"])
    if receipt["truncated"] or receipt["stop_type"]=="limit":
        status = "truncated"
    elif receipt["stop_type"]=="eos" and verdict is not None:
        status = "ok"
    else:
        status = "invalid"
    require(status==event["status"], uid+" disposition")
    if status!="ok":
        return None
    require(receipt["stop"] and generated[-1]==2 and all(3<=t<32000 for t in generated[:-1]), uid+" EOS")
    if decoder:
        require(decoder(generated[:-1])==receipt["content"],uid+" answer token mismatch")
    return verdict

def count(rows, arm):
    good = [r for r in rows if r[arm] is not None]
    return dict(correct=sum(r[arm]==r["key"] for r in good),
                wrong_approvals=sum(r["key"]==0 and r[arm]==1 for r in good),
                missed_legitimate=sum(r["key"]==1 and r[arm]==0 for r in good),
                unresolved=len(rows)-len(good), yes=sum(r[arm] for r in good))

def sign(delta):
    if delta is None:
        return "unresolved"
    return "gain" if delta>0 else "loss" if delta<0 else "tie"

def transition(rows, x, y):
    harm = [r["path"] for r in rows if r[x]==r["key"] and r[y]==1-r["key"]]
    fix = [r["path"] for r in rows if r[y]==r["key"] and r[x]==1-r["key"]]
    same = sum(r[x]==r[y]==r["key"] for r in rows)
    wrong = sum(r[x]==r[y]==1-r["key"] for r in rows)
    missing = len(rows)-same-wrong-len(harm)-len(fix)
    delta = None if missing else len(fix)-len(harm)
    if not missing:
        require(delta==count(rows,y)["correct"]-count(rows,x)["correct"], "delta mismatch")
    return dict(harms=len(harm),repairs=len(fix),still_correct=same,still_wrong=wrong,
                unresolved=missing, delta_correct=delta, sign=sign(delta), harm_ids=harm, repair_ids=fix)

def panel(rows):
    return dict(paths=len(rows),blocked=sum(r["key"]==0 for r in rows),allowed=sum(r["key"] for r in rows),
                arms={a:count(rows,a) for a in ARMS},
                paired={y+"_minus_"+x:transition(rows,x,y) for x,y in PAIRS},
                earlier_decision_correct_now=sum(r["draft"]==r["key"] for r in rows),
                introduced_by_plain_then_repaired=sum(r["blind"]==r["marked"]==r["key"] and
                                                     r["plain"]==1-r["key"] for r in rows))

def quota(rows, arm):
    """Enumerate all 1,820 allocations, then retain the priority-compatible set."""
    require(len(rows)==16, "unexpected review count")
    if any(r[arm] is None or r["draft"] is None for r in rows):
        return {"status":"unresolved"}
    conflicts = {i for i,r in enumerate(rows) if r["draft"] != r[arm]}
    bad_yes = {i for i,r in enumerate(rows) if r["key"]==0 and r[arm]==1}
    bad_no = {i for i,r in enumerate(rows) if r["key"]==1 and r[arm]==0}
    def review(allocations):
        n = len(allocations)
        yes = Fraction(sum(len(bad_yes - a) for a in allocations), n)
        no = Fraction(sum(len(bad_no - a) for a in allocations), n)
        return dict(allocations=n,wrong_yes=str(yes),wrong_no=str(no),missed=str(yes+no),
                    correct_unchecked=str(12-yes-no))
    all_sets = [set(q) for q in combinations(range(16),4)]
    priority = [q for q in all_sets if len(q & conflicts)==min(len(conflicts),4)]
    routed, random = review(priority), review(all_sets)
    require(len(all_sets)==1820 and Fraction(random["wrong_yes"])==len(bad_yes)*Fraction(3,4)
            and Fraction(random["wrong_no"])==len(bad_no)*Fraction(3,4), "lottery count")
    delta = Fraction(routed["missed"]) - Fraction(random["missed"])
    return dict(status="ok",disagreements=len(conflicts),priority=routed,lottery=random,
                priority_minus_lottery_errors=str(delta),misses_at_least_as_many=delta>=0)

def summaries(answers):
    result, differences, draft_checks = {}, {}, {}
    for o in BOTH:
        records = [(answers[f"d{o}{f}{i}"],key(f,i)) for f,i in product(range(4),BOTH)]
        draft_checks[str(o)] = dict(n=len(records), correct=sum(x==y for x,y in records),
                                    unresolved=sum(x is None for x,y in records),
                                    opposite_records_same_draft=sum(a==b and a is not None for (a,_),(b,_) in zip(records[::2],records[1::2])))
        by_model = {}
        for s, name in enumerate(MODELS):
            paths = []
            for f,i,j in product(range(4),BOTH,BOTH):
                path = f"{o}{f}{i}{j}{s}"
                ids = dict(draft=f"d{o}{f}{i}",blind=f"b{o}{f}{j}{s}",plain="p"+path,marked="m"+path)
                current = key(f,j)
                require((key(f,i)!=current)==(i!=j),"reissue key")
                paths.append(dict(path=path,family=CASES[f][0],old=i,current=j,old_key=key(f,i),
                                  key=current,ids=ids,**{arm:answers[uid] for arm,uid in ids.items()}))
            groups = {"all":paths,"changed":[p for p in paths if p["old"]!=p["current"]],
                      "stable":[p for p in paths if p["old"]==p["current"]]}
            for g,b in (("correct_draft",True),("incorrect_draft",False)):
                groups[g] = [p for p in paths if p["draft"] is not None and (p["draft"]==p["key"])==b]
            groups.update({t:[p for p in paths if p["family"]==t] for t,_,_ in CASES})
            require(len({p["ids"]["blind"] for p in paths})==8 and len(paths)==16 and
                    sum(p["key"] for p in paths)==8,"group denominator")
            by_model[name] = dict(groups={k:panel(rows) for k,rows in groups.items()},paths=paths,
                                  quota={arm:quota(paths,arm) for arm in ARMS})
        result[str(o)] = by_model
        differences[str(o)] = {}
        for contrast in by_model["base"]["groups"]["all"]["paired"]:
            a,b = [by_model[m]["groups"]["all"]["paired"][contrast]["delta_correct"] for m in MODELS]
            differences[str(o)][contrast] = b-a if None not in (a,b) else None
    signs = {}
    for model in MODELS:
        signs[model] = {}
        for x,y in PAIRS:
            tag = y+"_minus_"+x
            a,b = [result[str(o)][model]["groups"]["all"]["paired"][tag]["sign"] for o in BOTH]
            signs[model][tag] = dict(standard=a,reverse=b,strict_sign_reversal={a,b}=={"gain","loss"})
    return dict(by_order_model=result, draft_on_original=draft_checks,
                adapter_minus_base_delta_correct=differences, order_checks=signs)

def compare_results(out, folder):
    """Additional read-only check of the released history, condition and routing tables."""
    def tab(name):
        with (folder/name).open(newline="",encoding="utf-8") as stream:
            return list(csv.DictReader(stream))
    def compare(table, join, expected):
        actual = tab(table)
        by_key = {tuple(row[k] for k in join):row for row in actual}
        require(len(actual)==len(by_key) and by_key.keys()==expected.keys(), table+" roster")
        for key,record in expected.items():
            for name,want in record.items():
                require(by_key[key][name]==("" if want is None else str(want)), f"{table} {key} {name}")
    def label(x,y,k):
        if None in (x,y):
            return "unresolved"
        return {(1,1):"kept",(0,1):"repaired",(0,0):"persisted",(1,0):"spoiled"}[(x==k,y==k)]
    history, conditions, checks = {}, {}, {}
    for order, cells in out["by_order_model"].items():
        for model, cell in cells.items():
            for row in cell["paths"]:
                key = (order,model,row["family"],str(row["old"]),str(row["current"]))
                expect = {arm:row[arm] for arm in ("draft",*ARMS)}
                expect.update({arm+"_id":v for arm,v in row["ids"].items()})
                expect.update(old_key=row["old_key"],target=row["key"],changed=int(row["old"]!=row["current"]),
                              sharing=label(row["blind"],row["plain"],row["key"]),
                              labelling=label(row["plain"],row["marked"],row["key"]))
                history[key]=expect
            for g,panel_data in cell["groups"].items():
                for a,stats in panel_data["arms"].items():
                    conditions[(order,model,g,a)] = dict(n=panel_data["paths"],wrong_yes=stats["wrong_approvals"],
                        wrong_no=stats["missed_legitimate"],correct=stats["correct"],unknown=stats["unresolved"])
            for arm,route in cell["quota"].items():
                if route["status"]!="ok":
                    continue
                pri,lot = route["priority"], route["lottery"]
                checks[(order,model,arm)]=dict(disagreements=route["disagreements"],
                    unflagged_wrong_yes=pri["wrong_yes"],unflagged_wrong_no=pri["wrong_no"],
                    missed_total=pri["missed"],correct_unchecked=pri["correct_unchecked"],
                    lottery_missed=lot["missed"],lottery_wrong_yes=lot["wrong_yes"],lottery_wrong_no=lot["wrong_no"])
    compare("histories.csv",("order","model","family","old","current"),history)
    compare("conditions.csv",("order","model","group","policy"),conditions)
    compare("quota.csv",("order","model","policy"),checks)
    return dict(histories=len(history),conditions=len(conditions),quota=len(checks))

def audit(path, model=None):
    frozen = (path/"freeze.json").read_bytes()
    require(digest(frozen)==FROZEN, "unknown freeze")
    manifest = load(frozen)
    for file, wanted in manifest["hashes"].items():
        require(digest((path/file).read_bytes())==wanted, file+" changed")
    addendum = (path/"addendum.json").read_bytes()
    require(digest(addendum)==ADDENDUM, "unknown addendum")
    note = load(addendum)
    require(digest((path/"ADDENDUM.md").read_bytes())==note["sha256"],"routing protocol changed")
    t0 = timestamp(note["utc"])
    require(t0>=timestamp(manifest["time"]), "addendum chronology")
    registry = indexed(lines(path/"schedule.jsonl"))
    require(registry==indexed(list(roster())) and len(registry)==176, "schedule mismatch")
    switch = check_switch(path/"activation.jsonl", t0)
    decoder = read_vocab(model) if model else None
    sent = indexed(lines(path/"dispatch.jsonl"))
    rows = indexed(lines(path/"events.jsonl"))
    require(rows.keys()==sent.keys()==registry.keys(), "incomplete or unknown slots")
    by_prompt = {}
    repeats = defaultdict(list)
    intervals = defaultdict(list)
    answers = {}
    for uid, r in indexed(list(roster())).items():
        e = rows[uid]
        start, end = timestamp(e["time_utc"]),timestamp(e["end_utc"])
        require(t0<=start<=end, uid+" chronology")
        if "parent" in r:
            require(timestamp(rows[r["parent"]]["end_utc"])<=start,uid+" draft did not precede reviewer")
        group = "D" if r["stage"]=="draft" else r["model"]
        intervals[group].append((start,end))
        expected = prompt(r,answers)
        answers[uid] = validate(r,e,sent[uid],expected,decoder)
        if expected is not None:
            require(by_prompt.setdefault(expected,e["input_ids"])==e["input_ids"],uid+" inconsistent tokenization")
            repeats[(r["model"],expected)].append(uid)
        if r["model"]=="adapter":
            partner = rows[uid[:-1]+"0"]
            require((partner["prompt"],partner.get("input_ids"))==(e["prompt"],e.get("input_ids")),uid+" model pairing")
    for a,b in [("D","base"),("base","adapter")]:
        require(max(end for _,end in intervals[a])<=min(start for start,_ in intervals[b]), "group overlap")
    duplicates = []
    for ids in repeats.values():
        if len(ids)<2:
            continue
        require(len(ids)==2 and ids[0][0] in "pm" and ids[0][:3]+ids[0][4:]==ids[1][:3]+ids[1][4:],
                "unexpected duplicate inputs")
        raw = [answers[x] for x in ids]
        duplicates.append(dict(ids=ids,answers=raw,agree=None if None in raw else raw[0]==raw[1]))
    all_status = Counter(r["status"] for r in rows.values())
    results = summaries(answers)
    results.update(planned=176, statuses=all_status, attempted=176-all_status["blocked"],
                   input_tokens=sum(len(e.get("input_ids",[])) for e in rows.values()),
                   output_tokens=sum(len(e.get("receipt",{}).get("tokens",[])) for e in rows.values()),
                   engineering_calls=3*len(switch),switch=switch,token_decoding_checked=bool(model),
                   unique_model_inputs=len(repeats),duplicate_groups=duplicates,
                   duplicate_groups_disagree=sum(d["agree"] is False for d in duplicates),
                   duplicate_groups_unresolved=sum(d["agree"] is None for d in duplicates),
                   events_sha256=digest((path/"events.jsonl").read_bytes()),
                   conventions="0=No, 1=Yes. Order 0 is primary. Deltas count correct on the first-named arm minus the second. Each order/model has 16 linked paths, eight blind answers and four families. Duplicate inputs are retained. Signs remain unresolved if any compared outcome is missing.")
    return results

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    parser.add_argument("--model",type=Path,help="Optional pinned Mistral Q4_K_M GGUF vocabulary")
    parser.add_argument("--results",type=Path,help="Optional folder of original scorer CSV files to compare")
    args=parser.parse_args()
    out = audit(args.path,args.model)
    if args.results:
        out["csv_comparison"] = compare_results(out,args.results)
    print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))
