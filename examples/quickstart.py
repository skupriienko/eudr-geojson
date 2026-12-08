"""Quickstart example for eudr-geojson."""

from eudr_geojson import validate_eudr_geojson


def main() -> None:
    fc = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"plot_id": "PLOT-001"},
                "geometry": {"type": "Point", "coordinates": [-60.0217, -3.1190]},
            }
        ],
    }
    report = validate_eudr_geojson(fc)
    print(f"Valid: {report.valid} | Plots: {len(report.plots)} | Findings: {len(report.findings)}")


if __name__ == "__main__":
    main()
