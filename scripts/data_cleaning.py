"""
Data Cleaning and Preprocessing Module for Corporate Travel Emissions Optimizer.

This module handles all data transformation operations including merging datasets,
type conversions, and data validation. It ensures data is in the correct format
for downstream analysis and optimization.

Responsibilities:
    - Merge emissions and trips datasets
    - Convert timestamp strings to datetime objects
    - Validate data types and ranges
    - Handle missing or malformed values
"""

import logging
from typing import Optional

import pandas as pd

from config import (
    TRIP_ID_COLUMN,
    TIMESTAMP_COLUMN,
    CARBON_EMISSION_COLUMN,
    NET_COSTS_COLUMN,
    HOTEL_NIGHTS_COLUMN,
    DEPARTURE_COUNTRY_COLUMN,
    ARRIVAL_COUNTRY_COLUMN,
)

# Configure logging for this module
logger = logging.getLogger(__name__)


class DataCleaningError(Exception):
    """
    Custom exception raised when data cleaning operations fail.
    
    This exception provides context about what went wrong during
    data transformation, helping diagnose data quality issues.
    """
    pass


def merge_emissions_with_trips(
    emissions_dataframe: pd.DataFrame,
    trips_dataframe: pd.DataFrame,
    merge_column: str = TRIP_ID_COLUMN,
    merge_strategy: str = "left"
) -> pd.DataFrame:
    """
    Merge emissions data with trip metadata to create a unified dataset.
    
    This function combines the emissions metrics (CO2, costs) with trip
    details (timestamps, locations) using the Trip ID as the join key.
    A left join ensures all emissions records are preserved even if
    trip metadata is missing.
    
    Args:
        emissions_dataframe: DataFrame containing CO2 and cost data per trip.
        trips_dataframe: DataFrame containing trip metadata (dates, locations).
        merge_column: Column name to join on. Defaults to "Trip ID".
        merge_strategy: Pandas merge strategy ("left", "right", "inner", "outer").
                       Defaults to "left" to preserve all emissions records.
    
    Returns:
        Merged DataFrame with emissions metrics and trip metadata combined.
    
    Raises:
        DataCleaningError: If merge fails due to missing columns or type mismatch.
    
    Example:
        >>> merged_df = merge_emissions_with_trips(emissions_df, trips_df)
        >>> print(f"Merged dataset has {len(merged_df)} rows")
    """
    # Validate that merge column exists in both dataframes
    if merge_column not in emissions_dataframe.columns:
        raise DataCleaningError(
            f"Merge column '{merge_column}' not found in emissions dataframe. "
            f"Available columns: {list(emissions_dataframe.columns)}"
        )
    
    if merge_column not in trips_dataframe.columns:
        raise DataCleaningError(
            f"Merge column '{merge_column}' not found in trips dataframe. "
            f"Available columns: {list(trips_dataframe.columns)}"
        )
    
    try:
        merged_dataframe = emissions_dataframe.merge(
            trips_dataframe,
            left_on=merge_column,
            right_on=merge_column,
            how=merge_strategy
        )
    except Exception as merge_error:
        error_message = f"Failed to merge datasets: {merge_error}"
        logger.error(error_message)
        raise DataCleaningError(error_message) from merge_error
    
    original_emissions_count = len(emissions_dataframe)
    merged_count = len(merged_dataframe)
    
    logger.info(
        f"Merged {original_emissions_count} emissions records with trips data. "
        f"Result has {merged_count} rows."
    )
    
    # Warn if merge resulted in unexpected row count changes
    if merge_strategy == "left" and merged_count > original_emissions_count:
        duplicate_count = merged_count - original_emissions_count
        logger.warning(
            f"Merge created {duplicate_count} duplicate rows. "
            "This may indicate duplicate Trip IDs in the trips dataset."
        )
    
    return merged_dataframe


