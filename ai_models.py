"""
ANLS AI Models
===============
Loading and inference wrappers for all trained neural networks.

Four models:
  CNN  — Tissue classifier (8 inputs → 4 classes, 58KB, 100% train acc)
  BC   — Behavioral cloning navigator (8 inputs → 4 actions, 42KB, 90.7% acc)
  PPO  — Reinforcement learning agent (12-dim state → 4 actions + value, 794.7 reward)
  UNet — Ultrasound segmentation (1×256×256 → 7×256×256, 31M params, 99.1% val acc)

All models are PyTorch (.pth files). Loading is done lazily —
models are only loaded when first needed.

The AI pipeline:
  1. CNN classifies local tissue type from back-EMF sensor readings
  2. Evidence accumulator integrates CNN outputs over time (Bayesian)
  3. When evidence > 0.35, PPO decides: enter capillary or continue
  4. U-Net provides external ultrasound-based guidance (separate channel)
"""
import os
from typing import Optional, Dict, Any
from pathlib import Path

# PyTorch import — may not be available in all environments
try:
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    print("⚠️  PyTorch not available — AI models disabled")

from constants import CNN_CLASSES, BC_ACTIONS, PPO_STATE_DIM, PPO_HIDDEN


# ════════════════════════════════════════
# MODEL ARCHITECTURES
# ════════════════════════════════════════

if TORCH_AVAILABLE:
    class TissueCNN(nn.Module):
        """
        Tissue classifier from back-EMF sensor readings.
        
        Input: 8 features (stiffness, phase lag, amplitude, frequency,
               flow velocity, evidence, distance, time)
        Output: 4 classes (healthy_artery, tumor_ecm, capillary, healthy_tissue)
        
        Architecture: 8 → 32 → 16 → 4 (simple MLP)
        Performance: 100% training accuracy (small dataset caveat)
        """
        def __init__(self, n_in=8, n_classes=CNN_CLASSES):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(n_in, 32),
                nn.ReLU(),
                nn.Linear(32, 16),
                nn.ReLU(),
                nn.Linear(16, n_classes),
            )
        
        def forward(self, x):
            return self.net(x)
    
    
    class BehavioralCloning(nn.Module):
        """
        Behavioral cloning navigator.
        
        Input: 8 features (same as CNN)
        Output: 4 actions (continue, enter_cap, increase_freq, decrease_freq)
        
        Trained by imitating expert demonstrations from successful trials.
        Performance: 90.7% held-out accuracy
        """
        def __init__(self, n_in=8, n_actions=BC_ACTIONS):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(n_in, 32),
                nn.ReLU(),
                nn.Linear(32, 16),
                nn.ReLU(),
                nn.Linear(16, n_actions),
            )
        
        def forward(self, x):
            return self.net(x)
    
    
    class PPOAgent(nn.Module):
        """
        Proximal Policy Optimization navigation agent.
        
        Input: 12-dimensional state vector:
          [back_EMF_amplitude, phase_lag, evidence, stiffness_proxy,
           flow_velocity, collision_frequency, time_since_cap,
           capillary_proximity, wall_adhesion, capillary_density,
           bot_velocity, remaining_treatment_time]
        
        Output: 4 action probabilities + 1 value estimate
        
        Architecture: 12 → 128 → 64 → (4 + 1)
        Performance: peak reward 794.7, kills improved 22→42
        
        Ref: Schulman et al. 2017, "Proximal Policy Optimization Algorithms"
        """
        def __init__(self, state_dim=PPO_STATE_DIM, hidden=PPO_HIDDEN,
                     n_actions=BC_ACTIONS):
            super().__init__()
            self.shared = nn.Sequential(
                nn.Linear(state_dim, hidden[0]),
                nn.ReLU(),
                nn.Linear(hidden[0], hidden[1]),
                nn.ReLU(),
            )
            self.policy_head = nn.Linear(hidden[1], n_actions)
            self.value_head = nn.Linear(hidden[1], 1)
        
        def forward(self, x):
            shared = self.shared(x)
            policy = torch.softmax(self.policy_head(shared), dim=-1)
            value = self.value_head(shared)
            return policy, value
        
        def act(self, state_tensor):
            """Select action from policy distribution."""
            with torch.no_grad():
                policy, value = self.forward(state_tensor)
                action = torch.multinomial(policy, 1).item()
            return action, policy.numpy().flatten(), value.item()
    
    
    class UNet(nn.Module):
        """
        U-Net for ultrasound tissue segmentation.
        
        Input: 1×256×256 (grayscale synthetic ultrasound)
        Output: 7×256×256 (per-pixel class probabilities)
        
        7 classes: background, artery_lumen, vessel_wall, tumor_mass,
                   capillary, microbot, healthy_tissue
        
        Architecture: 4-level encoder-decoder with skip connections
        Parameters: ~31M
        Performance: 99.1% validation accuracy on synthetic data
        
        Note: Trained on synthetic ultrasound frames only.
        Domain gap to real clinical ultrasound is unknown.
        This is an acknowledged limitation.
        """
        def __init__(self, in_channels=1, n_classes=7):
            super().__init__()
            
            def conv_block(in_c, out_c):
                return nn.Sequential(
                    nn.Conv2d(in_c, out_c, 3, padding=1),
                    nn.BatchNorm2d(out_c),
                    nn.ReLU(inplace=True),
                    nn.Conv2d(out_c, out_c, 3, padding=1),
                    nn.BatchNorm2d(out_c),
                    nn.ReLU(inplace=True),
                )
            
            # Encoder
            self.e1 = conv_block(in_channels, 64)
            self.e2 = conv_block(64, 128)
            self.e3 = conv_block(128, 256)
            self.e4 = conv_block(256, 512)
            
            # Bridge
            self.bridge = conv_block(512, 1024)
            
            # Decoder
            self.u4 = nn.ConvTranspose2d(1024, 512, 2, stride=2)
            self.d4 = conv_block(1024, 512)
            self.u3 = nn.ConvTranspose2d(512, 256, 2, stride=2)
            self.d3 = conv_block(512, 256)
            self.u2 = nn.ConvTranspose2d(256, 128, 2, stride=2)
            self.d2 = conv_block(256, 128)
            self.u1 = nn.ConvTranspose2d(128, 64, 2, stride=2)
            self.d1 = conv_block(128, 64)
            
            # Output
            self.out = nn.Conv2d(64, n_classes, 1)
            
            self.pool = nn.MaxPool2d(2)
        
        def forward(self, x):
            # Encoder
            e1 = self.e1(x)
            e2 = self.e2(self.pool(e1))
            e3 = self.e3(self.pool(e2))
            e4 = self.e4(self.pool(e3))
            
            # Bridge
            b = self.bridge(self.pool(e4))
            
            # Decoder with skip connections
            d4 = self.d4(torch.cat([self.u4(b), e4], dim=1))
            d3 = self.d3(torch.cat([self.u3(d4), e3], dim=1))
            d2 = self.d2(torch.cat([self.u2(d3), e2], dim=1))
            d1 = self.d1(torch.cat([self.u1(d2), e1], dim=1))
            
            return self.out(d1)


