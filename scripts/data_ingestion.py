"""
Data Ingestion Module for Corporate Travel Emissions Optimizer.

This module handles all data loading operations from external sources (CSV files).
It provides robust error handling for common I/O issues such as missing files,
encoding problems, and malformed data.

Responsibilities:
    - Load emissions data from CSV
    - Load trips data from CSV
    - Validate that required columns exist
    - Handle file I/O errors gracefully
"""

import logging
from pathlib import Path
from typing import List, Optional

import pandas as pd

from config import (
    EMISSIONS_DATA_FILE_PATH,
    TRIPS_DATA_FILE_PATH,
    TRIP_ID_COLUMN,
    CARBON_EMISSION_COLUMN,
    NET_COSTS_COLUMN,
    TIMESTAMP_COLUMN,
)

# Configure logging for this module
logger = logging.getLogger(__name__)


class DataLoadError(Exception):
    """
    Custom exception raised when data loading fails.
    
    This exception provides specific error context for debugging data
    ingestion issues, distinguishing them from other runtime errors.
    """
    pass


class MissingColumnsError(Exception):
    """
    Custom exception raised when required columns are missing from the dataset.
    
    Attributes:
        missing_columns: List of column names that were expected but not found.
        file_path: Path to the file that was missing the columns.
    """
    
    def __init__(self, missing_columns: List[str], file_path: str) -> None:
        self.missing_columns = missing_columns
        self.file_path = file_path
        super().__init__(
            f"Missing required columns in '{file_path}': {missing_columns}"
        )


def load_csv_file(
    file_path: str,
    required_columns: Optional[List[str]] = None
) -> pd.DataFrame:
    """
    Load a CSV file into a pandas DataFrame with comprehensive error handling.
    
    This function provides a safe wrapper around pandas read_csv, handling
    common failure modes like missing files, encoding issues, and empty files.
    
    Args:
        file_path: Path to the CSV file (relative or absolute).
        required_columns: Optional list of column names that must be present.
                         If provided, validates columns after loading.
    
    Returns:
        DataFrame containing the loaded CSV data with stripped column names.
    
    Raises:
        DataLoadError: If the file cannot be found, read, or parsed.
        MissingColumnsError: If required_columns are specified but missing.
    
    Example:
        >>> emissions_df = load_csv_file(
        ...     "Emmissions.csv",
        ...     required_columns=["Trip ID", "Carbon Emission"]
        ... )
    """
    resolved_path = Path(file_path)
    
    # Verify file exists before attempting to read
    if not resolved_path.exists():
        error_message = f"Data file not found: '{resolved_path.absolute()}'"
        logger.error(error_message)
        raise DataLoadError(error_message)
    
    # Verify it's a file, not a directory
    if not resolved_path.is_file():
        error_message = f"Path is not a file: '{resolved_path.absolute()}'"
        logger.error(error_message)
        raise DataLoadError(error_message)
    
    try:
        # Attempt to read CSV with common encoding fallbacks
        dataframe = pd.read_csv(file_path, encoding="utf-8")
    except UnicodeDecodeError:
        # Try alternative encoding for files created on Windows
        logger.warning(
            f"UTF-8 encoding failed for '{file_path}', trying 'latin-1'"
        )
        try:
            dataframe = pd.read_csv(file_path, encoding="latin-1")
        except Exception as encoding_error:
            error_message = f"Failed to decode '{file_path}': {encoding_error}"
            logger.error(error_message)
            raise DataLoadError(error_message) from encoding_error
    except pd.errors.EmptyDataError:
        error_message = f"CSV file is empty: '{file_path}'"
        logger.error(error_message)
        raise DataLoadError(error_message)
    except pd.errors.ParserError as parse_error:
        error_message = f"Failed to parse CSV '{file_path}': {parse_error}"
        logger.error(error_message)
        raise DataLoadError(error_message) from parse_error
    except Exception as unexpected_error:
        error_message = f"Unexpected error loading '{file_path}': {unexpected_error}"
        logger.error(error_message)
        raise DataLoadError(error_message) from unexpected_error
    
    # Clean column names by stripping whitespace
    # This prevents subtle bugs from trailing spaces in CSV headers
    dataframe.columns = dataframe.columns.str.strip()
    
    # Validate required columns if specified
    if required_columns:
        existing_columns = set(dataframe.columns)
        missing_columns = [
            column for column in required_columns 
            if column not in existing_columns
        ]
        if missing_columns:
            raise MissingColumnsError(missing_columns, file_path)
    
    logger.info(
        f"Successfully loaded '{file_path}' with {len(dataframe)} rows "
        f"and {len(dataframe.columns)} columns"
    )
    
    return dataframe


def load_emissions_data(
    file_path: str = EMISSIONS_DATA_FILE_PATH
) -> pd.DataFrame:
    """
    Load the corporate travel emissions dataset.
    
    The emissions dataset contains CO2 output and cost data for each business trip.
    This function validates that essential emissions columns are present.
    
    Args:
        file_path: Path to the emissions CSV file. 
                   Defaults to config.EMISSIONS_DATA_FILE_PATH.
    
    Returns:
        DataFrame containing emissions data with validated columns.
    
    Raises:
        DataLoadError: If the file cannot be loaded.
        MissingColumnsError: If required emissions columns are missing.
    
    Example:
        >>> emissions_df = load_emissions_data()
        >>> print(f"Loaded {len(emissions_df)} emission records")
    """
    required_emissions_columns = [
        TRIP_ID_COLUMN,
        CARBON_EMISSION_COLUMN,
        NET_COSTS_COLUMN,
    ]
    
    return load_csv_file(file_path, required_columns=required_emissions_columns)


def load_trips_data(
    file_path: str = TRIPS_DATA_FILE_PATH
) -> pd.DataFrame:
    """
    Load the corporate travel trips dataset.
    
    The trips dataset contains metadata about each business trip including
    employee information, dates, and destinations. This function validates
    that essential trip columns are present.
    
    Args:
        file_path: Path to the trips CSV file.
                   Defaults to config.TRIPS_DATA_FILE_PATH.
    
    Returns:
        DataFrame containing trip metadata with validated columns.
    
    Raises:
        DataLoadError: If the file cannot be loaded.
        MissingColumnsError: If required trip columns are missing.
    
    Example:
        >>> trips_df = load_trips_data()
        >>> print(f"Loaded {len(trips_df)} trip records")
    """
    required_trip_columns = [
        TRIP_ID_COLUMN,
        TIMESTAMP_COLUMN,
    ]
    
    return load_csv_file(file_path, required_columns=required_trip_columns)


def load_all_data(
    emissions_file_path: str = EMISSIONS_DATA_FILE_PATH,
    trips_file_path: str = TRIPS_DATA_FILE_PATH
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load both emissions and trips datasets in a single operation.
    
    This convenience function loads both required datasets and returns them
    as a tuple, useful when you need both datasets for analysis.
    
    Args:
        emissions_file_path: Path to the emissions CSV file.
        trips_file_path: Path to the trips CSV file.
    
    Returns:
        Tuple of (emissions_dataframe, trips_dataframe).
    
    Raises:
        DataLoadError: If either file cannot be loaded.
        MissingColumnsError: If required columns are missing from either file.
    
    Example:
        >>> emissions_df, trips_df = load_all_data()
        >>> print(f"Emissions: {len(emissions_df)}, Trips: {len(trips_df)}")
    """
    emissions_dataframe = load_emissions_data(emissions_file_path)
    trips_dataframe = load_trips_data(trips_file_path)
    
    return emissions_dataframe, trips_dataframe
