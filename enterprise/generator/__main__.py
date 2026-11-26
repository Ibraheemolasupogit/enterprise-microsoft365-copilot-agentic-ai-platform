"""Generate synthetic enterprise dataset."""

from enterprise.generator.engine import write_outputs


def main() -> int:
    result = write_outputs()
    manifest = result["manifest"]
    print(f"Wrote canonical_dataset.json ({sum(manifest['record_counts'].values())} records)")
    print(f"Manifest checksum: {manifest['checksum_sha256']}")
    print(f"Scenarios: {', '.join(manifest['scenario_keys'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())