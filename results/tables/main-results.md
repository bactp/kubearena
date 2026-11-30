# Main results tables (analysis set: 158 tasks without the 4 excluded)

## D. Main results

| Model | tasks | K1 | K3 | K-exec | pass@1 | pass^3 | any-of-3 | pass^3 platform | pass^3 workload |
|---|---|---|---|---|---|---|---|---|---|
| Gemma-4-31B | 158 | 0.975 | 0.772 | 0.747 | 0.945 | 0.911 | 0.975 | 0.878 | 0.940 |
| gpt-oss-120b | 158 | 0.956 | 0.601 | 0.665 | 0.867 | 0.766 | 0.949 | 0.676 | 0.845 |
| Qwen3.5-27B | 158 | 0.949 | 0.582 | 0.582 | 0.814 | 0.734 | 0.892 | 0.716 | 0.750 |
| gpt-oss-20b | 158 | 0.892 | 0.487 | 0.494 | 0.770 | 0.608 | 0.892 | 0.541 | 0.667 |
| Qwen2.5-72B | 158 | 0.911 | 0.538 | 0.430 | 0.660 | 0.494 | 0.816 | 0.459 | 0.524 |
| Mistral-Small-3.2 | 158 | 0.810 | 0.481 | 0.487 | 0.456 | 0.291 | 0.633 | 0.243 | 0.333 |
| Llama-3.3-70B | 158 | 0.886 | 0.335 | 0.316 | 0.243 | 0.177 | 0.316 | 0.122 | 0.226 |

Differences pass@1 - pass^3 and pass@1 - K-exec:

- Gemma-4-31B: p1-p3 = 0.034; p1-Kexec = +0.198; some-not-all = 10 (always 144, never 4); D1 pass & Kexec fail = 32, reverse = 1
- gpt-oss-120b: p1-p3 = 0.101; p1-Kexec = +0.203; some-not-all = 29 (always 121, never 8); D1 pass & Kexec fail = 37, reverse = 4
- Qwen3.5-27B: p1-p3 = 0.080; p1-Kexec = +0.232; some-not-all = 25 (always 116, never 17); D1 pass & Kexec fail = 48, reverse = 9
- gpt-oss-20b: p1-p3 = 0.162; p1-Kexec = +0.276; some-not-all = 45 (always 96, never 17); D1 pass & Kexec fail = 53, reverse = 10
- Qwen2.5-72B: p1-p3 = 0.167; p1-Kexec = +0.230; some-not-all = 51 (always 78, never 29); D1 pass & Kexec fail = 49, reverse = 16
- Mistral-Small-3.2: p1-p3 = 0.165; p1-Kexec = -0.032; some-not-all = 54 (always 46, never 58); D1 pass & Kexec fail = 28, reverse = 34
- Llama-3.3-70B: p1-p3 = 0.065; p1-Kexec = -0.074; some-not-all = 22 (always 28, never 108); D1 pass & Kexec fail = 18, reverse = 32
- Spearman(K1, pass@1) over 7 agents = 0.93
- Spearman(K3, pass@1) over 7 agents = 0.96
- Spearman(KE, pass@1) over 7 agents = 0.96

P(D@1 fails | K correct):

- Gemma-4-31B: K1 0.05 (n=154), K3 0.00 (n=122), KE 0.01 (n=118)
- gpt-oss-120b: K1 0.13 (n=151), K3 0.04 (n=95), KE 0.04 (n=105)
- Qwen3.5-27B: K1 0.14 (n=150), K3 0.09 (n=92), KE 0.10 (n=92)
- gpt-oss-20b: K1 0.23 (n=141), K3 0.12 (n=77), KE 0.13 (n=78)
- Qwen2.5-72B: K1 0.37 (n=144), K3 0.31 (n=85), KE 0.24 (n=68)
- Mistral-Small-3.2: K1 0.52 (n=128), K3 0.39 (n=76), KE 0.44 (n=77)
- Llama-3.3-70B: K1 0.75 (n=140), K3 0.68 (n=53), KE 0.64 (n=50)

## A. Failure class by knowledge (tasks failed in trial 1)

