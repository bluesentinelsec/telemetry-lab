"""Count completed writes to the vendor's own marker handles (dissect.etl 3.14)."""
import argparse
import json
from pathlib import Path
import struct
from uuid import UUID

from dissect.etl import ETL

KERNEL_FILE = UUID("edd08927-9cc4-4e65-b970-c2560fb5c289")


def marker_writes(trace, receipt):
    # The Server 2025 traces contain the x64 Create/Write/Close v1 and OperationEnd v0 templates.
    marker_keys = set()
    marker_objects = set()
    requests = {}
    completed = []
    marker_suffix = "\\lab\\blocking-probe\\marker.txt"
    with trace.open("rb") as source:
        headers = [record.header for record in ETL(source)]
        file_events = [h for h in headers if hasattr(h, "descriptor") and UUID(bytes_le=h.header.ProviderId) == KERNEL_FILE]
        for header in sorted(file_events, key=lambda h: h.time_delta):
            event_id = header.header.Id
            data = header.payload
            if not header.is_64bit:
                raise ValueError("Unexpected trace architecture")
            if event_id in (10, 11) and header.version == 0:
                key = struct.unpack_from("<Q", data)[0]
                marker_keys.discard(key)
                name = bytes(data[8:]).decode("utf-16-le").rstrip("\0").casefold()
                if event_id == 10 and name.endswith(marker_suffix):
                    marker_keys.add(key)
            if header.process_id != receipt["vendor_pid"]:
                continue
            if event_id == 12 and header.version == 1:
                handle = struct.unpack_from("<Q", data, 8)[0]
                marker_objects.discard(handle)
                path = bytes(data[32:]).decode("utf-16-le").rstrip("\0").casefold()
                if path.endswith(marker_suffix):
                    marker_objects.add(handle)
            elif event_id == 14 and header.version == 1:
                marker_objects.discard(struct.unpack_from("<Q", data, 8)[0])
            elif event_id == 16 and header.version == 1:
                offset, request, handle, key = struct.unpack_from("<QQQQ", data)
                if handle in marker_objects or key in marker_keys:
                    if request in requests:
                        raise ValueError("Overlapping trace request IDs")
                    size = struct.unpack_from("<I", data, 36)[0]
                    requests[request] = (offset, size)
            elif event_id == 24 and header.version == 0:
                request, _, status = struct.unpack_from("<QQI", data)
                write = requests.pop(request, None)
                if write is not None:
                    completed.append((*write, status))
    return dict(trial=receipt["trial"], vendor_pid=receipt["vendor_pid"],
                completed_marker_writes=len(completed), pending_writes=len(requests),
                successful_full_marker_writes=sum(row == (0, 8192, 0) for row in completed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    directory = parser.parse_args().evidence
    rows = []
    for arm in ["A1-marker", "B-reference", "A2-marker"]:
        receipt = json.loads((directory / (arm + ".json")).read_text(encoding="utf-8-sig"))
        rows.append(marker_writes(directory / (arm + "-fileio.etl"), receipt))
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
