"""#709: after a Battery Calibration command, GivTCP cached "enable" or "disable" as the select's value. Neither is one of
its options (Off, Start, Charge Only, Running), so Home Assistant rejected it and the select showed Off until the next
read."""
import pytest
from GivLUT import GivLUT


@pytest.fixture(autouse=True)
def restore_settings_class(monkeypatch):
    import settings

    # Intentionally register the same value: writes reload settings during tests.
    monkeypatch.setattr(settings, "GiV_Settings", settings.GiV_Settings)


@pytest.mark.parametrize("state", ["Start", "Charge Only", "Off"])
def test_the_option_chosen_is_cached(plants, state):
    outcome = plants.get("hybrid_gen2").run_case("direct", [("setBatteryCalibration", {"state": state})])[0]
    assert "success" in outcome["result"]["result"]
    calibration = GivLUT.get_regcache()[-1]["Control"]["Battery_Calibration"]
    assert calibration == state and calibration in GivLUT.battery_calibration