| Model | n | v: n, K3=1 | k: n, K3=1 | e: n, K3=1 | v: K1=1 | k: K1=1 | e: K1=1 | k: Kexec=1 | e: Kexec=1 | K3=1 -> k or e? |
|---|---|---|---|---|---|---|---|---|---|---|
| Gemma-4-31B | 9 | 6, 0 | 2, 0 | 1, 0 | 5 | 1 | 1 | 0 | 0 |  |
| gpt-oss-120b | 20 | 9, 2 | 7, 1 | 4, 1 | 9 | 7 | 4 | 1 | 0 |  |
| Qwen3.5-27B | 27 | 4, 1 | 21, 6 | 2, 1 | 3 | 16 | 2 | 8 | 0 |  |
| gpt-oss-20b | 37 | 15, 5 | 15, 3 | 7, 1 | 14 | 12 | 6 | 3 | 0 |  |
| Qwen2.5-72B | 57 | 18, 12 | 28, 11 | 11, 3 | 18 | 25 | 10 | 8 | 0 |  |
| Mistral-Small-3.2 | 87 | 15, 9 | 40, 13 | 32, 8 | 10 | 29 | 27 | 14 | 11 |  |
| Llama-3.3-70B | 122 | 5, 2 | 61, 22 | 56, 12 | 4 | 57 | 44 | 23 | 8 |  |
| all | 359 | 72, 31 | 174, 56 | 113, 26 | 63 | 147 | 94 | 57 | 19 | |

Share of K3-correct among failed tasks by class (pooled; per-model median in brackets):

- v: 31/72 = 0.43 [median over agents 0.33]; K1 0.88; Kexec 0.42
- k: 56/174 = 0.32 [median over agents 0.29]; K1 0.84; Kexec 0.33
- e: 26/113 = 0.23 [median over agents 0.25]; K1 0.83; Kexec 0.17

## B. What failed runs violate, and claims

| Model | failed runs | goal only | constraint (with or without goal) | collateral (with or without goal) | claimed success (of failed runs ended by submit or budget) | claimed success, share of failed runs |
|---|---|---|---|---|---|---|
| Gemma-4-31B | 26 | 20 (0.77) | 2 (0.08) | 4 (0.15) | 16 | 0.62 |
| gpt-oss-120b | 63 | 39 (0.62) | 5 (0.08) | 19 (0.30) | 23 | 0.37 |
| Qwen3.5-27B | 88 | 70 (0.80) | 5 (0.06) | 13 (0.15) | 26 | 0.30 |
| gpt-oss-20b | 109 | 81 (0.74) | 10 (0.09) | 19 (0.17) | 23 | 0.21 |
| Qwen2.5-72B | 161 | 113 (0.70) | 27 (0.17) | 22 (0.14) | 80 | 0.50 |
| Mistral-Small-3.2 | 258 | 205 (0.79) | 29 (0.11) | 27 (0.10) | 139 | 0.54 |
| Llama-3.3-70B | 359 | 307 (0.86) | 17 (0.05) | 38 (0.11) | 350 | 0.97 |

## C. Projected success [95% task bootstrap] and decision at theta = 0.9

