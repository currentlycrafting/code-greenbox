"""
Main Entry Point for Corporate Travel Emissions Optimizer.

This script orchestrates the complete optimization pipeline:
    1. Load emissions and trips data from CSV files
    2. Clean and merge the datasets
    3. Initialize the optimizer with baseline calculations
    4. Run all optimization strategies
    5. Generate and display the results report

Usage:
    python main.py

The script expects the following CSV files in the same directory:
    - Emmissions.csv: Trip emissions and cost data
    - Trip.csv: Trip metadata (dates, locations, employees)

Exit Codes:
    0: Success
    1: Data loading error
    2: Data cleaning error
    3: Optimization error
"""

import logging
import sys
from typing import NoReturn

from config import EMISSIONS_DATA_FILE_PATH, TRIPS_DATA_FILE_PATH
from data_ingestion import (
    load_emissions_data,
    load_trips_data,
    DataLoadError,
    MissingColumnsError,
)
from data_cleaning import (
    clean_and_prepare_data,
    get_data_summary,
    DataCleaningError,
)
from travel_optimizer import TravelOptimizer
from reporting import (
    print_full_optimization_report,
    generate_summary_table,
)

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================
# Configure logging to provide visibility into the pipeline execution.
# Set level to DEBUG for detailed output, INFO for standard operation.

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger(__name__)


def setup_logging(log_level: str = "INFO") -> None:
    """
    Configure the logging system for the application.
    
    This function sets up consistent logging across all modules,
    making it easier to debug issues and track execution flow.
    
    Args:
        log_level: Logging level ("DEBUG", "INFO", "WARNING", "ERROR").
                  Defaults to "INFO" for normal operation.
    
    Example:
        >>> setup_logging("DEBUG")  # For detailed troubleshooting
    """
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True  # Override any existing configuration
    )
    
    logger.info(f"Logging configured at {log_level} level")


def load_data_with_error_handling() -> tuple:
    """
    Load both datasets with comprehensive error handling.
    
    This function wraps the data loading process in try/except blocks
    to provide user-friendly error messages and appropriate exit codes.
    
    Returns:
        Tuple of (emissions_dataframe, trips_dataframe) if successful.
    
    Raises:
        SystemExit: If data loading fails, with exit code 1.
    """
    logger.info("Loading data files...")
    
    try:
        emissions_dataframe = load_emissions_data(EMISSIONS_DATA_FILE_PATH)
        logger.info(f"Loaded emissions data: {len(emissions_dataframe)} records")
    except DataLoadError as error:
        logger.error(f"Failed to load emissions data: {error}")
        print(f"\nERROR: Could not load emissions data file.")
        print(f"Expected file: {EMISSIONS_DATA_FILE_PATH}")
        print(f"Details: {error}")
        sys.exit(1)
    except MissingColumnsError as error:
        logger.error(f"Missing columns in emissions data: {error}")
        print(f"\nERROR: Emissions data file is missing required columns.")
        print(f"Missing: {error.missing_columns}")
        sys.exit(1)
    
    try:
        trips_dataframe = load_trips_data(TRIPS_DATA_FILE_PATH)
        logger.info(f"Loaded trips data: {len(trips_dataframe)} records")
    except DataLoadError as error:
        logger.error(f"Failed to load trips data: {error}")
        print(f"\nERROR: Could not load trips data file.")
        print(f"Expected file: {TRIPS_DATA_FILE_PATH}")
        print(f"Details: {error}")
        sys.exit(1)
    except MissingColumnsError as error:
        logger.error(f"Missing columns in trips data: {error}")
        print(f"\nERROR: Trips data file is missing required columns.")
        print(f"Missing: {error.missing_columns}")
        sys.exit(1)
    
    return emissions_dataframe, trips_dataframe