# ════════════════════════════════════════
# MODEL LOADER
# ════════════════════════════════════════

class ModelLoader:
    """
    Lazy loader for all AI models.
    
    Models are loaded from .pth files only when first accessed.
    Handles missing files gracefully (returns None).
    
    Usage:
        loader = ModelLoader("/path/to/ANLS_Mechanical_Lysis")
        cnn = loader.get_cnn()
        ppo = loader.get_ppo()
    """
    def __init__(self, project_dir: str = None):
        if project_dir is None:
            project_dir = os.path.expanduser(
                "~/Downloads/ANLS_Mechanical_Lysis")
        self.project_dir = Path(project_dir)
        self._cache: Dict[str, Any] = {}
    
    def _load(self, model_class, path: Path, key: str, **kwargs):
        """Load a model from .pth file with caching."""
        if key in self._cache:
            return self._cache[key]
        
        if not TORCH_AVAILABLE:
            print(f"⚠️  Cannot load {key}: PyTorch not available")
            return None
        
        if not path.exists():
            print(f"⚠️  Model file not found: {path}")
            return None
        
        try:
            model = model_class(**kwargs)
            state_dict = torch.load(path, map_location='cpu', weights_only=True)
            model.load_state_dict(state_dict)
            model.eval()
            params = sum(p.numel() for p in model.parameters())
            print(f"✅ Loaded {key}: {params:,} parameters from {path.name}")
            self._cache[key] = model
            return model
        except Exception as e:
            print(f"❌ Failed to load {key}: {e}")
            return None
    
    def get_cnn(self) -> Optional[Any]:
        """Load tissue classifier CNN."""
        # Try multiple known paths
        for subpath in ["tissue_cnn_3class.pth", 
                        "chrono_batch_2k/tissue_cnn_3class.pth",
                        "models/tissue_cnn.pth"]:
            path = self.project_dir / subpath
            if path.exists():
                return self._load(TissueCNN, path, "CNN")
        print("⚠️  CNN model file not found")
        return None
    
    def get_bc(self) -> Optional[Any]:
        """Load behavioral cloning navigator."""
        for subpath in ["policy_bc.pth",
                        "chrono_batch_2k/policy_bc.pth",
                        "models/policy_bc.pth"]:
            path = self.project_dir / subpath
            if path.exists():
                return self._load(BehavioralCloning, path, "BC")
        print("⚠️  BC model file not found")
        return None
    
    def get_ppo(self) -> Optional[Any]:
        """Load PPO reinforcement learning agent."""
        for subpath in ["ppo_nav_best.pth",
                        "models/ppo_nav_best.pth"]:
            path = self.project_dir / subpath
            if path.exists():
                return self._load(PPOAgent, path, "PPO")
        print("⚠️  PPO model file not found")
        return None
    
    def get_unet(self) -> Optional[Any]:
        """
        Load U-Net segmentation model.
        
        Note: The saved model may use different layer naming than
        this class definition. If loading fails with key mismatch,
        the model architecture needs to match the training code.
        """
        for subpath in ["data/frames/unet_best.pth",
                        "unet_best.pth",
                        "models/unet_best.pth"]:
            path = self.project_dir / subpath
            if path.exists():
                return self._load(UNet, path, "UNet")
        print("⚠️  U-Net model file not found")
        return None
    
    def status(self) -> Dict[str, bool]:
        """Check which models are available (without loading)."""
        result = {}
        for name, patterns in [
            ("CNN", ["tissue_cnn_3class.pth", "chrono_batch_2k/tissue_cnn_3class.pth"]),
            ("BC", ["policy_bc.pth", "chrono_batch_2k/policy_bc.pth"]),
            ("PPO", ["ppo_nav_best.pth"]),
            ("UNet", ["data/frames/unet_best.pth", "unet_best.pth"]),
        ]:
            found = any((self.project_dir / p).exists() for p in patterns)
            result[name] = found
        return result