def convert_timestamp_column(
    dataframe: pd.DataFrame,
    timestamp_column: str = TIMESTAMP_COLUMN,
    date_format: Optional[str] = None
) -> pd.DataFrame:
    """
    Convert a string timestamp column to pandas datetime type.
    
    Proper datetime types enable time-based analysis such as trip bundling
    and temporal trend detection. This function handles various date formats
    and invalid values gracefully.
    
    Args:
        dataframe: DataFrame containing the timestamp column to convert.
        timestamp_column: Name of the column containing timestamp strings.
        date_format: Optional explicit datetime format string (e.g., "%Y-%m-%d").
                    If None, pandas will infer the format automatically.
    
    Returns:
        DataFrame with the timestamp column converted to datetime type.
    
    Raises:
        DataCleaningError: If the timestamp column doesn't exist or conversion fails.
    
    Example:
        >>> cleaned_df = convert_timestamp_column(merged_df)
        >>> print(cleaned_df["Timestamp"].dtype)  # datetime64[ns]
    """
    if timestamp_column not in dataframe.columns:
        raise DataCleaningError(
            f"Timestamp column '{timestamp_column}' not found in dataframe. "
            f"Available columns: {list(dataframe.columns)}"
        )
    
    # Create a copy to avoid modifying the original dataframe
    result_dataframe = dataframe.copy()
    
    try:
        if date_format:
            result_dataframe[timestamp_column] = pd.to_datetime(
                result_dataframe[timestamp_column],
                format=date_format,
                errors="coerce"  # Convert invalid dates to NaT instead of raising
            )
        else:
            # Let pandas infer the date format
            result_dataframe[timestamp_column] = pd.to_datetime(
                result_dataframe[timestamp_column],
                errors="coerce"
            )
    except Exception as conversion_error:
        error_message = (
            f"Failed to convert '{timestamp_column}' to datetime: {conversion_error}"
        )
        logger.error(error_message)
        raise DataCleaningError(error_message) from conversion_error
    
    # Count and log any invalid timestamps that became NaT
    null_timestamp_count = result_dataframe[timestamp_column].isna().sum()
    original_null_count = dataframe[timestamp_column].isna().sum()
    newly_null_count = null_timestamp_count - original_null_count
    
    if newly_null_count > 0:
        logger.warning(
            f"Timestamp conversion resulted in {newly_null_count} invalid dates "
            f"(converted to NaT). Total null timestamps: {null_timestamp_count}"
        )
    
    logger.info(
        f"Successfully converted '{timestamp_column}' to datetime type"
    )
    
    return result_dataframe


def validate_numeric_columns(
    dataframe: pd.DataFrame,
    numeric_columns: Optional[list[str]] = None
) -> pd.DataFrame:
    """
    Ensure numeric columns are properly typed and contain valid values.
    
    This function converts columns to numeric types and identifies rows
    with invalid or missing values. It's critical for accurate calculations
    of CO2 totals and cost summaries.
    
    Args:
        dataframe: DataFrame to validate.
        numeric_columns: List of column names that should be numeric.
                        Defaults to [CARBON_EMISSION_COLUMN, NET_COSTS_COLUMN].
    
    Returns:
        DataFrame with validated and properly typed numeric columns.
    
    Raises:
        DataCleaningError: If specified columns don't exist.
    
    Example:
        >>> validated_df = validate_numeric_columns(merged_df)
        >>> print(validated_df["Carbon Emission"].dtype)  # float64
    """
    if numeric_columns is None:
        numeric_columns = [CARBON_EMISSION_COLUMN, NET_COSTS_COLUMN]
    
    result_dataframe = dataframe.copy()
    
    for column_name in numeric_columns:
        if column_name not in result_dataframe.columns:
            raise DataCleaningError(
                f"Numeric column '{column_name}' not found in dataframe. "
                f"Available columns: {list(result_dataframe.columns)}"
            )
        
        # Convert to numeric, coercing errors to NaN
        original_dtype = result_dataframe[column_name].dtype
        result_dataframe[column_name] = pd.to_numeric(
            result_dataframe[column_name],
            errors="coerce"
        )
        
        # Log conversion results
        null_count = result_dataframe[column_name].isna().sum()
        if null_count > 0:
            logger.warning(
                f"Column '{column_name}' has {null_count} null/invalid values "
                f"after numeric conversion"
            )
        
        logger.info(
            f"Column '{column_name}': converted from {original_dtype} to "
            f"{result_dataframe[column_name].dtype}"
        )
    
    return result_dataframe


