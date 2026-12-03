"""Convert the Natural Earth 1:50m coastline archive to display-only GeoJSON."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
from zipfile import ZipFile


SOURCE_SHA256 = "640f805509b822f57f4840a2e18d9ff2412cf1cf6976124701c2789436166fde"


def lines_from_shapefile(data):
    offset = 100
    while offset < len(data):
        _, words = struct.unpack_from(">2i", data, offset)
        end = offset + 8 + words * 2
        record = memoryview(data)[offset + 8:end]
        shape_type, = struct.unpack_from("<i", record)
        if shape_type != 3:
            raise ValueError(f"Expected a PolyLine shape, got {shape_type}")
        parts, points = struct.unpack_from("<2i", record, 36)
        starts = (*struct.unpack_from(f"<{parts}i", record, 44), points)
        coordinates = [
            [round(lon, 4), round(lat, 4)]
            for lon, lat in struct.iter_unpack("<2d", record[44 + parts * 4:])
        ]
        if len(coordinates) != points or starts[0] != 0:
            raise ValueError("Invalid PolyLine coordinate or part count")
        for start, stop in zip(starts[:-1], starts[1:], strict=True):
            line = coordinates[start:stop]
            if len(line) < 2:
                raise ValueError("A coastline part needs at least two coordinates")
            yield line
        offset = end


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source_digest = hashlib.sha256(args.archive.read_bytes()).hexdigest()
    if source_digest != SOURCE_SHA256:
        raise ValueError(f"Unexpected Natural Earth archive checksum {source_digest}")
    with ZipFile(args.archive) as source:
        version_file = "ne_50m_coastline.VERSION.txt"
        version = source.read(version_file).decode("ascii").strip()
        if version != "4.1.0":
            raise ValueError(f"Expected Natural Earth 4.1.0, got {version}")
        lines = list(lines_from_shapefile(source.read("ne_50m_coastline.shp")))
    features = [{"type": "Feature", "properties": {},
                 "geometry": {"type": "LineString", "coordinates": line}} for line in lines]
    collection = {"type": "FeatureCollection", "features": features}
    encoded = (json.dumps(collection, separators=(",", ":"), allow_nan=False) + "\n").encode()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(encoded)
    print(f"{len(lines)} lines, {sum(map(len, lines))} vertices, {len(encoded)} output bytes")
    print(f"Source SHA-256: {source_digest}")
    print(f"Output SHA-256: {hashlib.sha256(encoded).hexdigest()}")


if __name__ == "__main__":
    main()
