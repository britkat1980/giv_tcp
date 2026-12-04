"""A Gateway lists each All in One that reports a serial, whether or not it has charged today. The list used to test the
All in One's AC charge energy today, which reads 0 after midnight until it first charges, so it dropped the All in One,
serial and all, for part of every day"""
import json

from givenergy_modbus.model.register import IR

import read

def gateway_inverters(plants, registers):
    session = plants.get("gateway")
    session.activate(session.state)
    try:
        session.plant.register_caches[session.plant.capabilities.inverter_address].update(registers)
        result = json.loads(read.processData(session.plant))
        assert result["result"] == "Success processing data"
        return result["multi_output"]["Inverters"]
    finally:
        session.activate(session.state)

def test_all_in_ones_listed_before_they_have_charged_today(plants):
    inverters = gateway_inverters(plants, {IR(1705): 0, IR(1708): 0})
    assert sorted(inverters) == ["AIO_1", "AIO_2"]
    assert inverters["AIO_1"]["AIO_1_Serial_Number"] == "CH2414G000"
    assert inverters["AIO_1"]["AC_Charge_Energy_Today_kWh"] == 0

def test_slot_without_a_serial_not_listed(plants):
    # The capture's third slot has no All in One: it has no serial, so no AIO_3, whatever its charge counter reads
    inverters = gateway_inverters(plants, {IR(1711): 5})
    assert "AIO_3" not in inverters
