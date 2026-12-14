"""Deterministic synthetic NDC-v2 binary records, read by real NewareNDA.

Not a production measurement and not a substitute for supplier sample validation.
"""
import struct
import zipfile
from datetime import datetime, timedelta
from pathlib import Path


def write_synthetic_ndax(path, currents=(30, 26, 15, 6), *, omit_measured=(), freezer=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    header = bytearray(517)
    header[0], header[2] = 1, 2
    records = []
    start = datetime(2026, 12, 11, 10)

    def append(cycle, step, status, current, voltage, capacity):
        record = bytearray(94)
        record[:8] = b'\x55NDAUDIT'
        index = len(records) + 1
        struct.pack_into('<IIBB', record, 8, index, cycle, step, status)
        struct.pack_into('<Qii', record, 23, index * 1000, round(voltage * 10000), round(current / .01))
        struct.pack_into('<qqqq', record, 43, 0, round(capacity * 3600 / .01), 0, 0)
        stamp = start + timedelta(seconds=index)
        struct.pack_into('<HBBBBB', record, 75, stamp.year, stamp.month, stamp.day, stamp.hour, stamp.minute, stamp.second)
        struct.pack_into('<i', record, 82, 100)
        records.append(record)

    for cycle in range(9):
        voltage = 3.2 - cycle * .2
        append(cycle, cycle * 3 + 1, 2, -1, voltage + .1, 0)
        append(cycle, cycle * 3 + 1, 2, -1, voltage, 60)
        append(cycle, cycle * 3 + 2, 4, 0, voltage + .1, 0)
        for current in currents:
            if current not in omit_measured:
                append(cycle, cycle * 3 + 3, 16, -current, voltage + .01, 0)
                append(cycle, cycle * 3 + 3, 16, -current, voltage, .001)
                append(cycle, cycle * 3 + 3, 16, 0, voltage + .1, .001)
    pulse_xml = ''.join(f'<Pulse{i} Value="-{current}"/>' for i, current in enumerate(currents, 1))
    recipe = f'<root><config><Step_Info><Step1><PulseData Count="{len(currents)}">{pulse_xml}</PulseData></Step1></Step_Info></config></root>'
    name = 'Freezer.xml' if freezer else 'Room.xml'
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('data.ndc', header + b''.join(records))
        archive.writestr('Step.xml', recipe)
        archive.writestr('TestInfo.xml', f'<root><config><TestInfo StepName="{name}"/></config></root>')
    return path
