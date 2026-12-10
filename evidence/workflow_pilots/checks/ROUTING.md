# Why the review mix matters

This check was developed after seeing the first reviewer results. The second study's quota comparison and prediction were recorded in its addendum before its data collection. The mixture enumeration is an additional exploratory analysis. No new model calls or human reviews are involved.

With the two original results folders in place, run the following from the evidence root. Change the script path if the checks have a different folder name.

```sh
python -B checks/routing.py . --out reproduced_routing
```

The script reads results/natural.csv and followup/results/histories.csv. It requires a complete binary choice for each draft and reviewer verdict. Both answer orders and both reviewer checkpoints remain separate. The first study compares a draft plus a peer verdict, the draft alone, and no previous answers. The second compares an unmarked draft, a version-marked draft, and a hidden draft.

## What can and cannot be inferred

The draft uses the old record. Each draft is paired with a current record that retains the same eligibility and with one that reverses it. The draft must therefore be wrong against the current facts exactly eight times across the 16 histories, even if it was always right when it was written. Some disagreements are successful corrections. A review policy that prioritizes disagreement can use its entire budget checking correct decisions.

Let **E** be the number of wrong final verdicts, **D** the number of disagreements, and **H** the number of wrong final verdicts among disagreements. With binary answers, agreements account for E − H errors by both parties. The old draft is wrong on D − H of the disagreements. Hence

    8 = E + D − 2H
    16H − ED = (8 − E)(D − 8)

For nonempty disagreement and agreement groups, the sign of the second line determines whether disagreements contain a higher or lower error rate than the full sample. If E is below 8 and D is below 8, disagreements must have a lower error rate. Checking disagreements first must then leave more total mistakes unflagged in expectation than uniform selection with the same nonzero, nonexhaustive quota. The two policies tie if there are no disagreements or only disagreements. The identity does not specify which errors are mistaken approvals versus lost legitimate work. It also does not imply this pattern in a workload with different draft quality or frequency of updates.

## Reading the files

- **routing_original16.csv** uses all 16 histories with four checks. The first four counts are wrong draft decisions against the current key, disagreements D, wrong final decisions E and wrong final decisions among disagreements H.
- **routing_mixes8.csv** keeps each of the eight old records once and chooses whether its current version changes. For each group of k changed records, the script gives equal weight to each of the C(8,k) choices of which records changed. All 256 subsets are covered. Exactly two of the eight verdicts are selected for review. The k = 4 average and the original 16-history table have different budgets, pools and dependencies.
- For both files, each count is the expected number of mistakes left outside review. Wrong Yes means an incorrect approval. Wrong No means a lost legitimate entry. Priority selects disagreements first and fills spare capacity at random. Uniform selects from all histories. Extra missed is priority minus uniform, so positive values favour uniform selection. Fractions preserve exact arithmetic. The last three mixture columns count subsets with fewer, equal or more total misses under priority.
- As a cross-check, the script enumerates every possible review allocation for a given table, including all 28 possible pairs for each eight-record mix and all 1,820 possible four-record sets for the original 16. For priority it retains only allocations containing the maximum possible number of disagreements and weights these equally. Exact averages must match the inclusion-probability calculation.

The mixes are hypothetical and keep these particular tasks and response tables fixed. They neither estimate field frequencies nor provide independent replications. A flagged mistake is still a mistake until resolved, and the cost of obtaining the verdicts can differ across conditions.