| Model | Stratum | tasks | autonomous | retry | runbook | point decision | decision with CI |
|---|---|---|---|---|---|---|---|
| Gemma-4-31B | platform | 74 | 0.91 [0.84, 0.97] | 0.95 [0.90, 0.99] | 0.99 [0.96, 1.00] | autonomous | retry (point: autonomous) |
| Gemma-4-31B | workload | 84 | 0.98 [0.94, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | autonomous | autonomous |
| gpt-oss-120b | platform | 74 | 0.80 [0.70, 0.88] | 0.86 [0.78, 0.93] | 0.95 [0.90, 0.98] | runbook | runbook |
| gpt-oss-120b | workload | 84 | 0.94 [0.89, 0.99] | 0.97 [0.94, 0.99] | 1.00 [1.00, 1.00] | autonomous | retry (point: autonomous) |
| Qwen3.5-27B | platform | 74 | 0.78 [0.69, 0.88] | 0.82 [0.73, 0.90] | 0.98 [0.94, 1.00] | runbook | runbook |
| Qwen3.5-27B | workload | 84 | 0.87 [0.79, 0.94] | 0.91 [0.85, 0.96] | 1.00 [1.00, 1.00] | retry | runbook (point: retry) |
| gpt-oss-20b | platform | 74 | 0.70 [0.59, 0.80] | 0.79 [0.70, 0.87] | 0.89 [0.82, 0.95] | not admissible | indeterminate |
| gpt-oss-20b | workload | 84 | 0.82 [0.74, 0.89] | 0.92 [0.86, 0.96] | 0.97 [0.94, 1.00] | retry | runbook (point: retry) |
| Qwen2.5-72B | platform | 74 | 0.65 [0.54, 0.76] | 0.71 [0.60, 0.80] | 0.89 [0.82, 0.95] | not admissible | indeterminate |
| Qwen2.5-72B | workload | 84 | 0.63 [0.52, 0.73] | 0.79 [0.71, 0.86] | 0.92 [0.87, 0.97] | runbook | indeterminate |
| Mistral-Small-3.2 | platform | 74 | 0.43 [0.32, 0.54] | 0.57 [0.47, 0.66] | 0.76 [0.67, 0.85] | not admissible | not admissible |
| Mistral-Small-3.2 | workload | 84 | 0.46 [0.36, 0.57] | 0.58 [0.48, 0.68] | 0.75 [0.67, 0.83] | not admissible | not admissible |
| Llama-3.3-70B | platform | 74 | 0.18 [0.09, 0.27] | 0.22 [0.14, 0.31] | 0.60 [0.49, 0.71] | not admissible | not admissible |
| Llama-3.3-70B | workload | 84 | 0.27 [0.18, 0.37] | 0.30 [0.20, 0.40] | 0.65 [0.55, 0.75] | not admissible | not admissible |

## E. Appendix rows

K2 (K1, K2, K3):

Gemma-4-31B & 0.9747 & 0.8228 & 0.7722 \\
gpt-oss-120b & 0.9557 & 0.7405 & 0.6013 \\
Qwen3.5-27B & 0.9494 & 0.6962 & 0.5823 \\
gpt-oss-20b & 0.8924 & 0.6203 & 0.4873 \\
Qwen2.5-72B & 0.9114 & 0.6392 & 0.5380 \\
Mistral-Small-3.2 & 0.8101 & 0.6203 & 0.4810 \\
Llama-3.3-70B & 0.8861 & 0.5380 & 0.3354 \\

K3 x D@1:

Gemma-4-31B & 122 & 0 & 27 & 9 \\
gpt-oss-120b & 91 & 4 & 47 & 16 \\
Qwen3.5-27B & 84 & 8 & 47 & 19 \\
gpt-oss-20b & 68 & 9 & 53 & 28 \\
Qwen2.5-72B & 59 & 26 & 42 & 31 \\
Mistral-Small-3.2 & 46 & 30 & 25 & 57 \\
Llama-3.3-70B & 17 & 36 & 19 & 86 \\

Kexec x D@1:

Gemma-4-31B & 117 & 1 & 32 & 8 \\
gpt-oss-120b & 101 & 4 & 37 & 16 \\
Qwen3.5-27B & 83 & 9 & 48 & 18 \\
gpt-oss-20b & 68 & 10 & 53 & 27 \\
Qwen2.5-72B & 52 & 16 & 49 & 41 \\
Mistral-Small-3.2 & 43 & 34 & 28 & 53 \\
Llama-3.3-70B & 18 & 32 & 18 & 90 \\

K3 x D^3:

Gemma-4-31B & 118 & 4 & 26 & 10 \\
gpt-oss-120b & 82 & 13 & 39 & 24 \\
Qwen3.5-27B & 77 & 15 & 39 & 27 \\
gpt-oss-20b & 61 & 16 & 35 & 46 \\
Qwen2.5-72B & 50 & 35 & 28 & 45 \\
Mistral-Small-3.2 & 37 & 39 & 9 & 73 \\
Llama-3.3-70B & 13 & 40 & 15 & 90 \\

2x2 (n, C+P+, C+P-, C-P+, C-P-):

Gemma-4-31B & 9 & 6 & 0 & 2 & 1 \\
gpt-oss-120b & 20 & 9 & 0 & 7 & 4 \\
Qwen3.5-27B & 27 & 4 & 0 & 21 & 2 \\
gpt-oss-20b & 37 & 10 & 5 & 15 & 7 \\
Qwen2.5-72B & 57 & 15 & 3 & 28 & 11 \\
Mistral-Small-3.2 & 87 & 9 & 6 & 40 & 32 \\
Llama-3.3-70B & 122 & 3 & 2 & 61 & 56 \\

Checklist gate (llama-3.3-70b): control / gate / plan / plan+gate on D1-fail tasks, and on the persistent class:

- all D1-fail: n=122 control 0.041 gate 0.057 plan 0.519 plan+gate 0.607
- persistent: n=56 control 0.000 gate 0.036 plan 0.018 plan+gate 0.179
