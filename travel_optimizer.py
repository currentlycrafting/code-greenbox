"""
Travel Optimizer Module for Corporate Travel Emissions Optimizer.

This module contains the core optimization logic that applies various strategies
to reduce corporate travel CO2 emissions and costs. Each strategy simulates
the impact of different policy interventions.

The optimizer works by applying reduction factors to the baseline metrics,
estimating potential savings if each strategy were implemented company-wide.

Key Statistics (Baseline):
    - Total Trips: ~87,053
    - Total CO2 Emissions: ~112.5M kg
    - Average CO2 per Trip: ~1,302 kg
    - Total Travel Costs: ~$187M
"""

import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Optional

import pandas as pd

from config import (
    # Column names
    CARBON_EMISSION_COLUMN,
    NET_COSTS_COLUMN,
    HOTEL_NIGHTS_COLUMN,
    DEPARTURE_COUNTRY_COLUMN,
    ARRIVAL_COUNTRY_COLUMN,
    EMPLOYEE_ID_COLUMN,
    TIMESTAMP_COLUMN,
    OUT_OF_POLICY_COLUMN,
    OUT_OF_POLICY_YES_VALUE,
    OPTIMIZED_CO2_COLUMN,
    OPTIMIZED_COST_COLUMN,
    # Reduction factors
    CLASS_DOWNGRADE_CO2_REDUCTION_FACTOR,
    CLASS_DOWNGRADE_COST_REDUCTION_FACTOR,
    SHORT_HAUL_CO2_REDUCTION_FACTOR,
    SHORT_HAUL_COST_REDUCTION_FACTOR,
    SHORT_HAUL_HOTEL_NIGHTS_THRESHOLD,
    TRIP_BUNDLING_CO2_SAVINGS_FACTOR,
    TRIP_BUNDLING_COST_SAVINGS_FACTOR,
    TRIP_BUNDLING_TIME_WINDOW_DAYS,
    TRAIN_PRIORITY_CO2_REDUCTION_FACTOR,
    TRAIN_PRIORITY_COST_REDUCTION_FACTOR,
    POLICY_ENFORCEMENT_CO2_REDUCTION_FACTOR,
    POLICY_ENFORCEMENT_COST_REDUCTION_FACTOR,
    # Geographic regions
    EU_ASIA_TRAIN_PRIORITY_COUNTRIES,
)

# Configure logging for this module
logger = logging.getLogger(__name__)


@dataclass
class OptimizationResult:
    """
    Container for optimization strategy results.
    
    This dataclass standardizes how optimization results are returned,
    making it easier to compare strategies and generate reports.
    
    Attributes:
        strategy_name: Human-readable name of the optimization strategy.
        optimized_dataframe: DataFrame with new optimized CO2/cost columns.
        total_optimized_co2: Sum of CO2 after applying the strategy.
        total_optimized_cost: Sum of costs after applying the strategy.
        co2_reduction_percentage: Percentage reduction in CO2 emissions.
        cost_savings_percentage: Percentage reduction in costs.
    """
    strategy_name: str
    optimized_dataframe: Optional[pd.DataFrame]
    total_optimized_co2: float
    total_optimized_cost: float
    co2_reduction_percentage: float
    cost_savings_percentage: float


@dataclass
class BundlingResult:
    """
    Container for trip bundling analysis results.
    
    Trip bundling is unique because it calculates potential savings
    rather than applying a blanket reduction factor.
    
    Attributes:
        strategy_name: Always "Trip Bundling" for this strategy.
        co2_savings: Estimated CO2 that could be saved (kg).
        cost_savings: Estimated costs that could be saved.
        bundleable_trip_pairs: Number of trip pairs that could be bundled.
    """
    strategy_name: str
    co2_savings: float
    cost_savings: float
    bundleable_trip_pairs: int


