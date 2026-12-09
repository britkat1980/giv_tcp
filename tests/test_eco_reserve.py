"""#715: switching to Eco set the battery reserve to 4%. The library's Eco write includes a 4% reserve (HR 110), and 3.6
no longer put the saved reserve back, so the inverter ran on 4% until something set the reserve again."""
import pytest


@pytest.fixture(autouse=True)
def restore_settings_class(monkeypatch):
    import settings

    # Intentionally register the same value: writes reload settings during tests.
    monkeypatch.setattr(settings, "GiV_Settings", settings.GiV_Settings)


def reserve_writes(outcome):
    return [value for _dev, register, value in outcome["writes"] if register == 110]


@pytest.mark.parametrize("device", ["all_in_one", "hybrid_gen2"])
def test_eco_puts_back_the_reserve_just_set(plants, device):
    # As in the report: Predbat sets the reserve, then changes the mode to Eco straight away, before the next read
    session = plants.get(device)
    reserve, eco = session.run_case("direct", [("setBatteryReserve", {"reservePercent": "50"}),
                                               ("setBatteryMode", {"mode": "Eco"})])
    assert reserve_writes(reserve) == [50]
    assert reserve_writes(eco) == [50]          # once: not 4, and not 4 then 50
    assert "success" in eco["result"]["result"]


def test_eco_paused_still_sets_100(plants):
    # On a Gen 1: Gen 2 and Gen 3 don't take a 100% reserve, so use pause mode instead (#719, test_eco_paused.py)
    session = plants.get("hybrid_gen1")
    _reserve, paused, eco = session.run_case("direct", [("setBatteryReserve", {"reservePercent": "30"}),
                                                         ("setBatteryMode", {"mode": "Eco (Paused)"}),
                                                         ("setBatteryMode", {"mode": "Eco"})])
    assert reserve_writes(paused) == [100]
    # Eco (Paused)'s 100% isn't saved as the reserve to go back to
    assert reserve_writes(eco) == [30]
