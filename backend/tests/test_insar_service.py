import pytest
import numpy as np
from app.services.insar_service import (
    InSARService,
    SENTINEL1_C_BAND_WAVELENGTH_MM,
    SUBSIDENCE_ALERT_MM_YR
)

def test_phase_to_los_displacement_physics():
    # 2*pi phase difference should equal -lambda / 2
    # d = - (lambda / 4*pi) * (2*pi) = - lambda / 2
    expected_displacement = - (SENTINEL1_C_BAND_WAVELENGTH_MM / 2.0)
    calculated_disp = InSARService.phase_to_los_displacement_mm(2.0 * np.pi)
    assert abs(calculated_disp - expected_displacement) < 0.05

def test_annual_velocity_calculation():
    # -10 mm displacement over 182.625 days (0.5 years) should equal -20 mm/yr
    velocity = InSARService.calculate_annual_velocity_mm_yr(-10.0, 182)
    assert abs(velocity - (-20.07)) < 0.5

def test_complex_coherence_calculation():
    # Identical signals should have coherence = 1.0
    arr1 = np.ones((20, 20), dtype=np.complex128)
    arr2 = np.ones((20, 20), dtype=np.complex128)
    coh_mat, mean_coh = InSARService.calculate_complex_coherence(arr1, arr2)
    assert abs(mean_coh - 1.0) < 0.001

    # Completely orthogonal random noise should have low coherence
    np.random.seed(42)
    noise1 = np.random.randn(50, 50) + 1j * np.random.randn(50, 50)
    noise2 = np.random.randn(50, 50) + 1j * np.random.randn(50, 50)
    _, noise_coh = InSARService.calculate_complex_coherence(noise1, noise2)
    assert noise_coh < 0.25

def test_process_sentinel1_temporal_pair_output():
    res = InSARService.process_sentinel1_temporal_pair(16.5, 80.6, temporal_baseline_days=12)
    assert res["processing_mode"] == "Sentinel-1 DInSAR / SBAS Multi-Temporal Processing"
    assert "los_displacement_mm" in res
    assert "annualized_velocity_mm_yr" in res
    assert "interferometric_coherence" in res
    assert res["interferometric_coherence"] > 0.0

def test_farm_stability_assessment():
    stability = InSARService.assess_farm_ground_stability(16.5, 80.6)
    assert "sar_phase_coherence_str" in stability
    assert "los_displacement_str" in stability
    assert "annual_velocity_str" in stability
    assert "surface_rupture_index_str" in stability
    assert "insar_raw_metrics" in stability
