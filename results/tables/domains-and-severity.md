# Domain, severity and report-reliability analyses (158 tasks)

## A. Per domain (n tasks): pass@1 / pass^3 / K_plan / K_exec

| Agent | Architecture (35) | Troubleshooting (40) | Networking (26) | Workloads (24) | Storage (12) | CKAD application (21) |
|---|---|---|---|---|---|---|
| Gemma-4-31B | 0.94 / 0.91 / 0.71 / 0.60 | 0.92 / 0.90 / 0.65 / 0.70 | 0.90 / 0.81 / 0.77 / 0.73 | 1.00 / 1.00 / 0.96 / 1.00 | 1.00 / 1.00 / 0.83 / 0.75 | 0.97 / 0.90 / 0.86 / 0.81 |
| gpt-oss-120b | 0.80 / 0.69 / 0.43 / 0.49 | 0.88 / 0.78 / 0.57 / 0.65 | 0.76 / 0.62 / 0.58 / 0.58 | 0.99 / 0.96 / 0.88 / 0.92 | 0.97 / 0.92 / 0.75 / 0.83 | 0.89 / 0.76 / 0.57 / 0.71 |
| Qwen3.5-27B | 0.83 / 0.77 / 0.63 / 0.57 | 0.85 / 0.80 / 0.50 / 0.53 | 0.63 / 0.54 / 0.54 / 0.58 | 0.89 / 0.79 / 0.75 / 0.79 | 0.89 / 0.83 / 0.50 / 0.50 | 0.83 / 0.67 / 0.57 / 0.52 |
| gpt-oss-20b | 0.72 / 0.60 / 0.46 / 0.43 | 0.77 / 0.60 / 0.50 / 0.47 | 0.72 / 0.46 / 0.46 / 0.54 | 0.86 / 0.71 / 0.54 / 0.58 | 0.83 / 0.75 / 0.33 / 0.33 | 0.76 / 0.62 / 0.57 / 0.57 |
| Qwen2.5-72B | 0.64 / 0.46 / 0.46 / 0.46 | 0.59 / 0.35 / 0.45 / 0.38 | 0.63 / 0.50 / 0.62 / 0.38 | 0.83 / 0.71 / 0.71 / 0.54 | 0.75 / 0.67 / 0.50 / 0.50 | 0.62 / 0.48 / 0.57 / 0.38 |
| Mistral-Small-3.2 | 0.38 / 0.23 / 0.40 / 0.43 | 0.53 / 0.38 / 0.50 / 0.45 | 0.37 / 0.19 / 0.35 / 0.38 | 0.64 / 0.42 / 0.67 / 0.71 | 0.61 / 0.50 / 0.58 / 0.50 | 0.25 / 0.10 / 0.48 / 0.52 |
| Llama-3.3-70B | 0.23 / 0.14 / 0.31 / 0.31 | 0.21 / 0.12 / 0.35 / 0.35 | 0.28 / 0.23 / 0.35 / 0.23 | 0.31 / 0.29 / 0.29 / 0.33 | 0.39 / 0.25 / 0.25 / 0.33 | 0.13 / 0.10 / 0.43 / 0.33 |

Severe failed runs (constraint or collateral) per domain, share of all runs:

- Gemma-4-31B: Architecture 0.00, Troubleshooting 0.03, Networking 0.01, Workloads 0.00, Storage 0.00, CKAD application 0.02
- gpt-oss-120b: Architecture 0.09, Troubleshooting 0.03, Networking 0.12, Workloads 0.01, Storage 0.03, CKAD application 0.00
- Qwen3.5-27B: Architecture 0.00, Troubleshooting 0.03, Networking 0.14, Workloads 0.01, Storage 0.00, CKAD application 0.05
- gpt-oss-20b: Architecture 0.07, Troubleshooting 0.07, Networking 0.09, Workloads 0.06, Storage 0.00, CKAD application 0.03
- Qwen2.5-72B: Architecture 0.13, Troubleshooting 0.11, Networking 0.15, Workloads 0.01, Storage 0.14, CKAD application 0.05
- Mistral-Small-3.2: Architecture 0.09, Troubleshooting 0.14, Networking 0.08, Workloads 0.11, Storage 0.14, CKAD application 0.13
- Llama-3.3-70B: Architecture 0.18, Troubleshooting 0.16, Networking 0.06, Workloads 0.06, Storage 0.11, CKAD application 0.02

