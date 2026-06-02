"""Tests for AI model architectures and loading."""
import math
import pytest

# Check if PyTorch is available
try:
    import torch
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False

from ai_models import TORCH_AVAILABLE

# Skip all tests if PyTorch isn't available
pytestmark = pytest.mark.skipif(not HAS_TORCH, reason="PyTorch not available")


def test_torch_available():
    """PyTorch should be importable in chrono_env"""
    assert TORCH_AVAILABLE is True


def test_cnn_architecture():
    """CNN should accept 8 inputs and produce 4 class outputs"""
    from ai_models import TissueCNN
    model = TissueCNN(n_in=8, n_classes=4)
    x = torch.randn(2, 8)  # batch>1 for BatchNorm
    out = model(x)
    assert out.shape == (2, 4), f"Expected (1,4), got {out.shape}"


def test_cnn_param_count():
    """CNN should be small (~58KB)"""
    from ai_models import TissueCNN
    model = TissueCNN()
    params = sum(p.numel() for p in model.parameters())
    assert params < 15000, f"CNN should be small, got {params} params"


def test_bc_architecture():
    """BC should accept 8 inputs and produce 4 action outputs"""
    from ai_models import BehavioralCloning
    model = BehavioralCloning(n_in=8, n_actions=4)
    x = torch.randn(2, 8)  # batch>1 for BatchNorm
    out = model(x)
    assert out.shape == (2, 4)


def test_ppo_architecture():
    """PPO should accept 12-dim state and produce policy + value"""
    from ai_models import PPOAgent
    model = PPOAgent(state_dim=12, hidden=[128, 64], n_actions=4)
    x = torch.randn(1, 12)
    policy, value = model(x)
    assert policy.shape == (1, 4), f"Policy shape wrong: {policy.shape}"
    assert value.shape == (1, 1), f"Value shape wrong: {value.shape}"


def test_ppo_policy_sums_to_one():
    """PPO policy output should be valid probability distribution"""
    from ai_models import PPOAgent
    model = PPOAgent()
    x = torch.randn(1, 12)
    policy, _ = model(x)
    assert abs(policy.sum().item() - 1.0) < 1e-5, "Policy should sum to 1"


def test_ppo_act():
    """PPO act should return valid action, policy, and value"""
    from ai_models import PPOAgent
    model = PPOAgent()
    x = torch.randn(1, 12)
    action, policy, value = model.act(x)
    assert 0 <= action < 4, f"Action should be 0-3, got {action}"
    assert len(policy) == 4
    assert isinstance(value, float)


def test_unet_architecture():
    """U-Net should accept 1×256×256 and produce 7×256×256"""
    from ai_models import UNet
    model = UNet(in_channels=1, n_classes=7)
    x = torch.randn(1, 1, 256, 256)
    out = model(x)
    assert out.shape == (1, 7, 256, 256), f"Expected (1,7,256,256), got {out.shape}"


def test_unet_param_count():
    """U-Net should have ~31M parameters"""
    from ai_models import UNet
    model = UNet()
    params = sum(p.numel() for p in model.parameters())
    assert 25e6 < params < 40e6, f"Expected ~31M params, got {params/1e6:.1f}M"


def test_model_loader_status():
    """Model loader should report which files exist"""
    from ai_models import ModelLoader
    loader = ModelLoader()
    status = loader.status()
    assert isinstance(status, dict)
    assert 'CNN' in status
    assert 'PPO' in status
    assert 'UNet' in status
    print(f"  Model status: {status}")


def test_model_loader_missing_dir():
    """Loader with nonexistent dir should handle gracefully"""
    from ai_models import ModelLoader
    loader = ModelLoader("/nonexistent/path")
    status = loader.status()
    assert all(v is False for v in status.values())


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
