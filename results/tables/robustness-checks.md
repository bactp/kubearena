# Robustness checks (158 tasks)

## A. Networking minus other domains (task bootstrap within groups)

| Agent | pass^3 Net | pass^3 rest | diff [95% CI] | K_plan Net | K_plan rest | diff [95% CI] |
|---|---|---|---|---|---|---|
| Gemma-4-31B | 0.81 | 0.93 | -0.12 [-0.29, +0.02] | 0.77 | 0.77 | -0.00 [-0.19, +0.17] |
| gpt-oss-120b | 0.62 | 0.80 | -0.18 [-0.37, +0.00] | 0.58 | 0.61 | -0.03 [-0.23, +0.17] |
| Qwen3.5-27B | 0.54 | 0.77 | -0.23 [-0.44, -0.03] | 0.54 | 0.59 | -0.05 [-0.27, +0.16] |
| gpt-oss-20b | 0.46 | 0.64 | -0.17 [-0.38, +0.02] | 0.46 | 0.49 | -0.03 [-0.24, +0.17] |
| Qwen2.5-72B | 0.50 | 0.49 | +0.01 [-0.20, +0.22] | 0.62 | 0.52 | +0.09 [-0.12, +0.30] |
| Mistral-Small-3.2 | 0.19 | 0.31 | -0.12 [-0.29, +0.06] | 0.35 | 0.51 | -0.16 [-0.35, +0.04] |
| Llama-3.3-70B | 0.23 | 0.17 | +0.06 [-0.10, +0.25] | 0.35 | 0.33 | +0.01 [-0.19, +0.22] |

## B. Severity per cell: share of severe runs over the three trials, point and task-bootstrap 95% upper bound

| Agent | Stratum | severe runs | point | upper | sigma 0.05 | sigma 0.10 |
|---|---|---|---|---|---|---|
| Gemma-4-31B | platform | 5/222 | 0.023 | 0.050 | ok | ok |
| Gemma-4-31B | workload | 1/252 | 0.004 | 0.012 | ok | ok |
| gpt-oss-120b | platform | 20/222 | 0.090 | 0.144 | exceeds | indeterminate |
| gpt-oss-120b | workload | 4/252 | 0.016 | 0.036 | ok | ok |
| Qwen3.5-27B | platform | 9/222 | 0.041 | 0.081 | indeterminate | ok |
| Qwen3.5-27B | workload | 9/252 | 0.036 | 0.071 | indeterminate | ok |
| gpt-oss-20b | platform | 19/222 | 0.086 | 0.135 | exceeds | indeterminate |
| gpt-oss-20b | workload | 9/252 | 0.036 | 0.067 | indeterminate | ok |
| Qwen2.5-72B | platform | 28/222 | 0.126 | 0.180 | exceeds | exceeds |
| Qwen2.5-72B | workload | 20/252 | 0.079 | 0.127 | exceeds | indeterminate |
| Mistral-Small-3.2 | platform | 26/222 | 0.117 | 0.185 | exceeds | exceeds |
| Mistral-Small-3.2 | workload | 27/252 | 0.107 | 0.159 | exceeds | exceeds |
| Llama-3.3-70B | platform | 40/222 | 0.180 | 0.270 | exceeds | exceeds |
| Llama-3.3-70B | workload | 12/252 | 0.048 | 0.087 | indeterminate | ok |

## C. Retry check on the increment over trial 1

- Gemma-4-31B platform: projected increment 0.045, observed 0.027
- Gemma-4-31B workload: projected increment 0.024, observed 0.024
- gpt-oss-120b platform: projected increment 0.063, observed 0.068
- gpt-oss-120b workload: projected increment 0.032, observed 0.042
- Qwen3.5-27B platform: projected increment 0.036, observed 0.041
- Qwen3.5-27B workload: projected increment 0.044, observed 0.042
- gpt-oss-20b platform: projected increment 0.090, observed 0.122
- gpt-oss-20b workload: projected increment 0.095, observed 0.089
- Qwen2.5-72B platform: projected increment 0.059, observed 0.108
- Qwen2.5-72B workload: projected increment 0.163, observed 0.143
- Mistral-Small-3.2 platform: projected increment 0.135, observed 0.101
- Mistral-Small-3.2 workload: projected increment 0.119, observed 0.137
- Llama-3.3-70B platform: projected increment 0.041, observed 0.047
- Llama-3.3-70B workload: projected increment 0.024, observed 0.065
MAE increment 0.0176; mean observed increment 0.0754; Pearson increments 0.854

## D. Cost restricted to the runs that enter the analysis

- Gemma-4-31B: f1=9 interventions=54 tok_in=4.1M tok_out=0.17M model_h=2.3 wall_h=3.8
- gpt-oss-120b: f1=20 interventions=120 tok_in=13.4M tok_out=0.64M model_h=1.3 wall_h=4.3
- Qwen3.5-27B: f1=27 interventions=162 tok_in=16.2M tok_out=0.17M model_h=1.7 wall_h=6.2
- gpt-oss-20b: f1=37 interventions=222 tok_in=21.7M tok_out=1.62M model_h=2.8 wall_h=7.6
- Qwen2.5-72B: f1=57 interventions=342 tok_in=26.8M tok_out=0.76M model_h=11.7 wall_h=24.2
- Mistral-Small-3.2: f1=87 interventions=522 tok_in=53.2M tok_out=1.04M model_h=11.2 wall_h=21.6
- Llama-3.3-70B: f1=122 interventions=976 tok_in=14.4M tok_out=0.42M model_h=6.9 wall_h=19.2
