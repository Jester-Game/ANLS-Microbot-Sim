# Physics Parameter Audit — March 25, 2026

## VERIFIED (published sources confirm our values)

| Parameter | Our Value | Published Range | Source | Status |
|-----------|-----------|-----------------|--------|--------|
| M_SAT | 8×10⁵ A/m | 700-860 kA/m | Bozorth 1951; ResearchGate surveys | ✅ |
| E_DLC | 170 GPa | 100-800 GPa (sp3 dependent) | DLC literature review | ✅ |
| Tumor stiffness | 12 kPa | 4-25 kPa | Paszek 2005, Cancer Cell | ✅ |
| Healthy stiffness | 500 Pa | 100-1000 Pa | Literature range | ✅ |
| Hamaker constant | 1e-19 J | 1e-20 to 1e-19 J | Israelachvili 2011 | ✅ |
| Zwitterionic evasion | ~90% | 80-95% | Cabanach 2020 Adv Mater | ✅ |
| RBC diameter | 8 μm | 6-8 μm | Standard physiology | ✅ |
| Blood density | 1060 kg/m³ | 1050-1060 | Standard physiology | ✅ |
| Heart rate | 1.2 Hz (72 bpm) | 60-80 bpm typical | Standard physiology | ✅ |

## UNCERTAIN (requires sensitivity analysis)

| Parameter | Our Value | Published Value | Impact | Action |
|-----------|-----------|-----------------|--------|--------|
| TAU_Y (Casson) | 4 mPa | 13.8-14.4 mPa | HIGH — affects bot mobility and kill count | Run at both 4 and 14 mPa |
| Artery radius | 1.577 mm | Mesh-specific | MEDIUM — affects flow velocity | Measured from actual mesh ✅ |
| Curvature cap | 80.0 /m | Uncapped in reality | LOW — Dean flow correction only | Remove cap in rebuild |

## SPECULATIVE (acknowledged limitations)

| Parameter | Our Value | Basis | Paper Statement |
|-----------|-----------|-------|-----------------|
| DLC amplification | 7.5× (5-10×) | General contact mechanics, NOT DLC-specific measurement | "Stress concentration factor estimated from contact mechanics theory; experimental validation required" |
| Healthy lysis threshold | 55 kPa | Estimated, no published source | "Healthy cell rupture threshold is estimated; published measurements not available" |
| 100nm DLC asperities | Assumed geometry | No published measurement at this scale | "Nano-asperity geometry is speculative but bounded by published stress concentration range" |

## KEY FINDING: TAU_Y

The Casson yield stress parameter is the single most impactful uncertainty.
Published values (Kim 2009, Kim 2011) consistently report 13.8-14.4 mPa for
whole blood at 45% hematocrit. Our simulation uses 4 mPa, which produced
the verified 172,176 kill result. 

The paper MUST include a sensitivity analysis running identical trials at
both TAU_Y = 4 mPa and TAU_Y = 14 mPa to demonstrate result robustness.
