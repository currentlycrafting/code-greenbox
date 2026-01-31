# Corporate Travel Emissions Optimizer

A Python-based tool for analyzing and optimizing corporate travel patterns to reduce CO₂ emissions and costs. The optimizer simulates the impact of various sustainability strategies using real travel data.

## Table of Contents

- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Module Documentation](#module-documentation)
  - [config.py](#configpy)
  - [data_ingestion.py](#data_ingestionpy)
  - [data_cleaning.py](#data_cleaningpy)
  - [travel_optimizer.py](#travel_optimizerpy)
  - [reporting.py](#reportingpy)
  - [main.py](#mainpy)
- [Optimization Strategies](#optimization-strategies)
- [Data Requirements](#data-requirements)
- [Current State Analysis](#current-state-analysis)

---

## Overview

This tool analyzes corporate travel data to identify opportunities for reducing carbon emissions and travel costs. It implements five optimization strategies based on industry research and best practices:

1. **Class Downgrade**: Shifting from business/first class to economy
2. **Short-Haul Modal Shift**: Replacing flights under 700km with trains
3. **Trip Bundling**: Combining multiple trips to the same destination
4. **Regional Train Priority**: Using trains for European and Asian routes
5. **Policy Enforcement**: Reducing out-of-policy travel exceptions

---

## Installation

### Prerequisites

- Python 3.9 or higher
- pandas library

### Setup

```bash
# Clone or download the project
cd code_greenbox

# Install dependencies
pip install pandas

# Ensure your data files are in the project directory:
# - Emmissions.csv
# - Trip.csv
```

---

## Usage

### Basic Usage

```bash
python main.py
```

### Programmatic Usage

```python
from data_ingestion import load_all_data
from data_cleaning import clean_and_prepare_data
from travel_optimizer import TravelOptimizer
from reporting import print_full_optimization_report

# Load and clean data
emissions_df, trips_df = load_all_data()
clean_df = clean_and_prepare_data(emissions_df, trips_df)

# Run optimization
optimizer = TravelOptimizer(clean_df)
results = optimizer.run_all_optimizations()

# Generate report
print_full_optimization_report(optimizer, results)
```

---

## Project Structure

```
code_greenbox/
├── main.py              # Entry point - orchestrates the pipeline
├── config.py            # Configuration constants and parameters
├── data_ingestion.py    # CSV loading and validation
├── data_cleaning.py     # Data preprocessing and merging
├── travel_optimizer.py  # Optimization strategies (core logic)
├── reporting.py         # Output formatting and reports
├── Emmissions.csv       # Input data: emissions and costs
├── Trip.csv             # Input data: trip metadata
└── README.md            # This documentation file
```

---

## Module Documentation

### config.py

**Purpose**: Centralizes all configurable parameters to avoid hardcoding values.

#### Constants

| Constant | Description | Default Value |
|----------|-------------|---------------|
| `EMISSIONS_DATA_FILE_PATH` | Path to emissions CSV | `"Emmissions.csv"` |
| `TRIPS_DATA_FILE_PATH` | Path to trips CSV | `"Trip.csv"` |
| `CLASS_DOWNGRADE_CO2_REDUCTION_FACTOR` | CO2 reduction for class downgrade | `0.88` (12% reduction) |
| `SHORT_HAUL_CO2_REDUCTION_FACTOR` | CO2 reduction for modal shift | `0.25` (75% reduction) |
| `TRIP_BUNDLING_TIME_WINDOW_DAYS` | Days between bundleable trips | `5` |
| `EU_ASIA_TRAIN_PRIORITY_COUNTRIES` | Countries with train infrastructure | `["DE", "FR", "IT", ...]` |

---

### data_ingestion.py

**Purpose**: Handles all data loading operations with robust error handling.

#### Functions

##### `load_csv_file(file_path: str, required_columns: Optional[List[str]] = None) -> pd.DataFrame`

Loads a CSV file with comprehensive error handling.

- **Parameters**:
  - `file_path`: Path to the CSV file (relative or absolute)
  - `required_columns`: Optional list of columns that must exist
- **Returns**: DataFrame with stripped column names
- **Raises**: `DataLoadError` if file cannot be loaded, `MissingColumnsError` if required columns missing
- **Error Handling**: File not found, encoding issues (UTF-8/Latin-1), empty files, parse errors

```python
# Example
df = load_csv_file("data.csv", required_columns=["Trip ID", "Carbon Emission"])
```

##### `load_emissions_data(file_path: str = EMISSIONS_DATA_FILE_PATH) -> pd.DataFrame`

Loads the emissions dataset with validation for required columns (Trip ID, Carbon Emission, Net Costs).

##### `load_trips_data(file_path: str = TRIPS_DATA_FILE_PATH) -> pd.DataFrame`

Loads the trips dataset with validation for required columns (Trip ID, Timestamp).

##### `load_all_data(...) -> tuple[pd.DataFrame, pd.DataFrame]`

Convenience function to load both datasets in one call.

#### Custom Exceptions

- **`DataLoadError`**: Raised when file I/O fails (missing file, encoding error, parse error)
- **`MissingColumnsError`**: Raised when required columns are not present in the CSV

---

### data_cleaning.py

**Purpose**: Transforms raw data into a clean, analysis-ready format.

#### Functions

##### `merge_emissions_with_trips(emissions_dataframe, trips_dataframe, merge_column, merge_strategy) -> pd.DataFrame`

Merges emissions data with trip metadata using a specified join key.

- **Parameters**:
  - `emissions_dataframe`: DataFrame with CO2 and cost data
  - `trips_dataframe`: DataFrame with trip metadata
  - `merge_column`: Column to join on (default: "Trip ID")
  - `merge_strategy`: Pandas merge type ("left", "inner", etc.)
- **Returns**: Combined DataFrame
- **Warns**: If merge creates duplicate rows (indicates data quality issue)

##### `convert_timestamp_column(dataframe, timestamp_column, date_format) -> pd.DataFrame`

Converts string timestamps to pandas datetime objects.

- **Parameters**:
  - `dataframe`: DataFrame containing timestamp column
  - `timestamp_column`: Name of the column to convert
  - `date_format`: Optional explicit format string
- **Returns**: DataFrame with datetime-typed column
- **Handles**: Invalid dates (converted to NaT with warning)

##### `validate_numeric_columns(dataframe, numeric_columns) -> pd.DataFrame`

Ensures numeric columns are properly typed for calculations.

- **Parameters**:
  - `dataframe`: DataFrame to validate
  - `numeric_columns`: List of columns that should be numeric
- **Returns**: DataFrame with validated numeric types
- **Handles**: Non-numeric values (converted to NaN with warning)

##### `clean_and_prepare_data(emissions_dataframe, trips_dataframe) -> pd.DataFrame`

**Main entry point** - executes the complete cleaning pipeline in order:
1. Merge datasets
2. Convert timestamps
3. Validate numeric columns

##### `get_data_summary(dataframe) -> dict`

Generates a summary dictionary with key statistics:
- `total_rows`: Number of records
- `total_co2`: Sum of carbon emissions
- `total_cost`: Sum of net costs
- `null_counts`: Dictionary of null values per column
- `date_range`: Tuple of (earliest, latest) timestamps

#### Custom Exceptions

- **`DataCleaningError`**: Raised when data transformation fails

---

### travel_optimizer.py

**Purpose**: Core optimization logic implementing five sustainability strategies.

#### Classes

##### `OptimizationResult` (dataclass)

Container for optimization strategy results.

| Attribute | Type | Description |
|-----------|------|-------------|
| `strategy_name` | str | Human-readable strategy name |
| `optimized_dataframe` | pd.DataFrame | Data with optimized columns |
| `total_optimized_co2` | float | Sum of CO2 after optimization |
| `total_optimized_cost` | float | Sum of costs after optimization |
| `co2_reduction_percentage` | float | Percentage CO2 reduction |
| `cost_savings_percentage` | float | Percentage cost savings |

##### `BundlingResult` (dataclass)

Container for trip bundling analysis (different structure than other strategies).

| Attribute | Type | Description |
|-----------|------|-------------|
| `strategy_name` | str | Always "Trip Bundling" |
| `co2_savings` | float | Estimated CO2 savings (kg) |
| `cost_savings` | float | Estimated cost savings ($) |
| `bundleable_trip_pairs` | int | Number of combinable trip pairs |

##### `TravelOptimizer`

Main class implementing all optimization strategies.

###### Constructor

```python
def __init__(self, travel_dataframe: pd.DataFrame) -> None
```

Initializes the optimizer and calculates baseline KPIs.

- **Parameters**: `travel_dataframe` - Cleaned DataFrame with trip data
- **Raises**: `ValueError` if required columns missing
- **Sets**: `baseline_total_co2` and `baseline_total_cost`

###### Methods

**`apply_class_downgrade_strategy() -> OptimizationResult`**

Simulates downgrading all flights to economy class.

- **Reduction Factors**: CO2 × 0.88, Cost × 0.82
- **Business Impact**: ~12% CO2 reduction, ~18% cost savings
- **Use Case**: Target business class travelers (~23% of air travel)

**`apply_short_haul_modal_shift_strategy() -> OptimizationResult`**

Simulates shifting flights under 700km to trains.

- **Reduction Factors**: CO2 × 0.25, Cost × 0.65 (for qualifying trips)
- **Qualification**: Trips with ≤2 hotel nights (proxy for short distance)
- **Business Impact**: ~75% CO2 reduction on short routes
- **Note**: Returns baseline values if Hotel Nights column missing

**`analyze_trip_bundling_opportunities(bundling_window_days: int = 5) -> BundlingResult`**

Identifies trips that could be combined into single journeys.

- **Algorithm**:
  1. Groups trips by (Departure, Arrival, Employee)
  2. Finds consecutive trips within the time window
  3. Calculates potential savings from eliminating redundant trips
- **Savings Factors**: CO2 × 0.5, Cost × 0.4 of bundled trips
- **Note**: Returns zero savings if required columns missing

**`apply_regional_train_priority_strategy() -> OptimizationResult`**

Simulates using trains for EU and Asian regional routes.

- **Reduction Factors**: CO2 × 0.30, Cost × 0.75 (for qualifying routes)
- **Qualifying Routes**: Both departure AND arrival in priority countries
- **Priority Countries**: DE, FR, IT, ES, NL, SE, CN, JP, KR, IN
- **Business Impact**: ~70% CO2 reduction on regional routes

**`apply_policy_enforcement_strategy() -> OptimizationResult`**

Simulates enforcing travel policy compliance.

- **Reduction Factors**: CO2 × 0.80, Cost × 0.85 (for out-of-policy trips)
- **Target**: Trips flagged with "Out of Policy" = "Yes"
- **Business Impact**: ~20% CO2 reduction on non-compliant trips

**`run_all_optimizations() -> dict`**

Convenience method that runs all five strategies.

- **Returns**: Dictionary with keys:
  - `"class_downgrade"`: OptimizationResult
  - `"short_haul_shift"`: OptimizationResult
  - `"trip_bundling"`: BundlingResult
  - `"train_priority"`: OptimizationResult
  - `"policy_enforcement"`: OptimizationResult

---

### reporting.py

**Purpose**: Formats optimization results for human-readable output.

#### Formatting Functions

##### `format_number_with_commas(value: float, decimal_places: int = 0) -> str`

Formats numbers with thousand separators (e.g., `1,302,456`).

##### `format_currency(value: float, symbol: str = "$") -> str`

Formats monetary values (e.g., `$187,000,000`).

##### `format_co2(value: float, unit: str = "kg") -> str`

Formats CO2 values with unit (e.g., `112,525,859 kg`).

##### `format_percentage(value: float, decimal_places: int = 2) -> str`

Formats percentage values (e.g., `12.50%`).

#### Report Generation Functions

##### `print_section_header(title: str, width: int = 50) -> None`

Prints a formatted section header with equal signs.

```
============== BASELINE METRICS ==============
```

##### `print_baseline_report(optimizer: TravelOptimizer) -> None`

Prints the current state metrics before optimization.

##### `print_optimization_result(result: OptimizationResult, baseline_co2, baseline_cost) -> None`

Prints results for a single optimization strategy.

##### `print_bundling_result(result: BundlingResult) -> None`

Prints trip bundling analysis results (different format).

##### `print_full_optimization_report(optimizer, results) -> None`

**Main reporting function** - prints complete executive summary.

##### `generate_summary_table(optimizer, results) -> str`

Generates a text-based comparison table for all strategies.

##### `export_results_to_dict(optimizer, results) -> dict`

Converts results to JSON-serializable format for export.

---

### main.py

**Purpose**: Entry point that orchestrates the complete optimization pipeline.

#### Functions

##### `setup_logging(log_level: str = "INFO") -> None`

Configures application-wide logging.

- **Levels**: DEBUG (verbose), INFO (standard), WARNING, ERROR

##### `load_data_with_error_handling() -> tuple`

Wraps data loading with user-friendly error messages.

- **Exit Code 1**: Data loading failures

##### `clean_data_with_error_handling(emissions_df, trips_df) -> pd.DataFrame`

Wraps data cleaning with error handling.

- **Exit Code 2**: Data cleaning failures

##### `run_optimization_with_error_handling(cleaned_df) -> tuple`

Wraps optimization execution with error handling.

- **Exit Code 3**: Optimization failures

##### `main() -> None`

**Entry point** - executes the complete pipeline:

1. **Data Loading**: Read CSVs → DataFrames
2. **Data Cleaning**: Merge, validate, prepare
3. **Optimization**: Run all five strategies
4. **Reporting**: Generate and print results

---

## Optimization Strategies

| Strategy | CO2 Impact | Cost Impact | Target Trips |
|----------|------------|-------------|--------------|
| Class Downgrade | -12% | -18% | Business/First class flights |
| Short-Haul Shift | -75%* | -35%* | Flights <700km (≤2 hotel nights) |
| Trip Bundling | -50%* | -40%* | Same route within 5 days |
| Train Priority | -70%* | -25%* | EU/Asia regional routes |
| Policy Enforcement | -20%* | -15%* | Out-of-policy trips (18.4%) |

*Applied only to qualifying trips

---

## Data Requirements

### Emmissions.csv

| Column | Type | Description |
|--------|------|-------------|
| Trip ID | string | Unique trip identifier |
| Carbon Emission | float | CO2 emissions in kg |
| Net Costs | float | Trip cost in dollars |

### Trip.csv

| Column | Type | Description |
|--------|------|-------------|
| Trip ID | string | Unique trip identifier (join key) |
| Timestamp | datetime | Trip date/time |
| Departure Country | string | ISO country code |
| Arrival Country | string | ISO country code |
| Employee ID | string | Employee identifier |
| Hotel Nights | int | Number of nights stayed |
| Out of Policy | string | "Yes" or "No" |

---

## Current State Analysis

Based on the dataset analysis:

### Baseline Metrics
- **Total Trips**: 87,053
- **Total CO₂ Emissions**: 112,525,859 kg (112.5M kg)
- **Average CO₂ per Trip**: 1,302 kg
- **Total Travel Costs**: $187M
- **Average Cost per Trip**: $2,152

### Transportation Breakdown
- **Air Travel**: 57,712 flights (~66%)
  - Economy Class: Majority
  - Business Class: 13,268 trips (23% of air)
- **Car Travel**: 25,079 trips
- **Train Travel**: 4,262 trips (4.9%)

### Departmental Distribution
- Sales: 34.7% of emissions
- Marketing: 19.4% of emissions
- Combined: ~54% of CO₂ output

### Policy Compliance
- Out-of-Policy Trips: 18.4% (16,043 trips)

---

## License

This project is for internal corporate sustainability analysis.

## Contributing

1. Follow PEP 8 style guidelines
2. Add type hints to all functions
3. Include docstrings explaining "why" not just "what"
4. Use meaningful variable names (no `df1`, `x`, etc.)
5. Add error handling for I/O and type mismatches
