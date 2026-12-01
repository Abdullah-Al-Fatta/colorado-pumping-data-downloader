# Colorado Groundwater Pumping Data Downloader

A Python utility for downloading and processing groundwater pumping (diversion) records for the State of Colorado from the [Colorado Decision Support Systems (CDSS) REST API](https://dwr.state.co.us/Rest/GET/Help), using the [`cdsspy`](https://github.com/anguswg-ucsb/cdsspy) Python client.

The script pulls annual pumping records for all pumping structures (`WELL`, `WELL GROUP`, `WELL FIELD`) in one or more Colorado water divisions, merges the results, attaches structure coordinates, and writes a single tidy CSV ready for analysis.

## Features

- Downloads metadata and annual pumping records for any combination of Colorado water divisions (1–7).
- Automatically chunks WDID lists to respect the CDSS API request limits.
- Merges all chunked downloads and joins lat/lon coordinates from the structure metadata.
- Date-stamps the final output file.
- Configurable via command-line arguments — no code edits required.

## Installation

Clone the repository and create the conda environment:

```bash
git clone https://github.com/<your-username>/colorado-pumping-data-downloader.git
cd colorado-pumping-data-downloader
conda env create -f environment.yml
conda activate cdss-pumping-env
```

## Usage

Download pumping data for all 7 Colorado water divisions into `./data/`:

```bash
python download_colorado_pumping_data.py
```

Download only Division 3 (San Luis Valley) into a custom directory:

```bash
python download_colorado_pumping_data.py --divisions 3 --output-dir ./slv_data
```

Download Divisions 2, 3, and 4 with a smaller chunk size:

```bash
python download_colorado_pumping_data.py --divisions 2 3 4 --chunk-size 50
```

Skip the download step and only re-merge existing chunk files (useful if the merge step previously failed):

```bash
python download_colorado_pumping_data.py --skip-download
```

### Arguments

| Argument | Default | Description |
|---|---|---|
| `--output-dir` | `./data` | Directory where chunk files and final outputs are written. |
| `--divisions` | `1 2 3 4 5 6 7` | One or more Colorado water division numbers. |
| `--chunk-size` | `100` | Number of WDIDs per API request. |
| `--skip-download` | off | Skip API download; only merge existing chunk files. |

## Output

After a successful run, the output directory will contain:

```
data/
├── diversion_records_chunk_1.csv
├── diversion_records_chunk_2.csv
├── ...
└── final_data/
    ├── merged_diversion_records.csv
    └── YYYYMMDD_merged_diversion_records.csv   # final dataset with coordinates
```

The final dataset includes (among others):

| Column | Description |
|---|---|
| `wdid` | Structure ID (zero-padded to 7 digits) |
| `irr_year` | Year of measurement |
| `ann_amt` | Annual pumping amount (acre-feet) |
| `LatDecDeg` | Latitude (decimal degrees) |
| `LongDecDeg` | Longitude (decimal degrees) |

## Data Source

All data are retrieved from the Colorado Division of Water Resources (DWR) via the CDSS REST API. Please review the [CDSS data terms of use](https://dwr.state.co.us/Tools) before redistributing any downloaded data.

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

## Citation

If you use this script in your research, please cite this repository and acknowledge the Colorado DWR CDSS data source.

## Author

**Abdullah Al Fatta**
PhD Candidate, Civil and Environmental Engineering
Colorado State University
