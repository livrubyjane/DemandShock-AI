import numpy as np
from ml.shock import ShockThresholds, classify, deviation

T = ShockThresholds(z_moderate=2, dev_moderate_pct=15, dev_high_pct=100, min_baseline=3, stock_cover_min=0.5)
# NB noise sd = sqrt(b + b^2/25): at b=100 sd ~ 22 units, so z = (f-b)/22.4


def test_deviation_formula():
    dev, z = deviation([150.0], [100.0])
    assert abs(dev[0] - 50.0) < 1e-9 and abs(z[0] - 50 / np.sqrt(100 + 400)) < 1e-9
    assert deviation([5.0], [0.0])[0][0] == 500.0         # baseline floored at 1 -> no division by zero


def test_labels_cover_all_five_classes():
    f = np.array([100, 150, 200, 52, 0, 103.0]); b = np.full(6, 100.0)
    assert list(classify(f, b, T)) == ["NORMAL", "MODERATE_SPIKE", "HIGH_SPIKE", "MODERATE_DROP", "HIGH_DROP", "NORMAL"]


def test_high_is_symmetric_in_ratio_and_high_drop_reachable():
    # z for drops is bounded (~ -5), so HIGH must not depend on a z gate: 0.45x baseline is HIGH_DROP, 2.1x is HIGH_SPIKE
    assert classify([45.0], [100.0], T)[0] == "HIGH_DROP" and classify([210.0], [100.0], T)[0] == "HIGH_SPIKE"


def test_low_volume_never_flagged():
    assert classify([5.0], [2.0], T)[0] == "NORMAL"       # baseline below min_baseline


def test_within_noise_is_normal():
    assert classify([1200.0], [1000.0], T)[0] == "NORMAL"  # +20% at b=1000 -> z ~ 1.0
    assert classify([7.0], [5.0], T)[0] == "NORMAL"        # +40% at b=5 -> z ~ 0.8
    assert classify([125.0], [100.0], T)[0] == "NORMAL"    # +25% at b=100 -> z ~ 1.1


def test_stock_guard_suppresses_drops_only():
    f = np.array([0.0, 200.0]); b = np.array([100.0, 100.0])
    assert list(classify(f, b, T, inv_cover=[0.0, 0.0])) == ["NORMAL", "HIGH_SPIKE"]
    assert list(classify(f, b, T, inv_cover=[5.0, 5.0])) == ["HIGH_DROP", "HIGH_SPIKE"]
    assert classify([0.0], [100.0], T, inv_cover=[np.nan])[0] == "HIGH_DROP"   # unknown cover: not suppressed
