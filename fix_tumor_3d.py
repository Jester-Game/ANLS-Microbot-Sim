"""Fix tumor.py: 1D sleeve → 3D sphere with radial stiffness."""
import math

with open('tumor.py', 'r') as f:
    code = f.read()

# Replace the 1D tissue_stiffness with 3D version
old_stiffness = '''def tissue_stiffness(s: float, tumor: TumorConfig) -> float:
    """
    Local tissue stiffness at arc-length position s.
    
    Stiffness transitions smoothly from healthy (500 Pa) to
    tumor core (12,000 Pa) using a sigmoid profile.
    
    The key insight: cancer CELLS are soft (500 Pa), but the
    tumor TISSUE is stiff (12 kPa) due to dense collagen
    crosslinking in the ECM by cancer-associated fibroblasts.
    Both properties help selectivity:
      - Stiff tissue → high contact stress → kills cancer
      - Soft cells → more deformation → more contact area
    
    Returns: local stiffness (Pa)
    """
    distance = abs(s - tumor.center_s)
    if distance > tumor.radius * 1.5:
        return tumor.stiffness_healthy
    
    # Sigmoid transition at tumor boundary
    # Sharp transition over ~1mm at tumor edge
    x = (distance - tumor.radius) / (0.001)  # 1mm transition width
    fraction = 1.0 / (1.0 + math.exp(x * 5))  # sigmoid
    
    return tumor.stiffness_healthy + fraction * (tumor.stiffness_core - tumor.stiffness_healthy)'''

new_stiffness = '''def tissue_stiffness(s: float, tumor: TumorConfig, r: float = None, theta: float = None) -> float:
    """
    Local tissue stiffness at position (s, r, θ) in cylindrical coords.
    
    The tumor is a 3D SPHERE centered at (center_s, center_r, center_theta)
    sitting OUTSIDE the artery wall. Stiffness depends on 3D Euclidean 
    distance from tumor center, NOT just arc-length.
    
    When r/theta not provided, falls back to 1D (arc-length only).
    This preserves backward compatibility while enabling 3D queries.
    
    The key insight: cancer CELLS are soft (500 Pa), but the
    tumor TISSUE is stiff (12 kPa) due to dense collagen
    crosslinking in the ECM by cancer-associated fibroblasts.
    
    Returns: local stiffness (Pa)
    """
    if r is not None and theta is not None:
        # 3D distance from tumor center
        # Tumor sits outside artery wall at (center_s, artery_r + offset, center_theta)
        # Convert both positions to approximate Cartesian
        # Bot position:
        bx = r * math.cos(theta)
        bz = r * math.sin(theta)
        by = s
        # Tumor center position (outside artery wall):
        # tumor.center_r_offset = how far outside the wall the tumor center is
        offset = getattr(tumor, 'center_r_offset', tumor.radius * 0.6)  # 60% of radius outside wall
        artery_r = 1.25e-3  # from constants
        tumor_r = artery_r + offset
        tumor_theta = getattr(tumor, 'center_theta', 0.0)
        tx = tumor_r * math.cos(tumor_theta)
        tz = tumor_r * math.sin(tumor_theta)
        ty = tumor.center_s
        
        distance = math.sqrt((bx-tx)**2 + (by-ty)**2 + (bz-tz)**2)
    else:
        # Backward-compatible 1D: arc-length distance only
        distance = abs(s - tumor.center_s)
    
    if distance > tumor.radius * 1.5:
        return tumor.stiffness_healthy
    
    # Sigmoid transition at tumor boundary
    # Sharp transition over ~1mm at tumor edge
    x = (distance - tumor.radius) / (0.001)  # 1mm transition width
    fraction = 1.0 / (1.0 + math.exp(x * 5))  # sigmoid
    
    return tumor.stiffness_healthy + fraction * (tumor.stiffness_core - tumor.stiffness_healthy)'''

if old_stiffness in code:
    code = code.replace(old_stiffness, new_stiffness)
    
    # Add center_r_offset and center_theta to TumorConfig
    code = code.replace(
        "    center_s: float = 0.0      # arc-length position of tumor center on artery",
        "    center_s: float = 0.0      # arc-length position of tumor center on artery\n"
        "    center_r_offset: float = 3.6e-3  # tumor center offset from artery wall (60% of 6mm radius)\n"
        "    center_theta: float = 0.0  # angular position of tumor center")
    
    with open('tumor.py', 'w') as f:
        f.write(code)
    print("✅ tumor.py: 3D sphere model (backward compatible)")
else:
    print("❌ Pattern not found — check tumor.py manually")

# Verify
import py_compile
try:
    py_compile.compile('tumor.py', doraise=True)
    print("✅ Compiles clean")
except Exception as e:
    print(f"❌ Syntax error: {e}")
