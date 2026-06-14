export KMP_DUPLICATE_LIB_OK=TRUE
/Users/sid/miniforge3/envs/chrono_env/bin/python -c "
from sim_engine import SimConfig, run_trial
import statistics
results=[run_trial(SimConfig(n_heroes=1,seed=s,dt=2e-3,max_time=1200.0,
    use_immune=True,use_ai=False,guidance='evidence',
    save_trajectory=False,centerline_csv='centerline_blender_FULL.csv'))[0].summary()
    for s in [42,100,200,300,400]]
ck=[r['cancer_kills'] for r in results]; hk=[r['healthy_kills'] for r in results]
tc,th=sum(ck),sum(hk)
print(f'FINAL: {tc/5:.1f}+/-{statistics.stdev(ck):.1f}c  sel={tc/(tc+max(th,1))*100:.1f}%  healthy={th}')
"
