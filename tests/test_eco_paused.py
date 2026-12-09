"""#719: Eco (Paused) was Eco with a 100% battery reserve, which Hybrid Gen 2 and Gen 3 reject (HR 110 times out). On
those it's now Eco with pause mode PauseDischarge, and only read back as Eco (Paused) when GivTCP set it that way, as
pause mode in Eco is also how Predbat holds the battery."""
import os

import pytest
from givenergy_modbus.model.register import HR

from GivLUT import GivLUT


@pytest.fixture(autouse=True)
def restore_settings_class(monkeypatch):
    import settings

    # Intentionally register the same value: writes reload settings during tests.
    monkeypatch.setattr(settings, "GiV_Settings", settings.GiV_Settings)


@pytest.fixture(autouse=True)
def no_marker():
    if os.path.exists(GivLUT.ecopausedfile):
        os.remove(GivLUT.ecopausedfile)
    yield
    if os.path.exists(GivLUT.ecopausedfile):
        os.remove(GivLUT.ecopausedfile)


def writes(outcome, register):
    return [value for _dev, reg, value in outcome["writes"] if reg == register]


def test_gen2_eco_paused_is_pause_mode_and_eco_clears_it(plants):
    paused, eco = plants.get("hybrid_gen2").run_case("direct", [("setBatteryMode", {"mode": "Eco (Paused)"}),
                                                                ("setBatteryMode", {"mode": "Eco"})])
    assert "success" in paused["result"]["result"]
    assert 100 not in writes(paused, 110)              # the reserve it rejects
    assert writes(paused, 318) == [2]                  # PauseDischarge
    assert writes(eco, 318) == [0]                     # back to Disabled


def test_gen2_eco_leaves_a_pause_set_by_something_else(plants):
    # As Predbat holds the battery: pause mode set directly, then Eco
    pause, eco = plants.get("hybrid_gen2").run_case("direct", [("setBatteryPauseMode", {"state": "PauseDischarge"}),
                                                               ("setBatteryMode", {"mode": "Eco"})])
    assert writes(pause, 318) == [2]
    assert writes(eco, 318) == []


def test_gen1_eco_paused_is_still_a_full_reserve(plants):
    paused, = plants.get("hybrid_gen1").run_case("direct", [("setBatteryMode", {"mode": "Eco (Paused)"})])
    assert writes(paused, 110) == [100] and writes(paused, 318) == []


def read_mode(plants, pause_mode, marker):
    session = plants.get("hybrid_gen2")
    session.activate(session.state)
    try:
        cache = session.plant.register_caches[session.plant.capabilities.inverter_address]
        cache[HR(27)], cache[HR(59)], cache[HR(318)] = 1, 0, pause_mode     # Eco, discharge off
        if marker:
            open(GivLUT.ecopausedfile, "w").close()
        return session.read_cycle()["output"]["Control"]["Mode"]
    finally:
        session.activate(session.state)


def test_gen2_reads_back_eco_paused_only_when_givtcp_set_it(plants):
    assert read_mode(plants, 2, marker=True) == "Eco (Paused)"
    assert read_mode(plants, 2, marker=False) == "Eco"      # eg. Predbat's pause: not reported as a mode change
    assert read_mode(plants, 0, marker=True) == "Eco"
