import os
from dataclasses import asdict, fields, make_dataclass
from tempfile import NamedTemporaryFile

FileWrite = make_dataclass("FileWrite", ["path", "data"], frozen=True, slots=True)


def encode(record):
    return asdict(record)


def decode(record_class, doc):
    known = {field.name for field in fields(record_class)}
    return record_class(**{name: value for name, value in doc.items() if name in known})


def write_atomic(file_write):
    with NamedTemporaryFile(dir=file_write.path.parent, prefix=".tmp-", delete=False) as f:
        f.write(file_write.data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, file_write.path)