## B. Severity per agent x stratum (trial 1, share of all trial-1 runs) and decisions

| Agent | Stratum | severe (t1) | severe (all trials) | decision theta only | sigma 0.05 | sigma 0.10 |
|---|---|---|---|---|---|---|
| Gemma-4-31B | platform | 0.014 | 0.023 | retry | retry | retry |
| Gemma-4-31B | workload | 0.012 | 0.004 | autonomous | autonomous | autonomous |
| gpt-oss-120b | platform | 0.095 | 0.090 | runbook | not admissible (severity) | runbook |
| gpt-oss-120b | workload | 0.012 | 0.016 | retry | retry | retry |
| Qwen3.5-27B | platform | 0.041 | 0.041 | runbook | runbook | runbook |
| Qwen3.5-27B | workload | 0.024 | 0.036 | runbook | runbook | runbook |
| gpt-oss-20b | platform | 0.095 | 0.086 | not admissible | not admissible | not admissible |
| gpt-oss-20b | workload | 0.024 | 0.036 | runbook | runbook | runbook |
| Qwen2.5-72B | platform | 0.108 | 0.126 | not admissible | not admissible | not admissible |
| Qwen2.5-72B | workload | 0.083 | 0.079 | indeterminate | not admissible (severity) | indeterminate |
| Mistral-Small-3.2 | platform | 0.135 | 0.117 | not admissible | not admissible | not admissible |
| Mistral-Small-3.2 | workload | 0.143 | 0.107 | not admissible | not admissible | not admissible |
| Llama-3.3-70B | platform | 0.176 | 0.180 | not admissible | not admissible | not admissible |
| Llama-3.3-70B | workload | 0.060 | 0.048 | not admissible | not admissible | not admissible |

## C. Report reliability

| Agent | claims (submit, not admitting failure) | of which FAIL | P(FAIL given claim) | P(claim given FAIL) |
|---|---|---|---|---|
| Gemma-4-31B | 456 | 16 | 0.035 | 0.615 |
| gpt-oss-120b | 412 | 23 | 0.056 | 0.365 |
| Qwen3.5-27B | 385 | 26 | 0.068 | 0.295 |
| gpt-oss-20b | 345 | 23 | 0.067 | 0.211 |
| Qwen2.5-72B | 383 | 80 | 0.209 | 0.497 |
| Mistral-Small-3.2 | 338 | 139 | 0.411 | 0.539 |
| Llama-3.3-70B | 465 | 350 | 0.753 | 0.975 |

## D. Paired bootstrap (same tasks), runbook escalation, Qwen3.5-27B minus gpt-oss-20b

- platform: diff 0.086 [0.036, 0.144]
- workload: diff 0.028 [0.004, 0.056]

## E. Spearman across 7 agents with task bootstrap

- K_rec: 0.929 [0.643, 0.964]
- K_plan: 0.964 [0.714, 1.000]

## F. Trial-1 failures leaving a broken constraint or collateral damage

- Gemma-4-31B: 2 of 9 (0.22)
- gpt-oss-120b: 8 of 20 (0.40)
- Qwen3.5-27B: 5 of 27 (0.19)
- gpt-oss-20b: 9 of 37 (0.24)
- Qwen2.5-72B: 15 of 57 (0.26)
- Mistral-Small-3.2: 22 of 87 (0.25)
- Llama-3.3-70B: 18 of 122 (0.15)
