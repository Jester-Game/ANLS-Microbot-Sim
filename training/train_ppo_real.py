"""REAL PPO with full physics feedback."""
import torch, torch.nn as nn, torch.optim as optim
import os, random, math, time, numpy as np
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from tumor import TumorConfig, tissue_stiffness, VoxelTumorGrid
from emf_environment import EMFSensor
from constants import BOT_R, E_DLC, F_GRAD_0, DLC_AMPLIFICATION, V_PROP_WALL_FULL

branch_s = np.array([0.047,0.0517,0.0517,0.0517,0.0557,0.0661,0.0661,0.0661,0.0797,0.0797,0.0797,0.0968,0.0968,0.0968,0.1158,0.1158,0.1158,0.1158,0.1258,0.1258,0.1258,0.149,0.149,0.1496,0.1646,0.1646,0.1646,0.1793,0.1793,0.1793,0.192,0.192,0.192])
branch_tumor = [True]*5 + [False]*28
tumor = TumorConfig(center_s=0.050)
sensor = EMFSensor()

print("Loading VoxelTumorGrid...")
vgrid = VoxelTumorGrid(center_3d=[0.005,-0.052,-0.004], radius=0.006, seed=42)

def real_kill(stiff, ctype):
    E_cell = 5000.0 if ctype=='cancer' else 2000.0
    R_cell = 7.5e-6 if ctype=='cancer' else 5e-6
    E_star = 1.0/((1-0.09)/E_DLC + (1-0.16)/stiff)
    R_star = (BOT_R*R_cell)/(BOT_R+R_cell)
    overlap = (3*F_GRAD_0/(4*E_star*math.sqrt(R_star)))**(2/3)
    F = (4/3)*E_star*math.sqrt(R_star)*overlap**1.5
    sigma = (6*F*E_star**2/(math.pi**3*R_star**2))**(1/3)
    sigma_dlc = sigma * DLC_AMPLIFICATION
    ct = 2.0; tau = 0.5
    avg = tau*(1-math.exp(-ct/tau))/ct
    return sigma_dlc * avg * ct

def interstitial_ep(stiff, rng, guided=True):
    cfrac = 0.72 if stiff > 3000 else 0.05
    cells = []
    for i in range(40):
        ic = rng.random() < cfrac
        cells.append({'type':'cancer' if ic else 'healthy','pos':np.array([rng.uniform(-50e-6,50e-6),rng.uniform(-50e-6,50e-6),rng.uniform(0,100e-6)]),'stiff':stiff if ic else 500.0,'contacts':0,'fatigue':0.0})
    bp = np.zeros(3); ck=0; hk=0; rv=0; ct=0
    for step in range(250):
        cc = [c for c in cells if c['type']=='cancer' and c['fatigue']<4725]
        if not cc: break
        ds = [np.linalg.norm(c['pos']-bp) for c in cc]
        near = cc[np.argmin(ds)]
        d = near['pos']-bp; n=np.linalg.norm(d)
        if n>1e-9: d/=n
        if guided: d += np.array([rng.gauss(0,0.3) for _ in range(3)])
        else: d = np.array([rng.gauss(0,1) for _ in range(3)])
        n=np.linalg.norm(d)
        if n>1e-9: d/=n
        bp += d*3e-6*0.1
        for c in cells:
            if np.linalg.norm(c['pos']-bp)<10e-6:
                ct+=1
                if c['contacts']>0: rv+=1
                c['contacts']+=1
                f = real_kill(c['stiff'],c['type'])
                c['fatigue'] += f*(0.97**(c['contacts']-1))
                th = 4725 if c['type']=='cancer' else 27500
                if c['fatigue']>=th:
                    if c['type']=='cancer': ck+=1
                    else: hk+=1
                    c['pos']=np.array([999,999,999])
    return ck,hk,ct,rv

class RealPPO(nn.Module):
    def __init__(self):
        super().__init__()
        self.shared = nn.Sequential(nn.Linear(23,256),nn.ReLU(),nn.Linear(256,128),nn.ReLU(),nn.Linear(128,64),nn.ReLU())
        self.actor = nn.Linear(64,6)
        self.critic = nn.Linear(64,1)
    def forward(self,x):
        s=self.shared(x)
        return torch.softmax(self.actor(s)+1e-8,dim=-1), self.critic(s)