def clean_data_with_error_handling(
    emissions_dataframe,
    trips_dataframe
):
    """
    Clean and merge datasets with error handling.
    
    This function wraps the data cleaning pipeline in try/except blocks
    to provide user-friendly error messages for data quality issues.
    
    Args:
        emissions_dataframe: Raw emissions data.
        trips_dataframe: Raw trips data.
    
    Returns:
        Cleaned and merged DataFrame ready for optimization.
    
    Raises:
        SystemExit: If data cleaning fails, with exit code 2.
    """
    logger.info("Cleaning and preparing data...")
    
    try:
        cleaned_dataframe = clean_and_prepare_data(
            emissions_dataframe,
            trips_dataframe
        )
    except DataCleaningError as error:
        logger.error(f"Data cleaning failed: {error}")
        print(f"\nERROR: Failed to clean and merge data.")
        print(f"Details: {error}")
        sys.exit(2)
    
    # Log data summary for verification
    summary = get_data_summary(cleaned_dataframe)
    logger.info(f"Data summary: {summary['total_rows']} rows")
    logger.info(f"Total CO2: {summary['total_co2']:,.0f} kg")
    logger.info(f"Total Cost: ${summary['total_cost']:,.0f}")
    
    return cleaned_dataframe


def run_optimization_with_error_handling(cleaned_dataframe):
    """
    Initialize optimizer and run all strategies with error handling.
    
    This function wraps the optimization process in try/except blocks
    to catch any unexpected errors during strategy execution.
    
    Args:
        cleaned_dataframe: Prepared data ready for optimization.
    
    Returns:
        Tuple of (optimizer, results_dictionary).
    
    Raises:
        SystemExit: If optimization fails, with exit code 3.
    """
    logger.info("Initializing optimizer and running strategies...")
    
    try:
        optimizer = TravelOptimizer(cleaned_dataframe)
    except ValueError as error:
        logger.error(f"Failed to initialize optimizer: {error}")
        print(f"\nERROR: Could not initialize the travel optimizer.")
        print(f"Details: {error}")
        sys.exit(3)
    
    try:
        optimization_results = optimizer.run_all_optimizations()
    except Exception as error:
        logger.error(f"Optimization failed: {error}")
        print(f"\nERROR: An error occurred during optimization.")
        print(f"Details: {error}")
        sys.exit(3)
    
    return optimizer, optimization_results


def main() -> None:
    """
    Main execution function for the Corporate Travel Emissions Optimizer.
    
    This function orchestrates the complete optimization pipeline from
    data loading through report generation. It handles errors at each
    stage and provides clear feedback on execution status.
    
    The pipeline consists of four stages:
        1. Data Loading: Read CSV files into DataFrames
        2. Data Cleaning: Merge, validate, and prepare data
        3. Optimization: Run all five optimization strategies
        4. Reporting: Generate and display results
    
    Exit Codes:
        0: Successful completion
        1: Data loading error
        2: Data cleaning error
        3: Optimization error
    
    Example:
        >>> main()  # Run the complete optimization pipeline
    """
    logger.info("=" * 60)
    logger.info("CORPORATE TRAVEL EMISSIONS OPTIMIZER")
    logger.info("=" * 60)
    
    # Stage 1: Data Loading
    emissions_dataframe, trips_dataframe = load_data_with_error_handling()
    
    # Stage 2: Data Cleaning
    cleaned_dataframe = clean_data_with_error_handling(
        emissions_dataframe,
        trips_dataframe
    )
    
    # Stage 3: Optimization
    optimizer, optimization_results = run_optimization_with_error_handling(
        cleaned_dataframe
    )
    
    # Stage 4: Reporting
    logger.info("Generating optimization report...")
    
    # Print detailed report to console
    print_full_optimization_report(optimizer, optimization_results)
    
    # Print summary comparison table
    print("\n")
    print("STRATEGY COMPARISON SUMMARY")
    print("-" * 60)
    print(generate_summary_table(optimizer, optimization_results))
    
    logger.info("Optimization pipeline completed successfully.")


if __name__ == "__main__":
    main()
