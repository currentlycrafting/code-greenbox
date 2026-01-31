# Corporate Travel Emissions Optimizer

A Python-based tool for analyzing and optimizing corporate travel patterns to **reduce CO₂ emissions** while **maximizing revenue**. The optimizer uses binary search to find optimal application rates for each strategy, ranks strategies by efficiency, and recommends the optimal combination.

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
- [Sample Results](#sample-results)

---

## Overview

This tool solves a **multi-objective optimization problem**:

1. **Minimize CO₂ emissions** (environmental impact)
2. **Maximize revenue** (business sustainability)

The optimizer implements five strategies and uses **binary search** to find the optimal application rate for each strategy that balances CO₂ reduction with revenue retention.

### Key Features

- **Binary Search Optimization**: Automatically finds optimal application rates
- **Efficiency Scoring**: Ranks strategies by CO₂ reduction per dollar of revenue impact
- **Combination Analysis**: Recommends which strategies to apply together
- **Revenue-Aware**: Treats "Net Costs" as revenue to maximize, not minimize

### Strategies Available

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
- numpy library

### Setup

```bash
# Clone or download the project
cd code_greenbox

# Install dependencies
pip install pandas numpy

# Ensure your data files are in the scripts directory:
# - Emmissions.csv
# - Trip.csv
```

---

## Usage

### Basic Usage

```bash
cd scripts
python3 main.py
```

### Programmatic Usage

```python
from data_ingestion import load_emissions_data, load_trips_data
from data_cleaning import clean_and_prepare_data
from travel_optimizer import TravelOptimizer
from reporting import print_full_optimization_report

# Load and clean data
emissions_df = load_emissions_data()
trips_df = load_trips_data()
clean_df = clean_and_prepare_data(emissions_df, trips_df)

# Run optimization
optimizer = TravelOptimizer(clean_df)
results = optimizer.run_all_optimizations()

# Get rankings and optimal combination
rankings = optimizer.rank_strategies(results)
optimal_combo = optimizer.find_optimal_combination(results)

# Generate report
print_full_optimization_report(optimizer, results)
```

---

## Project Structure

```
code_greenbox/
├── scripts/
│   ├── main.py              # Entry point - orchestrates the pipeline
│   ├── config.py            # Configuration constants and parameters
│   ├── data_ingestion.py    # CSV loading and validation
│   ├── data_cleaning.py     # Data preprocessing and merging
│   ├── travel_optimizer.py  # Optimization strategies (core logic)
│   ├── reporting.py         # Output formatting and reports
│   ├── Emmissions.csv       # Input data: emissions and revenue
│   └── Trip.csv             # Input data: trip metadata
└── README.md                # This documentation file
```

---

## Module Documentation

### config.py

**Purpose**: Centralizes all configurable parameters to avoid hardcoding values.

#### Key Constants

| Constant | Description | Default Value |
|----------|-------------|---------------|
| `EMISSIONS_DATA_FILE_PATH` | Path to emissions CSV | `"Emmissions.csv"` |
| `TRIPS_DATA_FILE_PATH` | Path to trips CSV | `"Trip.csv"` |
| `SHORT_HAUL_HOTEL_NIGHTS_THRESHOLD` | Max nights for short-haul | `2` |
| `TRIP_BUNDLING_TIME_WINDOW_DAYS` | Days between bundleable trips | `5` |
| `EU_ASIA_TRAIN_PRIORITY_COUNTRIES` | Countries with train infrastructure | `["DE", "FR", "IT", ...]` |

---

### data_ingestion.py

**Purpose**: Handles all data loading operations with robust error handling.

#### Functions

##### `load_csv_file(file_path, required_columns) -> pd.DataFrame`

Loads a CSV file with comprehensive error handling.

- **Error Handling**: File not found, encoding issues (UTF-8/Latin-1), empty files, parse errors

##### `load_emissions_data(file_path) -> pd.DataFrame`

Loads the emissions dataset with validation for required columns (Trip ID, Carbon Emission, Net Costs).

##### `load_trips_data(file_path) -> pd.DataFrame`

Loads the trips dataset with validation for required columns (Trip ID, Timestamp).

#### Custom Exceptions

- **`DataLoadError`**: Raised when file I/O fails
- **`MissingColumnsError`**: Raised when required columns are not present

---

### data_cleaning.py

**Purpose**: Transforms raw data into a clean, analysis-ready format.

#### Key Functions

##### `clean_and_prepare_data(emissions_df, trips_df) -> pd.DataFrame`

**Main entry point** - executes the complete cleaning pipeline:
1. Merge datasets
2. Convert timestamps
3. Validate numeric columns

##### `get_data_summary(dataframe) -> dict`

Generates a summary dictionary with key statistics:
- `total_rows`: Number of records
- `total_co2`: Sum of carbon emissions
- `total_cost`: Sum of revenue (named for backwards compatibility)
- `null_counts`: Dictionary of null values per column
- `date_range`: Tuple of (earliest, latest) timestamps

---

### travel_optimizer.py

**Purpose**: Core optimization logic implementing multi-objective optimization with binary search.

#### Data Classes

##### `OptimizationResult`

Container for optimization strategy results.

| Attribute | Type | Description |
|-----------|------|-------------|
| `strategy_name` | str | Human-readable strategy name |
| `optimized_dataframe` | pd.DataFrame | Data with optimized columns |
| `total_optimized_co2` | float | Sum of CO2 after optimization |
| `total_optimized_revenue` | float | Sum of revenue after optimization |
| `co2_reduction_percentage` | float | Percentage CO2 reduction |
| `revenue_retention_percentage` | float | Percentage of revenue retained (higher is better) |
| `application_rate` | float | Optimal rate from binary search (0.0 to 1.0) |
| `efficiency_score` | float | CO2 reduction per $ of revenue impact |
| `affected_trips` | int | Number of trips affected |

##### `BundlingResult`

Container for trip bundling analysis.

| Attribute | Type | Description |
|-----------|------|-------------|
| `strategy_name` | str | Always "Trip Bundling" |
| `co2_savings` | float | Estimated CO2 savings (kg) |
| `revenue_impact` | float | Revenue change (positive = increase) |
| `bundleable_trip_pairs` | int | Number of combinable trip pairs |
| `application_rate` | float | Optimal bundling rate |
| `efficiency_score` | float | CO2 saved per $ of revenue impact |

##### `StrategyRanking`

Represents a strategy's position in efficiency ranking.

| Attribute | Type | Description |
|-----------|------|-------------|
| `rank` | int | Position (1 = best) |
| `strategy_name` | str | Strategy name |
| `efficiency_score` | float | CO2 saved per $ impact |
| `co2_reduction_percentage` | float | Total CO2 reduction |
| `revenue_retention_percentage` | float | Revenue retained |
| `application_rate` | float | Optimal application rate |

##### `CombinedOptimizationResult`

Result of applying multiple strategies optimally.

| Attribute | Type | Description |
|-----------|------|-------------|
| `strategies_applied` | List[str] | Strategies in order of application |
| `total_co2_reduction_percentage` | float | Combined CO2 reduction |
| `total_revenue_retention_percentage` | float | Revenue after all strategies |
| `final_co2` | float | Absolute CO2 after optimization |
| `final_revenue` | float | Absolute revenue after optimization |
| `strategy_rankings` | List[StrategyRanking] | Ordered rankings |

#### TravelOptimizer Class

##### Constructor

```python
def __init__(self, travel_dataframe: pd.DataFrame) -> None
```

Initializes the optimizer and calculates baseline KPIs.

- **Sets**: `baseline_total_co2` and `baseline_total_revenue`

##### Strategy Methods

**`apply_class_downgrade_strategy() -> OptimizationResult`**

Simulates downgrading flights to economy class.

- **CO2 Factor**: 0.88 (12% reduction per trip)
- **Revenue Factor**: 0.95 (5% reduction per trip)
- Uses binary search to find optimal application rate

**`apply_short_haul_modal_shift_strategy() -> OptimizationResult`**

Simulates shifting flights under 700km to trains.

- **CO2 Factor**: 0.25 (75% reduction per trip)
- **Revenue Factor**: 0.90 (10% reduction per trip)
- **Qualification**: Trips with ≤2 hotel nights

**`analyze_trip_bundling_opportunities() -> BundlingResult`**

Identifies trips that could be combined into single journeys.

- **CO2 Savings Factor**: 0.50 (50% of bundled trip's CO2)
- **Revenue Factor**: 1.02 (2% revenue *increase*)
- Groups trips by (Departure, Arrival, Employee) within 5-day window

**`apply_regional_train_priority_strategy() -> OptimizationResult`**

Simulates using trains for EU and Asian regional routes.

- **CO2 Factor**: 0.30 (70% reduction per trip)
- **Revenue Factor**: 0.85 (15% reduction per trip)
- **Priority Countries**: DE, FR, IT, ES, NL, SE, CN, JP, KR, IN

**`apply_policy_enforcement_strategy() -> OptimizationResult`**

Simulates enforcing travel policy compliance.

- **CO2 Factor**: 0.80 (20% reduction per trip)
- **Revenue Factor**: 1.05 (5% revenue *increase*)
- **Target**: Trips flagged as "Out of Policy" = "Yes"

##### Analysis Methods

**`run_all_optimizations() -> dict`**

Runs all five strategies with binary search optimization.

**`rank_strategies(results) -> List[StrategyRanking]`**

Ranks all strategies by efficiency score (CO2 saved per $ of revenue impact).

**`find_optimal_combination(results, max_revenue_loss_pct) -> CombinedOptimizationResult`**

Finds the optimal combination of strategies to maximize CO2 reduction while keeping revenue loss within bounds (default: 15%).

---

### reporting.py

**Purpose**: Formats optimization results for human-readable output.

#### Key Functions

##### `print_full_optimization_report(optimizer, results) -> None`

**Main reporting function** - prints:
1. Baseline metrics
2. Individual strategy results with application rates
3. Strategy rankings by efficiency
4. Optimal combination recommendation

##### `print_strategy_rankings(rankings) -> None`

Prints a table of strategies ranked by efficiency.

##### `print_optimal_combination(combination, optimizer) -> None`

Prints the recommended combination of strategies with combined impact.

##### `generate_summary_table(optimizer, results) -> str`

Generates a text-based comparison table showing CO2 reduction, revenue retention, efficiency, and application rate for each strategy.

##### `export_results_to_dict(optimizer, results) -> dict`

Converts results to JSON-serializable format including rankings and optimal combination.

---

### main.py

**Purpose**: Entry point that orchestrates the complete optimization pipeline.

#### Pipeline Stages

1. **Data Loading**: Read CSVs → DataFrames (Exit code 1 on failure)
2. **Data Cleaning**: Merge, validate, prepare (Exit code 2 on failure)
3. **Optimization**: Run all strategies with binary search (Exit code 3 on failure)
4. **Reporting**: Generate rankings, optimal combination, and full report

---

## Optimization Strategies

| Strategy | CO2 Reduction | Revenue Impact | Target Trips | Key Insight |
|----------|---------------|----------------|--------------|-------------|
| Class Downgrade | ~12% | ~5% loss | All flights | Moderate CO2/revenue trade-off |
| Short-Haul Shift | ~75%* | ~10% loss* | Flights <700km | High CO2 reduction |
| Trip Bundling | ~50%* | ~2% **gain*** | Same route within 5 days | **Win-win: reduces CO2, increases revenue** |
| Train Priority | ~70%* | ~15% loss* | EU/Asia regional | High CO2 reduction |
| Policy Enforcement | ~20%* | ~5% **gain*** | Out-of-policy (18%) | **Win-win: reduces CO2, increases revenue** |

*Applied only to qualifying trips

### Efficiency Ranking Logic

Strategies are ranked by **efficiency score**:

```
Efficiency = CO2 Reduction / Revenue Impact
```

- Strategies that **increase** revenue while reducing CO2 have very high efficiency
- Trip Bundling and Policy Enforcement rank highest because they're "win-win"
- Binary search finds the optimal application rate for each strategy

---

## Data Requirements

### Emmissions.csv

| Column | Type | Description |
|--------|------|-------------|
| Trip ID | string | Unique trip identifier |
| Carbon Emission | float | CO2 emissions in kg |
| Net Costs | float | **Revenue** in dollars (not cost!) |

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

## Sample Results

Based on the dataset analysis:

### Baseline Metrics
- **Total Trips**: 895,366
- **Total CO₂ Emissions**: 1,156,371,160 kg
- **Total Revenue**: $1,927,020,900

### Strategy Rankings (by Efficiency)

| Rank | Strategy | CO2 Reduction | Revenue Retained | Application Rate |
|------|----------|---------------|------------------|------------------|
| 1 | Trip Bundling | 44.43% | 101.76% | 100% |
| 2 | Policy Enforcement | 4.97% | 100.92% | 100% |
| 3 | Short-Haul Modal Shift | 30.89% | 95.87% | 99.9% |
| 4 | Class Downgrade | 12.00% | 95.00% | 99.9% |
| 5 | EU/Asia Train Priority | 4.51% | 97.37% | 99.9% |

### Optimal Combination

Applying all strategies in order of efficiency:

- **Total CO2 Reduction**: 69.33%
- **Revenue Retained**: 91.08%
- **CO2 Saved**: 801,763,480 kg
- **Revenue Change**: -$171,845,570 (8.9% loss)

### Key Insights

1. **Trip Bundling is the best strategy** - reduces 44% of CO2 while *increasing* revenue by 1.76%
2. **Policy Enforcement is a "free lunch"** - reduces 5% of CO2 while *increasing* revenue by 0.92%
3. **Binary search optimization** found that most strategies should be applied at ~99.9% rate
4. **Combined impact**: 69% CO2 reduction with only 9% revenue loss

---

## License

This project is for internal corporate sustainability analysis.

## Contributing

1. Follow PEP 8 style guidelines
2. Add type hints to all functions
3. Include docstrings explaining "why" not just "what"
4. Use meaningful variable names
5. Add error handling for I/O and type mismatches