model = RealPPO()
try:
    bc=torch.load("ppo_bc_pretrained.pth",map_location="cpu",weights_only=True)
    w=model.shared[0].weight.data; w[:128,:12]=bc['shared.0.weight']; model.shared[0].weight.data=w
    print("BC transferred")
except: print("Fresh")

optimizer = optim.Adam(model.parameters(),lr=5e-5,eps=1e-5)
scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer,T_max=1500,eta_min=1e-6)
GAMMA,CLIP=0.99,0.1; best=-999; t0=time.time()

print(f"REAL PPO: 23-dim, 6 actions, {vgrid.total_cells:,} cells")
print("="*60)

for epoch in range(1500):
    all_s,all_a,all_lp,all_r=[],[],[],[]
    tck,thk,tce,trv=0,0,0,0
    for trial in range(20):
        seed=epoch*20+trial+200000; rng=random.Random(seed)
        visited=set(); ev=0.0
        for bi in range(len(branch_s)):
            if bi in visited: continue
            bs=branch_s[bi]; th=rng.uniform(0,2*math.pi)
            stiff=tissue_stiffness(bs,tumor,r=1.25e-3,theta=th)
            Ew=2000+0.5*max(0,stiff-500)
            ph=sensor.phase_lag(Ew); emf=sensor.single_bot_emf(Ew)*20000
            sig=min(Ew/12000,1)+rng.gauss(0,0.03)
            ev=max(0,sig*(1-math.exp(-(bs/V_PROP_WALL_FULL)/0.5)))
            nn_=sum(1 for b in branch_s if abs(bs-b)<0.01)
            mp=(branch_s[bi] if bi<len(branch_s) else 75e-6)
            st=torch.tensor([[min(stiff/12000,1),min(stiff/20000,1),min(ev/2,1),min(Ew/12000,1),0.5,mp,min(bs/0.2505,1),0.01,th/(2*math.pi),min(nn_/10,1),0.5,max(0,1-bs/0.2505),min(abs(emf)/1e-5,1),min(ph/1.5,1),0.0,min(nn_/10,1),1.0 if stiff>3000 else 0.0,0.0,0.0,0.0,0.0,float(len(visited))/33,0.0]],dtype=torch.float32)
            po,va=model(st); di=torch.distributions.Categorical(po); ac=di.sample()
            all_s.append(st);all_a.append(ac);all_lp.append(di.log_prob(ac))
            visited.add(bi)
            if ac.item()==1:
                tce+=1; ck,hk,ct,rv=interstitial_ep(stiff,rng); tck+=ck;thk+=hk;trv+=rv
                rw=ck*20+rv*2-hk*2000-(3 if ck==0 else 0); all_r.append(torch.tensor(float(rw)))
            else:
                if branch_tumor[bi] and ev>0.3: all_r.append(torch.tensor(-8.0))
                elif not branch_tumor[bi]: all_r.append(torch.tensor(1.0))
                else: all_r.append(torch.tensor(-1.0))
    if all_s:
        R=0; rets=[]
        for r in reversed(all_r): R=r+GAMMA*R; rets.insert(0,R)
        rets=torch.tensor(rets,dtype=torch.float32)
        if rets.std()>0: rets=(rets-rets.mean())/(rets.std()+1e-8)
        olp=torch.stack(all_lp).detach(); st_=torch.cat(all_s); ac_=torch.stack(all_a)
        for _ in range(4):
            p,v=model(st_); d=torch.distributions.Categorical(p); nl=d.log_prob(ac_)
            if abs((olp-nl).mean().item())>0.015: break
            ra=(nl-olp).exp(); ad=rets-v.squeeze().detach()
            lo=-torch.min(ra*ad,torch.clamp(ra,0.9,1.1)*ad).mean()+0.5*(rets-v.squeeze()).pow(2).mean()-0.05*d.entropy().mean()
            optimizer.zero_grad();lo.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),0.3);optimizer.step()
        scheduler.step()
    avg=tck/20
    if epoch%50==0: print(f"  Ep {epoch:>4d}: {avg:>5.1f}c {thk}h caps={tce:>3d} rv={trv} lr={scheduler.get_last_lr()[0]:.1e} [{(time.time()-t0)/3600:.1f}h]")
    if avg>best: best=avg; torch.save(model.state_dict(),"ppo_real_best.pth")
    if epoch%300==0 and epoch>0: torch.save(model.state_dict(),f"ppo_real_ep{epoch}.pth")
print(f"\nDone {(time.time()-t0)/3600:.1f}h. Best: {best:.1f}")
