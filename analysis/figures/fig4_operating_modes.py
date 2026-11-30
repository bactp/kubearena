import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# ======================================================
# Projected success of the three admitting modes per agent and stratum, with 95% bootstrap
# intervals over tasks (autonomous = p, retry = p+(1-p)R0, runbook = p+(1-p)R); target THETA
# values: (point, lower, upper) for [autonomous, retry, runbook]
# ======================================================
THETA = 0.90
agents = ['Gemma-4-31B', 'gpt-oss-120b', 'Qwen3.5-27B', 'gpt-oss-20b',
          'Qwen2.5-72B', 'Mistral-Small-3.2', 'Llama-3.3-70B']
data = {
    'platform': {
        'Gemma-4-31B':       ([0.9054, 0.9505, 0.9865], [0.8378, 0.9009, 0.9640], [0.9730, 0.9910, 1.0000]),
        'gpt-oss-120b':      ([0.7973, 0.8604, 0.9459], [0.7027, 0.7838, 0.9009], [0.8784, 0.9279, 0.9820]),
        'Qwen3.5-27B':       ([0.7838, 0.8198, 0.9775], [0.6892, 0.7342, 0.9414], [0.8784, 0.8964, 1.0000]),
        'gpt-oss-20b':       ([0.7027, 0.7928, 0.8919], [0.5946, 0.7027, 0.8198], [0.7973, 0.8739, 0.9506]),
        'Qwen2.5-72B':       ([0.6486, 0.7072, 0.8874], [0.5405, 0.6036, 0.8198], [0.7568, 0.8018, 0.9459]),
        'Mistral-Small-3.2': ([0.4324, 0.5676, 0.7613], [0.3243, 0.4685, 0.6712], [0.5405, 0.6623, 0.8468]),
        'Llama-3.3-70B':     ([0.1757, 0.2162, 0.6036], [0.0946, 0.1351, 0.4910], [0.2703, 0.3108, 0.7117]),
    },
    'workload': {
        'Gemma-4-31B':       ([0.9762, 1.0000, 1.0000], [0.9405, 1.0000, 1.0000], [1.0000, 1.0000, 1.0000]),
        'gpt-oss-120b':      ([0.9405, 0.9722, 1.0000], [0.8929, 0.9405, 1.0000], [0.9881, 0.9921, 1.0000]),
        'Qwen3.5-27B':       ([0.8690, 0.9127, 1.0000], [0.7857, 0.8532, 1.0000], [0.9405, 0.9643, 1.0000]),
        'gpt-oss-20b':       ([0.8214, 0.9167, 0.9722], [0.7381, 0.8650, 0.9444], [0.8929, 0.9643, 0.9960]),
        'Qwen2.5-72B':       ([0.6310, 0.7937, 0.9246], [0.5238, 0.7143, 0.8690], [0.7262, 0.8611, 0.9683]),
        'Mistral-Small-3.2': ([0.4643, 0.5833, 0.7500], [0.3571, 0.4802, 0.6667], [0.5714, 0.6826, 0.8254]),
        'Llama-3.3-70B':     ([0.2738, 0.2976, 0.6508], [0.1786, 0.2024, 0.5476], [0.3690, 0.4048, 0.7500]),
    },
}
# observed retry: share of tasks passed in trial 1 or in a later trial on a freshly seeded instance
# (mean of t1|t2 and t1|t3; analysis/mode_validation.py -> results/tables/mode-validation.md)
observed = {
    'platform': {'Gemma-4-31B': 0.932, 'gpt-oss-120b': 0.865, 'Qwen3.5-27B': 0.824, 'gpt-oss-20b': 0.824,
                 'Qwen2.5-72B': 0.757, 'Mistral-Small-3.2': 0.534, 'Llama-3.3-70B': 0.223},
    'workload': {'Gemma-4-31B': 1.000, 'gpt-oss-120b': 0.982, 'Qwen3.5-27B': 0.911, 'gpt-oss-20b': 0.911,
                 'Qwen2.5-72B': 0.774, 'Mistral-Small-3.2': 0.601, 'Llama-3.3-70B': 0.339},
}
modes = [('autonomous', 'o', 'royalblue'),
         ('autonomous + retry', 's', 'mediumseagreen'),
         ('runbook escalation', '^', 'orangered')]
y = np.arange(len(agents))[::-1]

fig, axes = plt.subplots(1, 2, figsize=(3.5, 2.6), sharey=True)
for ax, g, title in zip(axes, ('platform', 'workload'), ('(a) platform tasks', '(b) workload tasks')):
    ax.axvline(THETA, color='#555555', linewidth=0.8, linestyle='--')
    for yi, a in zip(y, agents):
        pt, lo, hi = data[g][a]
        for j, (lab, mk, col) in enumerate(modes):
            yy = yi + (1 - j) * 0.2
            ax.plot([lo[j], hi[j]], [yy, yy], color=col, linewidth=0.9, zorder=2)
            ax.scatter(pt[j], yy, marker=mk, s=14, color=col, edgecolor='black', linewidth=0.4, zorder=3,
                       label=lab if (g == 'platform' and yi == y[0]) else None)
        ax.scatter(observed[g][a], yi, marker='D', s=13, facecolor='white', edgecolor='darkgreen', linewidth=0.8,
                   zorder=4, label='observed retry' if (g == 'platform' and yi == y[0]) else None)
    ax.set_xlim(0.1, 1.02)
    ax.set_xticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_title(title, fontsize=7, fontweight='bold')
    ax.tick_params(axis='x', labelsize=6.5)
    ax.grid(axis='x', linestyle='--', alpha=0.7)
    ax.set_axisbelow(True)
axes[0].set_yticks(y)
axes[0].set_yticklabels(agents, fontsize=6.5, fontweight='bold')
axes[0].set_ylim(-1.3, len(agents) - 0.4)
axes[1].text(THETA - 0.01, -0.9, r'$\theta=0.90$', fontsize=6, ha='right', va='center')
fig.text(0.55, -0.01, 'Projected episode success (fraction, 95% CI)', ha='center', fontsize=7, fontweight='bold')
fig.legend(ncol=4, frameon=True, prop={'weight': 'bold', 'size': 5.8}, loc='upper center',
           bbox_to_anchor=(0.55, 1.03), columnspacing=0.5, handletextpad=0.15)
fig.tight_layout()
plt.savefig('results/figures/fig4.pdf', dpi=600, bbox_inches='tight', pad_inches=0.01, transparent=True)
