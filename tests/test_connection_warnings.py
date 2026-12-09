"""#720: some dongles close every idle connection, and the Modbus library recovers each time. Its summary of those drops
("recovering transparently each time") was a warning every 5 minutes on a system that was working fine."""
import logging

import pytest

import read


@pytest.fixture
def read_logger_level():
    # Set the GivTCP log level for a test (setLevel, which also clears the logger's cached levels), and put it back
    logger = logging.getLogger("read_logger")
    before = logger.level
    yield logger.setLevel
    logger.setLevel(before)


def passes(message, level=logging.WARNING):
    record = logging.LogRecord("givenergy_modbus.client.client", level, __file__, 1, message, None, None)
    return read._ConnectionWarnings().filter(record), record


SUMMARY = ("network_consumer: connection lost (reader at EOF) — 6 drops since the previous warning, "
           "recovering transparently each time")


def test_recovered_drops_hidden_at_info(read_logger_level):
    read_logger_level(logging.INFO)
    assert passes(SUMMARY)[0] is False


def test_recovered_drops_shown_as_debug_at_debug(read_logger_level):
    read_logger_level(logging.DEBUG)
    shown, record = passes(SUMMARY)
    assert shown and record.levelno == logging.DEBUG


def test_a_single_drop_still_warns(read_logger_level):
    read_logger_level(logging.INFO)
    shown, record = passes("network_consumer: connection lost (reader at EOF)")
    assert shown and record.levelno == logging.WARNING
