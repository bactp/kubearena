import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# ======================================================
# (a) Knowledge (K_rec, K_plan, K_exec) and execution (pass@1, pass^3) of the seven agents, 158 tasks
# (b) Tasks on which the model's own plan run once without feedback (K_exec) and the agent's first
#     execution (trial 1) disagree (results/tables/main-results.md, K-exec x D@1 off-diagonals)
# ======================================================
agents = ['Gemma-4-31B', 'gpt-oss-120b', 'Qwen3.5-27B', 'gpt-oss-20b',
          'Qwen2.5-72B', 'Mistral-Small-3.2', 'Llama-3.3-70B']
x = np.arange(len(agents))

krec  = [0.9747, 0.9557, 0.9494, 0.8924, 0.9114, 0.8101, 0.8861]   # recognition
kplan = [0.7722, 0.6013, 0.5823, 0.4873, 0.5380, 0.4810, 0.3354]   # written plan
kexec = [0.7468, 0.6646, 0.5823, 0.4937, 0.4304, 0.4873, 0.3165]   # plan executed once, no feedback
pass1 = [0.9451, 0.8671, 0.8143, 0.7700, 0.6603, 0.4557, 0.2426]   # mean per-task pass rate over 3 trials
pass3 = [0.9114, 0.7658, 0.7342, 0.6076, 0.4937, 0.2911, 0.1772]   # share of tasks passed in all 3 trials

plan_only = [1, 4, 9, 10, 16, 34, 32]     # K_exec passes, trial 1 fails
exec_only = [32, 37, 48, 53, 49, 28, 18]  # K_exec fails, trial 1 passes

series = [(krec, r'$K_{\mathrm{rec}}$', 'royalblue'),
          (kplan, r'$K_{\mathrm{plan}}$', 'mediumseagreen'),
          (kexec, r'$K_{\mathrm{exec}}$', 'goldenrod'),
          (pass1, 'pass@1', 'darkviolet'),
          (pass3, r'pass$^3$', 'orangered')]
w = 0.16

fig, (ax, bx) = plt.subplots(2, 1, figsize=(3.5, 4.1), gridspec_kw={'height_ratios': [1.25, 1]})
for j, (v, lab, col) in enumerate(series):
    ax.bar(x + (j - 2) * w, v, w, color=col, edgecolor='black', linewidth=0.6, label=lab)
ax.set_ylabel('Success rate (fraction)', fontsize=7, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels(agents, rotation=22, ha='right', rotation_mode='anchor', fontsize=6.3, fontweight='bold')
ax.tick_params(axis='y', labelsize=6.5)
ax.set_ylim(0, 1.3)
ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
ax.grid(axis='y', linestyle='--', alpha=0.7)
ax.set_axisbelow(True)
ax.legend(loc='upper right', ncol=5, frameon=True, prop={'weight': 'bold', 'size': 5.6},
          columnspacing=0.7, handlelength=1.0, handletextpad=0.3)
ax.set_title('(a) Knowledge and execution on the same 158 tasks', fontsize=7, fontweight='bold')

y = np.arange(len(agents))[::-1]
bx.barh(y, [-v for v in plan_only], height=0.6, color='goldenrod', edgecolor='black', linewidth=0.6,
        label=r'own plan passes, agent fails ($K_{\mathrm{exec}}{=}1$, trial 1 fails)')
bx.barh(y, exec_only, height=0.6, color='darkviolet', edgecolor='black', linewidth=0.6,
        label=r'own plan fails, agent passes ($K_{\mathrm{exec}}{=}0$, trial 1 passes)')
for yi, a, b in zip(y, plan_only, exec_only):
    bx.text(-a - 1.2, yi, str(a), ha='right', va='center', fontsize=6, fontweight='bold')
    bx.text(b + 1.2, yi, str(b), ha='left', va='center', fontsize=6, fontweight='bold')
bx.axvline(0, color='black', linewidth=0.8)
bx.set_yticks(y)
bx.set_yticklabels(agents, fontsize=6.3, fontweight='bold')
bx.set_xlim(-45, 62)
bx.set_xticks([-40, -20, 0, 20, 40, 60])
bx.set_xticklabels(['40', '20', '0', '20', '40', '60'])
bx.tick_params(axis='x', labelsize=6.5)
bx.set_xlabel('Tasks with disagreeing outcomes (count of 158)', fontsize=7, fontweight='bold')
bx.grid(axis='x', linestyle='--', alpha=0.7)
bx.set_axisbelow(True)
bx.legend(loc='upper center', bbox_to_anchor=(0.42, -0.38), ncol=1, frameon=True,
          prop={'weight': 'bold', 'size': 5.6}, handlelength=1.0)
bx.set_title('(b) Own plan run blind versus agent execution', fontsize=7, fontweight='bold')
fig.tight_layout(h_pad=0.6)
plt.savefig('results/figures/fig2.pdf', dpi=600, bbox_inches='tight', pad_inches=0.01, transparent=True)