def clean_and_prepare_data(
    emissions_dataframe: pd.DataFrame,
    trips_dataframe: pd.DataFrame
) -> pd.DataFrame:
    """
    Execute the complete data cleaning pipeline.
    
    This is the main entry point for data cleaning. It orchestrates all
    cleaning steps in the correct order: merge, timestamp conversion,
    and numeric validation.
    
    Args:
        emissions_dataframe: Raw emissions data loaded from CSV.
        trips_dataframe: Raw trips data loaded from CSV.
    
    Returns:
        Clean, merged DataFrame ready for optimization analysis.
    
    Raises:
        DataCleaningError: If any step in the cleaning pipeline fails.
    
    Example:
        >>> emissions_df, trips_df = load_all_data()
        >>> clean_df = clean_and_prepare_data(emissions_df, trips_df)
        >>> print(f"Clean dataset: {len(clean_df)} rows")
    """
    logger.info("Starting data cleaning pipeline...")
    
    # Step 1: Merge emissions with trip metadata
    merged_dataframe = merge_emissions_with_trips(
        emissions_dataframe,
        trips_dataframe
    )
    
    # Step 2: Convert timestamps for time-based analysis
    timestamped_dataframe = convert_timestamp_column(merged_dataframe)
    
    # Step 3: Validate and convert numeric columns
    validated_dataframe = validate_numeric_columns(timestamped_dataframe)
    
    logger.info(
        f"Data cleaning complete. Final dataset: {len(validated_dataframe)} rows, "
        f"{len(validated_dataframe.columns)} columns"
    )
    
    return validated_dataframe


def get_data_summary(dataframe: pd.DataFrame) -> dict:
    """
    Generate a summary of the dataset for quick inspection.
    
    This function provides key statistics about the cleaned dataset,
    useful for validating data quality before running optimizations.
    
    Args:
        dataframe: Cleaned DataFrame to summarize.
    
    Returns:
        Dictionary containing summary statistics:
            - total_rows: Number of records
            - total_co2: Sum of carbon emissions (kg)
            - total_cost: Sum of net costs
            - null_counts: Dictionary of null values per column
            - date_range: Tuple of (earliest, latest) timestamps
    
    Example:
        >>> summary = get_data_summary(clean_df)
        >>> print(f"Total emissions: {summary['total_co2']:,.0f} kg")
    """
    summary = {
        "total_rows": len(dataframe),
        "total_co2": None,
        "total_cost": None,
        "null_counts": {},
        "date_range": (None, None),
    }
    
    # Calculate totals if columns exist
    if CARBON_EMISSION_COLUMN in dataframe.columns:
        summary["total_co2"] = dataframe[CARBON_EMISSION_COLUMN].sum()
    
    if NET_COSTS_COLUMN in dataframe.columns:
        summary["total_cost"] = dataframe[NET_COSTS_COLUMN].sum()
    
    # Count nulls per column
    summary["null_counts"] = dataframe.isna().sum().to_dict()
    
    # Get date range if timestamp column exists
    if TIMESTAMP_COLUMN in dataframe.columns:
        valid_timestamps = dataframe[TIMESTAMP_COLUMN].dropna()
        if len(valid_timestamps) > 0:
            summary["date_range"] = (
                valid_timestamps.min(),
                valid_timestamps.max()
            )
    
    return summary
