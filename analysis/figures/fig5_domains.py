import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# ======================================================
# Per competency domain: written-plan knowledge (K_plan) and dependable execution (pass^3), 158 tasks
# (analysis/domains_and_severity.py -> results/tables/domains-and-severity.md, section A)
# ======================================================
agents = ['Gemma-4-31B', 'gpt-oss-120b', 'Qwen3.5-27B', 'gpt-oss-20b',
          'Qwen2.5-72B', 'Mistral-Small-3.2', 'Llama-3.3-70B']
doms = ['Arch', 'Trbl', 'Net', 'Wkl', 'Sto', 'App']
kplan = [[0.71, 0.65, 0.77, 0.96, 0.83, 0.86],
         [0.43, 0.57, 0.58, 0.88, 0.75, 0.57],
         [0.63, 0.50, 0.54, 0.75, 0.50, 0.57],
         [0.46, 0.50, 0.46, 0.54, 0.33, 0.57],
         [0.46, 0.45, 0.62, 0.71, 0.50, 0.57],
         [0.40, 0.50, 0.35, 0.67, 0.58, 0.48],
         [0.31, 0.35, 0.35, 0.29, 0.25, 0.43]]
pass3 = [[0.91, 0.90, 0.81, 1.00, 1.00, 0.90],
         [0.69, 0.78, 0.62, 0.96, 0.92, 0.76],
         [0.77, 0.80, 0.54, 0.79, 0.83, 0.67],
         [0.60, 0.60, 0.46, 0.71, 0.75, 0.62],
         [0.46, 0.35, 0.50, 0.71, 0.67, 0.48],
         [0.23, 0.38, 0.19, 0.42, 0.50, 0.10],
         [0.14, 0.12, 0.23, 0.29, 0.25, 0.10]]

fig, axes = plt.subplots(1, 2, figsize=(3.5, 2.45), sharey=True)
for ax, M, title in zip(axes, (kplan, pass3), (r'(a) Knowledge $K_{\mathrm{plan}}$', r'(b) Execution pass$^3$')):
    A = np.array(M)
    im = ax.imshow(A, cmap='RdYlGn', vmin=0, vmax=1, aspect='auto')
    for i in range(A.shape[0]):
        for j in range(A.shape[1]):
            ax.text(j, i, f'{A[i, j]:.2f}'.lstrip('0') if A[i, j] < 1 else '1', ha='center', va='center',
                    fontsize=5.2, fontweight='bold', color='black')
    ax.set_xticks(range(len(doms)))
    ax.set_xticklabels(doms, fontsize=5.6, fontweight='bold', rotation=45)
    ax.set_title(title, fontsize=6.8, fontweight='bold')
    ax.tick_params(length=0)
    ax.add_patch(plt.Rectangle((1.5, -0.5), 1, 7, fill=False, edgecolor='black', linewidth=1.2))
axes[0].set_yticks(range(len(agents)))
axes[0].set_yticklabels(agents, fontsize=6, fontweight='bold')
cb = fig.colorbar(im, ax=axes, fraction=0.03, pad=0.02)
cb.ax.tick_params(labelsize=5.5)
cb.set_label('Success rate (fraction of tasks)', fontsize=6, fontweight='bold')
fig.text(0.47, -0.07, 'Competency domain', ha='center', fontsize=6.5, fontweight='bold')
plt.savefig('results/figures/fig5.pdf', dpi=600, bbox_inches='tight', pad_inches=0.01, transparent=True)
