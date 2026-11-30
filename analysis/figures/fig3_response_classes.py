import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# ======================================================
# Tasks failed in trial 1, by response to the two interventions (majority of 3 + 3 trials)
#   v: retry-recoverable, k: plan-responsive, e: persistent;  eff = R - R0 (net plan effect)
# ======================================================
agents = ['Gemma-4-31B', 'gpt-oss-120b', 'Qwen3.5-27B', 'gpt-oss-20b',
          'Qwen2.5-72B', 'Mistral-Small-3.2', 'Llama-3.3-70B']
n   = [9, 20, 27, 37, 57, 87, 122]
v   = [0.6667, 0.4500, 0.1481, 0.4054, 0.3158, 0.1724, 0.0410]
k   = [0.2222, 0.3500, 0.7778, 0.4054, 0.4912, 0.4598, 0.5000]
e   = [0.1111, 0.2000, 0.0741, 0.1892, 0.1930, 0.3678, 0.4590]
eff = [0.2963, 0.4333, 0.7037, 0.3243, 0.4269, 0.3257, 0.4781]

colors = ['royalblue', 'mediumseagreen', 'orangered']
labels = [r'retry-recoverable $v$', r'plan-responsive $k$', r'persistent $e$']
y = np.arange(len(agents))[::-1]

fig, ax = plt.subplots(figsize=(3.5, 2.2))
left = np.zeros(len(agents))
for share, col, lab in zip((v, k, e), colors, labels):
    ax.barh(y, share, left=left, height=0.62, color=col, edgecolor='black', linewidth=0.6, label=lab)
    for yi, l, s in zip(y, left, share):
        if s >= 0.09:
            ax.text(l + s / 2, yi, f'{s:.2f}', ha='center', va='center', fontsize=6, color='white', fontweight='bold')
    left += np.array(share)
for yi, ef in zip(y, eff):
    ax.text(1.02, yi, f'{ef:.2f}', va='center', fontsize=6.5, fontweight='bold')
ax.text(1.02, y[0] + 0.45, r'$R-R_0$', fontsize=6.5, va='bottom', fontweight='bold')

ax.set_yticks(y)
ax.set_yticklabels([f'{a} (n={m})' for a, m in zip(agents, n)], fontsize=6.5, fontweight='bold')
ax.set_xlim(0, 1)
ax.set_xlabel('Share of trial-1 failures (fraction of n)', fontsize=7, fontweight='bold')
ax.tick_params(axis='x', labelsize=6.5)
ax.grid(axis='x', linestyle='--', alpha=0.7)
ax.set_axisbelow(True)
ax.legend(ncol=3, fontsize=6, frameon=True, loc='upper center', bbox_to_anchor=(0.5, 1.3),
          columnspacing=0.8, handlelength=1.2, prop={'weight': 'bold', 'size': 5.8})
fig.tight_layout()
plt.savefig('results/figures/fig3.pdf', dpi=600, bbox_inches='tight', pad_inches=0.01, transparent=True)
