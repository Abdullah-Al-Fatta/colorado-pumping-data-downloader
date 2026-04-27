"""
=====================================================================================
Title:    Automated Download and Processing of Groundwater Pumping Data for Colorado
Author:   Abdullah Al Fatta
Purpose:
    Downloads groundwater pumping time series for all pumping structures
    (WELL, WELL GROUP, WELL FIELD) in the specified Colorado water division(s)
    using the Colorado DWR CDSS API (via cdsspy). Merges all downloaded chunks,
    attaches latitude/longitude coordinates from structure metadata, and
    produces a final cleaned dataset for analysis.

Workflow:
    1. Download structure metadata for the selected divisions.
    2. Filter only pumping structures (WELL, WELL GROUP, WELL FIELD).
    3. Extract all unique WDIDs.
    4. Download annual diversion (pumping) records in chunks.
    5. Merge all downloaded chunk files.
    6. Join pumping data with structure coordinates.
    7. Export final dataset.

Reference: https://github.com/anguswg-ucsb/cdsspy
=====================================================================================
"""

import argparse
import glob
import math
import os
import time
from datetime import datetime
from pathlib import Path

import cdsspy
import pandas as pd


# =============================================================================
# Configuration
# =============================================================================

# Default Colorado water divisions to download (1 through 7 covers the full state).
# San Luis Valley = Division 3.
DEFAULT_DIVISIONS = list(range(1, 8))

# CDSS recommends limiting batched requests to avoid timeouts.
DEFAULT_CHUNK_SIZE = 100

# Pumping structure types in the CDSS structure database.
PUMPING_STRUCTURE_TYPES = ["WELL", "WELL GROUP", "WELL FIELD"]


# =============================================================================
# Functions
# =============================================================================

def download_structures(divisions):
    """Download structure metadata for the given water divisions."""
    print(f"Downloading structure metadata for divisions: {divisions}")
    structures = cdsspy.get_structures(division=divisions)
    structures["wdid"] = structures["wdid"].astype(str)
    return structures


def filter_pumping_structures(structures):
    """Keep only pumping structures (WELL, WELL GROUP, WELL FIELD)."""
    gw_structures = structures[
        structures["structureType"].isin(PUMPING_STRUCTURE_TYPES)
    ].copy()
    print(f"Found {len(gw_structures)} pumping structures.")
    return gw_structures


def download_pumping_chunks(wdids, output_dir, chunk_size=DEFAULT_CHUNK_SIZE):
    """Download annual pumping records in chunks and save each to CSV."""
    num_chunks = math.ceil(len(wdids) / chunk_size)
    print(f"\nTotal WDIDs: {len(wdids)}")
    print(f"Downloading in {num_chunks} chunks of up to {chunk_size}...\n")

    for i in range(num_chunks):
        chunk = wdids[i * chunk_size : (i + 1) * chunk_size]
        print(f"Processing chunk {i+1} of {num_chunks} ({len(chunk)} WDIDs)")

        try:
            diversion_rec = cdsspy.get_structures_divrec_ts(
                wdid=chunk,
                wc_identifier="diversion",
                timescale="year",
            )
            out_file = output_dir / f"diversion_records_chunk_{i+1}.csv"
            diversion_rec.to_csv(out_file, index=False)
            print(f"  Saved: {out_file.name}")
        except Exception as e:
            print(f"  Failed on chunk {i+1}: {e}")

        # Pause to avoid rate limits
        time.sleep(1)


def merge_chunks(output_dir, merged_path):
    """Merge all chunked CSV files into a single DataFrame and save."""
    csv_files = sorted(glob.glob(str(output_dir / "diversion_records_chunk_*.csv")))
    if not csv_files:
        raise FileNotFoundError(f"No chunk files found in {output_dir}")

    print(f"\nMerging {len(csv_files)} chunk files...")
    dfs = []
    for f in csv_files:
        try:
            dfs.append(pd.read_csv(f))
            print(f"  Loaded: {os.path.basename(f)}")
        except Exception as e:
            print(f"  Failed to load {f}: {e}")

    if not dfs:
        raise RuntimeError("No chunk files could be loaded.")

    merged_df = pd.concat(dfs, ignore_index=True)
    merged_df.to_csv(merged_path, index=False)
    print(f"\nMerged dataset saved to: {merged_path}")
    return merged_df


def attach_coordinates(pumping_df, structures):
    """Attach latitude/longitude from structure metadata to pumping records."""
    pumping_df["wdid"] = pumping_df["wdid"].astype(str).str.zfill(7)
    structures["wdid"] = structures["wdid"].astype(str)

    merged = pumping_df.merge(
        structures[["wdid", "latdecdeg", "longdecdeg"]],
        on="wdid",
        how="left",
    )
    merged = merged.rename(columns={
        "dataMeasDate": "irr_year",
        "dataValue": "ann_amt",
        "latdecdeg": "LatDecDeg",
        "longdecdeg": "LongDecDeg",
    })
    return merged


# =============================================================================
# Main
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Download Colorado DWR groundwater pumping data via CDSS API."
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="./data",
        help="Output directory for downloaded data (default: ./data).",
    )
    parser.add_argument(
        "--divisions",
        type=int,
        nargs="+",
        default=DEFAULT_DIVISIONS,
        help="Water divisions to download (default: 1 2 3 4 5 6 7).",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=DEFAULT_CHUNK_SIZE,
        help=f"WDIDs per request chunk (default: {DEFAULT_CHUNK_SIZE}).",
    )
    parser.add_argument(
        "--skip-download",
        action="store_true",
        help="Skip downloading and only merge existing chunk files.",
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    final_dir = output_dir / "final_data"
    final_dir.mkdir(exist_ok=True)

    # 1. Structure metadata
    structures = download_structures(args.divisions)
    gw_structures = filter_pumping_structures(structures)
    wdids = gw_structures["wdid"].unique().tolist()

    # 2. Download pumping records in chunks
    if not args.skip_download:
        download_pumping_chunks(wdids, output_dir, chunk_size=args.chunk_size)

    # 3. Merge chunk files
    merged_path = final_dir / "merged_diversion_records.csv"
    merged_df = merge_chunks(output_dir, merged_path)

    # 4. Attach coordinates and rename columns
    merged_df = attach_coordinates(merged_df, structures)

    # 5. Export final dataset (date-stamped)
    today = datetime.now().strftime("%Y%m%d")
    final_path = final_dir / f"{today}_merged_diversion_records.csv"
    merged_df.to_csv(final_path, index=False)

    print(f"\nFinal dataset saved to:\n{final_path}")
    print(f"Rows: {len(merged_df):,}")


if __name__ == "__main__":
    main()
