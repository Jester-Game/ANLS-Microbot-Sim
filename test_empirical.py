import sys
sys.path.append('.')
import random
from interstitial import InterstitialSpace, simulate_interstitial
total_contacts = 0
total_cancer_cells = 0
for seed in range(5):
    rng = random.Random(seed)
    space = InterstitialSpace(is_tumor=True)
    space.populate(rng, n_cells=120)
    ir = simulate_interstitial(space, rng, dwell_time=25.0, guidance='evidence',
        bot_speed_um_s=0.2117, sigma_rupture_cancer=1.5, sigma_rupture_healthy=3.83)
    total_contacts += ir['total_contacts']
    total_cancer_cells += ir['cells_cancer']
    print(f'seed={seed}: {ir["total_contacts"]} contacts in {ir["cells_cancer"]} cancer cells = {ir["total_contacts"]/max(ir["cells_cancer"],1):.1f} per cell')
print(f'Mean contacts per cancer cell across 5 seeds: {total_contacts/max(total_cancer_cells,1):.2f}')
