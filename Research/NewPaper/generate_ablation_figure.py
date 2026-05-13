#!/usr/bin/env python3
"""Generate ablation results grouped bar chart for the DESS paper."""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# Ablation data from Table 2 (14RES, DeBERTa-v3-Base)
configs = [
    'D2E2S\n(reproduced)',
    'DESS\n(Enh. SemGCN)',
    '+ Contrastive\nLearning',
    '+ Boundary\nRefinement',
    '+ Cross-Attn\nFusion',
    '+ Combined\nSem+Syn GCN',
]

entity_f1 = [85.42, 88.68, 88.19, 85.53, 87.66, 87.66]
triplet_f1 = [72.59, 77.14, 76.10, 71.46, 77.01, 76.99]

x = np.arange(len(configs))
width = 0.35

fig, ax = plt.subplots(figsize=(10, 5))

bars_ent = ax.bar(x - width/2, entity_f1, width, label='Entity F1',
                  color='#4C72B0', edgecolor='white', linewidth=0.5)
bars_tri = ax.bar(x + width/2, triplet_f1, width, label='Triplet F1',
                  color='#DD8452', edgecolor='white', linewidth=0.5)

# Add value labels on bars
for bar in bars_ent:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2., h + 0.3,
            f'{h:.1f}', ha='center', va='bottom', fontsize=7.5)
for bar in bars_tri:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2., h + 0.3,
            f'{h:.1f}', ha='center', va='bottom', fontsize=7.5)

# Highlight the DESS baseline with a subtle box
ax.axvspan(0.6, 1.4, alpha=0.08, color='green', zorder=0)

ax.set_ylabel('F1 Score (%)', fontsize=11)
ax.set_xticks(x)
ax.set_xticklabels(configs, fontsize=8.5)
ax.set_ylim(65, 95)
ax.legend(loc='upper right', fontsize=10)
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.grid(axis='y', alpha=0.3, linestyle='--')

plt.tight_layout()
plt.savefig('DESS/Research/NewPaper/figures/ablation_results.pdf',
            bbox_inches='tight', dpi=300)
plt.savefig('DESS/Research/NewPaper/figures/ablation_results.png',
            bbox_inches='tight', dpi=150)
print("Saved figures/ablation_results.pdf and .png")
