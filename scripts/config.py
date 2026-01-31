"""
Configuration module for the Corporate Travel Emissions Optimizer.

This module centralizes all configurable parameters, file paths, and constants
to avoid hardcoding values throughout the codebase. Modify these values to
customize the optimizer's behavior without touching the core logic.
"""

from typing import List

# =============================================================================
# FILE PATHS
# =============================================================================
# Data source file paths - update these if your CSV files are in different locations
EMISSIONS_DATA_FILE_PATH: str = "Emmissions.csv"
TRIPS_DATA_FILE_PATH: str = "Trip.csv"

# =============================================================================
# COLUMN NAMES
# =============================================================================
# These constants ensure consistent column references across all modules.
# If your CSV has different column names, update them here.

# Common identifiers
TRIP_ID_COLUMN: str = "Trip ID"
EMPLOYEE_ID_COLUMN: str = "Employee ID"
TIMESTAMP_COLUMN: str = "Timestamp"

# Geographic columns
DEPARTURE_COUNTRY_COLUMN: str = "Departure Country"
ARRIVAL_COUNTRY_COLUMN: str = "Arrival Country"

# Metrics columns
CARBON_EMISSION_COLUMN: str = "Carbon Emission"
NET_COSTS_COLUMN: str = "Net Costs"
HOTEL_NIGHTS_COLUMN: str = "Hotel Nights"

# Policy columns
OUT_OF_POLICY_COLUMN: str = "Out of Policy"
OUT_OF_POLICY_YES_VALUE: str = "Yes"

# Calculated columns (created during optimization)
OPTIMIZED_CO2_COLUMN: str = "optimized_carbon_emission"
OPTIMIZED_COST_COLUMN: str = "optimized_net_cost"

# =============================================================================
# OPTIMIZATION REDUCTION FACTORS
# =============================================================================
# These factors represent the estimated reduction in CO2 and costs when
# applying each optimization strategy. Values are multipliers (e.g., 0.88 = 12% reduction).

# Strategy 1: Class Downgrade
# Business/First class → Economy reduces emissions by ~12% and costs by ~18%
CLASS_DOWNGRADE_CO2_REDUCTION_FACTOR: float = 0.88
CLASS_DOWNGRADE_COST_REDUCTION_FACTOR: float = 0.82

# Strategy 2: Short-haul Modal Shift (<700km flights → trains)
# Trains produce ~75% less CO2 than flights on short routes
SHORT_HAUL_CO2_REDUCTION_FACTOR: float = 0.25
SHORT_HAUL_COST_REDUCTION_FACTOR: float = 0.65
SHORT_HAUL_HOTEL_NIGHTS_THRESHOLD: int = 2  # Proxy for <700km distance

# Strategy 3: Trip Bundling
# Combining nearby trips reduces redundant travel by ~50% CO2 and ~40% costs
TRIP_BUNDLING_CO2_SAVINGS_FACTOR: float = 0.5
TRIP_BUNDLING_COST_SAVINGS_FACTOR: float = 0.4
TRIP_BUNDLING_TIME_WINDOW_DAYS: int = 5

# Strategy 4: EU/Asia Train Priority
# Regional train routes are ~70% more efficient than flights
TRAIN_PRIORITY_CO2_REDUCTION_FACTOR: float = 0.30
TRAIN_PRIORITY_COST_REDUCTION_FACTOR: float = 0.75

# Strategy 5: Policy Enforcement
# Enforcing travel policy compliance reduces waste by ~20% CO2 and ~15% costs
POLICY_ENFORCEMENT_CO2_REDUCTION_FACTOR: float = 0.80
POLICY_ENFORCEMENT_COST_REDUCTION_FACTOR: float = 0.85

# =============================================================================
# GEOGRAPHIC REGIONS
# =============================================================================
# Countries where train travel is a viable alternative to flying.
# Based on strong rail infrastructure in Europe and parts of Asia.

EU_ASIA_TRAIN_PRIORITY_COUNTRIES: List[str] = [
    "DE",  # Germany - extensive high-speed rail network
    "FR",  # France - TGV network
    "IT",  # Italy - Frecce network
    "ES",  # Spain - AVE network
    "NL",  # Netherlands - strong regional rail
    "SE",  # Sweden - SJ high-speed
    "CN",  # China - world's largest high-speed rail network
    "JP",  # Japan - Shinkansen
    "KR",  # South Korea - KTX
    "IN",  # India - expanding rail network
]

# =============================================================================
# REPORTING CONFIGURATION
# =============================================================================
# Formatting settings for output reports
CURRENCY_SYMBOL: str = "$"
CO2_UNIT: str = "kg"
DECIMAL_PLACES_PERCENTAGE: int = 2
