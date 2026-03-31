# ANLS Codebase Audit — March 31, 2026
## 7 CRITICAL, 15 SERIOUS, 6 MINOR

### CRITICAL
1. SLIP_WALL double-defined: 0.09 (correct) overwritten by 0.95 (fake)
2. x1000 fudge factor in cap entry probability — no derivation
3. Swarm uses ZERO of 23 forces — hardcoded 170um/s
4. Cap exit: hero=0.09mm, swarm=2mm, old_swarm=15mm — 167x difference
5. 4 forces dead code (RBC blocking, blood collision, IFP, protein corona)
6. Cumulative fatigue decorative — single contact kills at 4x threshold
7. Swarm coating decay 402x too fast

### SERIOUS
8. Hertz overlap computed with E_tissue not E*
9. Evidence accumulation rate 6.25x different hero vs swarm
10. Double Brownian radial kick in hero
11. 62.5% RBC contacts in interstitial space (should be zero)
12. DAMP field disconnected from immune model
13. V_PROP_FREE defined but unused
14. V_MAG shell geometry vs wire geometry (1.8x)
15. Syntax concatenation bug sim_engine.py line 324
16. FILL_FRACTION 0.30 in code vs 0.35 in summary
17. COMPLIANCE_AMP comment contradicts value (3% vs 4%)
18. Two swarm implementations with different physics
19. Dijkstra loading duplicated, first copy broken
20. continue skips trajectory recording

### MINOR
21. Cap positions hardcoded in 3 places
22. PPO fallback differs from physics path
23. wall_adh=0.5 constant in PPO state
24. Fahraeus-Lindqvist dead code branch
25. _R anonymous class for results
26. check_lysis() dead code