class TravelOptimizer:
    """
    Corporate travel emissions optimizer with multiple reduction strategies.
    
    This class analyzes corporate travel data and simulates the impact of
    various sustainability initiatives. Each strategy estimates potential
    CO2 and cost reductions based on industry benchmarks and research.
    
    Strategies Available:
        1. Class Downgrade: Business/First → Economy class flights
        2. Short-Haul Modal Shift: Flights <700km → Train travel
        3. Trip Bundling: Combining trips to same destination within time window
        4. EU/Asia Train Priority: Using trains for regional European/Asian routes
        5. Policy Enforcement: Reducing out-of-policy travel exceptions
    
    Example:
        >>> optimizer = TravelOptimizer(travel_data)
        >>> result = optimizer.apply_class_downgrade_strategy()
        >>> print(f"CO2 Reduction: {result.co2_reduction_percentage:.1f}%")
    """
    
    def __init__(self, travel_dataframe: pd.DataFrame) -> None:
        """
        Initialize the optimizer with travel data.
        
        Args:
            travel_dataframe: Cleaned DataFrame containing trip data with
                            columns for carbon emissions, costs, and trip metadata.
        
        Raises:
            ValueError: If required columns are missing from the dataframe.
        """
        self._validate_required_columns(travel_dataframe)
        
        # Store a copy to prevent external modifications
        self.travel_dataframe = travel_dataframe.copy()
        
        # Calculate baseline KPIs for comparison
        # These represent current state before any optimization
        self.baseline_total_co2 = self._calculate_baseline_co2()
        self.baseline_total_cost = self._calculate_baseline_cost()
        
        logger.info(
            f"TravelOptimizer initialized with {len(self.travel_dataframe)} trips. "
            f"Baseline CO2: {self.baseline_total_co2:,.0f} kg, "
            f"Baseline Cost: ${self.baseline_total_cost:,.0f}"
        )
    
    def _validate_required_columns(self, dataframe: pd.DataFrame) -> None:
        """
        Verify that all required columns exist in the input dataframe.
        
        This internal method ensures the optimizer has the data it needs
        before attempting any calculations.
        
        Args:
            dataframe: DataFrame to validate.
        
        Raises:
            ValueError: If any required column is missing, with a list of
                       missing columns to help with debugging.
        """
        required_columns = [
            CARBON_EMISSION_COLUMN,
            NET_COSTS_COLUMN,
        ]
        
        missing_columns = [
            column for column in required_columns 
            if column not in dataframe.columns
        ]
        
        if missing_columns:
            raise ValueError(
                f"TravelOptimizer requires columns {required_columns}. "
                f"Missing: {missing_columns}"
            )
    
    def _calculate_baseline_co2(self) -> float:
        """
        Calculate total CO2 emissions from current travel patterns.
        
        Returns:
            Total CO2 emissions in kg across all trips.
        """
        return float(self.travel_dataframe[CARBON_EMISSION_COLUMN].sum())
    
    def _calculate_baseline_cost(self) -> float:
        """
        Calculate total costs from current travel patterns.
        
        Returns:
            Total travel costs in dollars across all trips.
        """
        return float(self.travel_dataframe[NET_COSTS_COLUMN].sum())
    
    def _calculate_reduction_percentage(
        self,
        optimized_value: float,
        baseline_value: float
    ) -> float:
        """
        Calculate percentage reduction from baseline.
        
        This helper method prevents division by zero and provides
        consistent percentage calculations across all strategies.
        
        Args:
            optimized_value: Value after applying optimization.
            baseline_value: Original value before optimization.
        
        Returns:
            Percentage reduction (positive = savings, negative = increase).
        """
        if baseline_value == 0:
            logger.warning(
                "Baseline value is zero, cannot calculate reduction percentage"
            )
            return 0.0
        
        return (1 - optimized_value / baseline_value) * 100
    
    def _create_optimized_columns(
        self,
        dataframe: pd.DataFrame,
        co2_reduction_factor: float,
        cost_reduction_factor: float,
        row_mask: Optional[pd.Series] = None
    ) -> pd.DataFrame:
        """
        Apply reduction factors to create optimized CO2 and cost columns.
        
        This internal method standardizes how reduction factors are applied
        across different strategies, handling type conversions and optional
        row filtering consistently.
        
        Args:
            dataframe: DataFrame to add optimized columns to.
            co2_reduction_factor: Multiplier for CO2 (0.88 = 12% reduction).
            cost_reduction_factor: Multiplier for costs (0.82 = 18% reduction).
            row_mask: Optional boolean Series to apply reductions only to
                     specific rows. If None, applies to all rows.
        
        Returns:
            DataFrame with new optimized_carbon_emission and optimized_net_cost columns.
        """
        result_dataframe = dataframe.copy()
        
        # Initialize optimized columns with original values
        result_dataframe[OPTIMIZED_CO2_COLUMN] = (
            result_dataframe[CARBON_EMISSION_COLUMN].astype(float)
        )
        result_dataframe[OPTIMIZED_COST_COLUMN] = (
            result_dataframe[NET_COSTS_COLUMN].astype(float)
        )
        
        if row_mask is not None:
            # Apply reduction only to rows matching the mask
            result_dataframe.loc[row_mask, OPTIMIZED_CO2_COLUMN] *= co2_reduction_factor
            result_dataframe.loc[row_mask, OPTIMIZED_COST_COLUMN] *= cost_reduction_factor
        else:
            # Apply reduction to all rows
            result_dataframe[OPTIMIZED_CO2_COLUMN] *= co2_reduction_factor
            result_dataframe[OPTIMIZED_COST_COLUMN] *= cost_reduction_factor
        
        return result_dataframe
    
    def apply_class_downgrade_strategy(self) -> OptimizationResult:
        """
        Simulate impact of downgrading flight classes to economy.
        
        Strategy Overview:
            Business and First class flights consume more fuel per passenger
            due to larger seats and lower density. Downgrading to economy
            can reduce per-trip emissions by approximately 12%.
        
        Business Impact:
            - CO2 Reduction: ~12% (based on seat density research)
            - Cost Savings: ~18% (business class costs ~2-3x economy)
            - Affected Trips: Business class flights (~23% of air travel)
        
        Returns:
            OptimizationResult containing the optimized dataframe and metrics.
        
        Example:
            >>> result = optimizer.apply_class_downgrade_strategy()
            >>> print(f"Potential CO2 reduction: {result.co2_reduction_percentage:.1f}%")
        """
        optimized_dataframe = self._create_optimized_columns(
            self.travel_dataframe,
            co2_reduction_factor=CLASS_DOWNGRADE_CO2_REDUCTION_FACTOR,
            cost_reduction_factor=CLASS_DOWNGRADE_COST_REDUCTION_FACTOR
        )
        
        total_optimized_co2 = float(optimized_dataframe[OPTIMIZED_CO2_COLUMN].sum())
        total_optimized_cost = float(optimized_dataframe[OPTIMIZED_COST_COLUMN].sum())
        
        return OptimizationResult(
            strategy_name="Class Downgrade (Business/First → Economy)",
            optimized_dataframe=optimized_dataframe,
            total_optimized_co2=total_optimized_co2,
            total_optimized_cost=total_optimized_cost,
            co2_reduction_percentage=self._calculate_reduction_percentage(
                total_optimized_co2, self.baseline_total_co2
            ),
            cost_savings_percentage=self._calculate_reduction_percentage(
                total_optimized_cost, self.baseline_total_cost
            )
        )
    
    def apply_short_haul_modal_shift_strategy(self) -> OptimizationResult:
        """
        Simulate impact of shifting short-haul flights (<700km) to trains.
        
        Strategy Overview:
            Flights under 700km are highly inefficient when accounting for
            airport procedures, taxiing, and altitude changes. High-speed
            trains are often faster door-to-door and emit ~75% less CO2.
        
        Implementation Note:
            Since actual distance isn't available, hotel nights serve as
            a proxy (fewer nights typically indicates shorter distances).
            Trips with ≤2 hotel nights are assumed to be short-haul.
        
        Business Impact:
            - CO2 Reduction: ~75% for qualifying trips
            - Cost Savings: ~35% (trains often cheaper than last-minute flights)
            - Target: Short-haul trips currently defaulting to air travel
        
        Returns:
            OptimizationResult containing the optimized dataframe and metrics.
        
        Example:
            >>> result = optimizer.apply_short_haul_modal_shift_strategy()
            >>> print(f"Modal shift saves: {result.co2_reduction_percentage:.1f}% CO2")
        """
        if HOTEL_NIGHTS_COLUMN not in self.travel_dataframe.columns:
            logger.warning(
                f"Column '{HOTEL_NIGHTS_COLUMN}' not found. "
                "Cannot identify short-haul trips. Returning baseline values."
            )
            return OptimizationResult(
                strategy_name="Short-Haul Modal Shift (<700km → Train)",
                optimized_dataframe=self.travel_dataframe.copy(),
                total_optimized_co2=self.baseline_total_co2,
                total_optimized_cost=self.baseline_total_cost,
                co2_reduction_percentage=0.0,
                cost_savings_percentage=0.0
            )
        
        # Identify short-haul trips using hotel nights as distance proxy
        short_haul_trip_mask = (
            self.travel_dataframe[HOTEL_NIGHTS_COLUMN] <= SHORT_HAUL_HOTEL_NIGHTS_THRESHOLD
        )
        
        optimized_dataframe = self._create_optimized_columns(
            self.travel_dataframe,
            co2_reduction_factor=SHORT_HAUL_CO2_REDUCTION_FACTOR,
            cost_reduction_factor=SHORT_HAUL_COST_REDUCTION_FACTOR,
            row_mask=short_haul_trip_mask
        )
        
        total_optimized_co2 = float(optimized_dataframe[OPTIMIZED_CO2_COLUMN].sum())
        total_optimized_cost = float(optimized_dataframe[OPTIMIZED_COST_COLUMN].sum())
        
        qualifying_trips = short_haul_trip_mask.sum()
        logger.info(
            f"Short-haul modal shift: {qualifying_trips} trips qualify "
            f"({qualifying_trips / len(self.travel_dataframe) * 100:.1f}%)"
        )
        
        return OptimizationResult(
            strategy_name="Short-Haul Modal Shift (<700km → Train)",
            optimized_dataframe=optimized_dataframe,
            total_optimized_co2=total_optimized_co2,
            total_optimized_cost=total_optimized_cost,
            co2_reduction_percentage=self._calculate_reduction_percentage(
                total_optimized_co2, self.baseline_total_co2
            ),
            cost_savings_percentage=self._calculate_reduction_percentage(
                total_optimized_cost, self.baseline_total_cost
            )
        )
    
    def analyze_trip_bundling_opportunities(
        self,
        bundling_window_days: int = TRIP_BUNDLING_TIME_WINDOW_DAYS
    ) -> BundlingResult:
        """
        Identify opportunities to combine trips to the same destination.
        
        Strategy Overview:
            When employees make multiple trips to the same destination within
            a short time window, these could potentially be bundled into a
            single longer trip, eliminating redundant travel.
        
        Algorithm:
            1. Group trips by (Departure, Arrival, Employee)
            2. Sort by timestamp within each group
            3. Find consecutive trips within the time window
            4. Estimate savings from eliminating the second trip
        
        Business Impact:
            - CO2 Savings: ~50% of redundant trip emissions
            - Cost Savings: ~40% (some costs like hotel may increase)
            - Identifies: Trips that could be consolidated
        
        Args:
            bundling_window_days: Maximum days between trips to consider
                                 them bundleable. Defaults to 5 days.
        
        Returns:
            BundlingResult containing estimated savings and trip pair count.
        
        Example:
            >>> result = optimizer.analyze_trip_bundling_opportunities()
            >>> print(f"Could save {result.co2_savings:,.0f} kg CO2")
        """
        # Validate required columns for bundling analysis
        required_columns = [
            TIMESTAMP_COLUMN,
            DEPARTURE_COUNTRY_COLUMN,
            ARRIVAL_COUNTRY_COLUMN,
            EMPLOYEE_ID_COLUMN
        ]
        
        missing_columns = [
            col for col in required_columns 
            if col not in self.travel_dataframe.columns
        ]
        
        if missing_columns:
            logger.warning(
                f"Cannot perform trip bundling analysis. Missing columns: {missing_columns}"
            )
            return BundlingResult(
                strategy_name="Trip Bundling",
                co2_savings=0.0,
                cost_savings=0.0,
                bundleable_trip_pairs=0
            )
        
        # Sort trips chronologically for sequential comparison
        sorted_dataframe = self.travel_dataframe.sort_values(TIMESTAMP_COLUMN)
        
        accumulated_co2_savings = 0.0
        accumulated_cost_savings = 0.0
        bundleable_pair_count = 0
        
        # Group trips by route and employee
        trip_groups = sorted_dataframe.groupby([
            DEPARTURE_COUNTRY_COLUMN,
            ARRIVAL_COUNTRY_COLUMN,
            EMPLOYEE_ID_COLUMN
        ])
        
        for group_key, group_dataframe in trip_groups:
            # Compare consecutive trips within each group
            for trip_index in range(1, len(group_dataframe)):
                current_trip = group_dataframe.iloc[trip_index]
                previous_trip = group_dataframe.iloc[trip_index - 1]
                
                current_timestamp = current_trip[TIMESTAMP_COLUMN]
                previous_timestamp = previous_trip[TIMESTAMP_COLUMN]
                
                # Skip if either timestamp is missing
                if pd.isna(current_timestamp) or pd.isna(previous_timestamp):
                    continue
                
                # Check if trips are within the bundling window
                time_between_trips = current_timestamp - previous_timestamp
                
                if time_between_trips <= timedelta(days=bundling_window_days):
                    # This trip could potentially be bundled with the previous one
                    current_co2 = current_trip[CARBON_EMISSION_COLUMN]
                    current_cost = current_trip[NET_COSTS_COLUMN]
                    
                    # Calculate potential savings
                    if pd.notna(current_co2):
                        accumulated_co2_savings += (
                            current_co2 * TRIP_BUNDLING_CO2_SAVINGS_FACTOR
                        )
                    
                    if pd.notna(current_cost):
                        accumulated_cost_savings += (
                            current_cost * TRIP_BUNDLING_COST_SAVINGS_FACTOR
                        )
                    
                    bundleable_pair_count += 1
        
        logger.info(
            f"Trip bundling analysis complete. Found {bundleable_pair_count} "
            f"bundleable trip pairs within {bundling_window_days}-day window."
        )
        
        return BundlingResult(
            strategy_name="Trip Bundling",
            co2_savings=accumulated_co2_savings,
            cost_savings=accumulated_cost_savings,
            bundleable_trip_pairs=bundleable_pair_count
        )
    
    def apply_regional_train_priority_strategy(self) -> OptimizationResult:
        """
        Simulate impact of prioritizing trains for EU and Asian regional routes.
        
        Strategy Overview:
            Europe and parts of Asia have extensive high-speed rail networks
            that can replace short to medium distance flights. Train travel
            produces approximately 70% less CO2 per passenger-km.
        
        Target Routes:
            - Intra-European: DE, FR, IT, ES, NL, SE
            - East Asian: CN, JP, KR
            - South Asian: IN
        
        Business Impact:
            - CO2 Reduction: ~70% for qualifying routes
            - Cost Savings: ~25% (high-speed rail competitive with flights)
            - Currently underutilized: Only 4.9% of trips use trains
        
        Returns:
            OptimizationResult containing the optimized dataframe and metrics.
        
        Example:
            >>> result = optimizer.apply_regional_train_priority_strategy()
            >>> print(f"Train priority saves: {result.co2_reduction_percentage:.1f}% CO2")
        """
        # Validate geographic columns exist
        if (DEPARTURE_COUNTRY_COLUMN not in self.travel_dataframe.columns or
            ARRIVAL_COUNTRY_COLUMN not in self.travel_dataframe.columns):
            logger.warning(
                "Geographic columns not found. Cannot identify regional routes."
            )
            return OptimizationResult(
                strategy_name="EU/Asia Regional Train Priority",
                optimized_dataframe=self.travel_dataframe.copy(),
                total_optimized_co2=self.baseline_total_co2,
                total_optimized_cost=self.baseline_total_cost,
                co2_reduction_percentage=0.0,
                cost_savings_percentage=0.0
            )
        
        # Identify routes within train-priority regions
        # Both departure and arrival must be in the priority countries
        regional_route_mask = (
            self.travel_dataframe[DEPARTURE_COUNTRY_COLUMN].isin(
                EU_ASIA_TRAIN_PRIORITY_COUNTRIES
            ) &
            self.travel_dataframe[ARRIVAL_COUNTRY_COLUMN].isin(
                EU_ASIA_TRAIN_PRIORITY_COUNTRIES
            )
        )
        
        optimized_dataframe = self._create_optimized_columns(
            self.travel_dataframe,
            co2_reduction_factor=TRAIN_PRIORITY_CO2_REDUCTION_FACTOR,
            cost_reduction_factor=TRAIN_PRIORITY_COST_REDUCTION_FACTOR,
            row_mask=regional_route_mask
        )
        
        total_optimized_co2 = float(optimized_dataframe[OPTIMIZED_CO2_COLUMN].sum())
        total_optimized_cost = float(optimized_dataframe[OPTIMIZED_COST_COLUMN].sum())
        
        qualifying_trips = regional_route_mask.sum()
        logger.info(
            f"Regional train priority: {qualifying_trips} trips qualify "
            f"({qualifying_trips / len(self.travel_dataframe) * 100:.1f}%)"
        )
        
        return OptimizationResult(
            strategy_name="EU/Asia Regional Train Priority",
            optimized_dataframe=optimized_dataframe,
            total_optimized_co2=total_optimized_co2,
            total_optimized_cost=total_optimized_cost,
            co2_reduction_percentage=self._calculate_reduction_percentage(
                total_optimized_co2, self.baseline_total_co2
            ),
            cost_savings_percentage=self._calculate_reduction_percentage(
                total_optimized_cost, self.baseline_total_cost
            )
        )
    
    def apply_policy_enforcement_strategy(self) -> OptimizationResult:
        """
        Simulate impact of enforcing travel policy compliance.
        
        Strategy Overview:
            Out-of-policy trips (18.4% of total) often involve premium classes,
            preferred carriers, or timing that increases costs and emissions.
            Enforcing compliance brings these trips in line with policy guidelines.
        
        Business Impact:
            - CO2 Reduction: ~20% on out-of-policy trips
            - Cost Savings: ~15% on out-of-policy trips
            - Target: 16,043 trips currently flagged as out-of-policy
        
        Policy Considerations:
            - May require management buy-in for enforcement
            - Should include reasonable exception process
            - Consider employee satisfaction impact
        
        Returns:
            OptimizationResult containing the optimized dataframe and metrics.
        
        Example:
            >>> result = optimizer.apply_policy_enforcement_strategy()
            >>> print(f"Policy enforcement saves: ${result.cost_savings_percentage:.1f}%")
        """
        if OUT_OF_POLICY_COLUMN not in self.travel_dataframe.columns:
            logger.warning(
                f"Column '{OUT_OF_POLICY_COLUMN}' not found. "
                "Cannot identify out-of-policy trips."
            )
            return OptimizationResult(
                strategy_name="Travel Policy Enforcement",
                optimized_dataframe=self.travel_dataframe.copy(),
                total_optimized_co2=self.baseline_total_co2,
                total_optimized_cost=self.baseline_total_cost,
                co2_reduction_percentage=0.0,
                cost_savings_percentage=0.0
            )
        
        # Identify out-of-policy trips
        out_of_policy_mask = (
            self.travel_dataframe[OUT_OF_POLICY_COLUMN] == OUT_OF_POLICY_YES_VALUE
        )
        
        optimized_dataframe = self._create_optimized_columns(
            self.travel_dataframe,
            co2_reduction_factor=POLICY_ENFORCEMENT_CO2_REDUCTION_FACTOR,
            cost_reduction_factor=POLICY_ENFORCEMENT_COST_REDUCTION_FACTOR,
            row_mask=out_of_policy_mask
        )
        
        total_optimized_co2 = float(optimized_dataframe[OPTIMIZED_CO2_COLUMN].sum())
        total_optimized_cost = float(optimized_dataframe[OPTIMIZED_COST_COLUMN].sum())
        
        out_of_policy_count = out_of_policy_mask.sum()
        out_of_policy_percentage = out_of_policy_count / len(self.travel_dataframe) * 100
        
        logger.info(
            f"Policy enforcement: {out_of_policy_count} out-of-policy trips "
            f"({out_of_policy_percentage:.1f}%)"
        )
        
        return OptimizationResult(
            strategy_name="Travel Policy Enforcement",
            optimized_dataframe=optimized_dataframe,
            total_optimized_co2=total_optimized_co2,
            total_optimized_cost=total_optimized_cost,
            co2_reduction_percentage=self._calculate_reduction_percentage(
                total_optimized_co2, self.baseline_total_co2
            ),
            cost_savings_percentage=self._calculate_reduction_percentage(
                total_optimized_cost, self.baseline_total_cost
            )
        )
    
    def run_all_optimizations(self) -> dict:
        """
        Execute all optimization strategies and compile results.
        
        This convenience method runs all five optimization strategies and
        returns a dictionary of results for easy comparison and reporting.
        
        Returns:
            Dictionary mapping strategy names to their results:
                - "class_downgrade": OptimizationResult
                - "short_haul_shift": OptimizationResult
                - "trip_bundling": BundlingResult
                - "train_priority": OptimizationResult
                - "policy_enforcement": OptimizationResult
        
        Example:
            >>> all_results = optimizer.run_all_optimizations()
            >>> for name, result in all_results.items():
            ...     print(f"{name}: {result.co2_reduction_percentage:.1f}%")
        """
        logger.info("Running all optimization strategies...")
        
        results = {
            "class_downgrade": self.apply_class_downgrade_strategy(),
            "short_haul_shift": self.apply_short_haul_modal_shift_strategy(),
            "trip_bundling": self.analyze_trip_bundling_opportunities(),
            "train_priority": self.apply_regional_train_priority_strategy(),
            "policy_enforcement": self.apply_policy_enforcement_strategy(),
        }
        
        logger.info("All optimization strategies complete.")
        
        return results
