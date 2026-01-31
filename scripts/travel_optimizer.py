"""
Travel Optimizer Module for Corporate Travel Emissions Optimizer.

This module contains the core optimization logic that applies various strategies
to reduce corporate travel CO2 emissions while maximizing revenue.

IMPORTANT: The "Net Costs" column represents REVENUE, not cost. Our goal is to:
    1. MAXIMIZE revenue (keep it as high as possible)
    2. MINIMIZE CO2 emissions (reduce environmental impact)

The optimizer uses binary search to find optimal application rates for each
strategy that balance these two competing objectives.

Key Statistics (Baseline):
    - Total Trips: ~87,053
    - Total CO2 Emissions: ~112.5M kg
    - Average CO2 per Trip: ~1,302 kg
    - Total Revenue: ~$187M
"""

import logging
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Optional, List, Tuple, Dict, Union

import pandas as pd
import numpy as np

from config import (
    # Column names
    CARBON_EMISSION_COLUMN,
    NET_COSTS_COLUMN,  # NOTE: This is actually REVENUE, not cost
    HOTEL_NIGHTS_COLUMN,
    DEPARTURE_COUNTRY_COLUMN,
    ARRIVAL_COUNTRY_COLUMN,
    EMPLOYEE_ID_COLUMN,
    TIMESTAMP_COLUMN,
    OUT_OF_POLICY_COLUMN,
    OUT_OF_POLICY_YES_VALUE,
    OPTIMIZED_CO2_COLUMN,
    OPTIMIZED_COST_COLUMN,
    SHORT_HAUL_HOTEL_NIGHTS_THRESHOLD,
    TRIP_BUNDLING_TIME_WINDOW_DAYS,
    # Geographic regions
    EU_ASIA_TRAIN_PRIORITY_COUNTRIES,
)

# Configure logging for this module
logger = logging.getLogger(__name__)

# Rename for clarity: NET_COSTS_COLUMN is actually revenue
REVENUE_COLUMN = NET_COSTS_COLUMN
OPTIMIZED_REVENUE_COLUMN = OPTIMIZED_COST_COLUMN


@dataclass
class OptimizationResult:
    """
    Container for optimization strategy results.
    
    This dataclass standardizes how optimization results are returned,
    making it easier to compare strategies and generate reports.
    
    Attributes:
        strategy_name: Name of the current optimization strategy.
        optimized_dataframe: DataFrame with new optimized CO2/revenue columns.
        total_optimized_co2: Sum of CO2 after applying the strategy.
        total_optimized_revenue: Sum of revenue after applying the strategy.
        co2_reduction_percentage: Percentage reduction in CO2 emissions.
        revenue_retention_percentage: Percentage of original revenue retained (higher is better).
        application_rate: The optimal rate at which to apply this strategy (0.0 to 1.0).
        efficiency_score: CO2 reduction per unit of revenue impact (higher is better).
        affected_trips: Number of trips affected by this strategy.
    """

    strategy_name: str
    optimized_dataframe: Optional[pd.DataFrame]
    total_optimized_co2: float
    total_optimized_revenue: float
    co2_reduction_percentage: float
    revenue_retention_percentage: float
    application_rate: float = 1.0
    efficiency_score: float = 0.0
    affected_trips: int = 0


@dataclass
class BundlingResult:
    """
    Container for trip bundling analysis results. 
    Trip bundling is unique because it calculates potential savings
    rather than applying a blanket reduction factor.
    
    Attributes:
        strategy_name: Always "Trip Bundling" for this strategy.
        co2_savings: Estimated CO2 that could be saved (kg).
        revenue_impact: Estimated revenue change (can be positive or negative).
        bundleable_trip_pairs: Number of trip pairs that could be bundled.
        application_rate: The optimal rate at which to apply bundling.
        efficiency_score: CO2 reduction per unit of revenue impact.
    """

    strategy_name: str
    co2_savings: float
    revenue_impact: float
    bundleable_trip_pairs: int
    application_rate: float = 1.0
    efficiency_score: float = 0.0


@dataclass
class StrategyRanking:
    """
    Represents a strategy's ranking based on efficiency.
    
    Attributes:
        rank: Position in ranking (1 = best).
        strategy_name: Name of the strategy.
        efficiency_score: CO2 saved per dollar of revenue impact.
        co2_reduction_percentage: Total CO2 reduction achievable.
        revenue_retention_percentage: Revenue retained after applying strategy.
        application_rate: Optimal application rate from binary search.
    """
    rank: int
    strategy_name: str
    efficiency_score: float
    co2_reduction_percentage: float
    revenue_retention_percentage: float
    application_rate: float


@dataclass
class CombinedOptimizationResult:
    """
    Result of applying multiple strategies in optimal combination.
    
    Attributes:
        strategies_applied: List of strategy names in order of application.
        total_co2_reduction_percentage: Combined CO2 reduction.
        total_revenue_retention_percentage: Revenue retained after all strategies.
        final_co2: Absolute CO2 after all optimizations.
        final_revenue: Absolute revenue after all optimizations.
        strategy_rankings: Ordered list of individual strategy rankings.
    """
    strategies_applied: List[str]
    total_co2_reduction_percentage: float
    total_revenue_retention_percentage: float
    final_co2: float
    final_revenue: float
    strategy_rankings: List[StrategyRanking] = field(default_factory=list)



# TravelOptimizer class to apply the optimization strategies to the travel data and calculate the baseline KPIs.

class TravelOptimizer:
    """
    Corporate travel emissions optimizer with multiple reduction strategies.
    
    This class analyzes corporate travel data and optimizes the trade-off between:
        - MAXIMIZING revenue (higher is better)
        - MINIMIZING CO2 emissions (lower is better)
    
    Uses binary search to find optimal application rates for each strategy
    that balance these competing objectives.
    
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
        >>> print(f"Revenue Retained: {result.revenue_retention_percentage:.1f}%")
    """
    
    def __init__(self, travel_dataframe: pd.DataFrame) -> None:
        """
        Initialize the optimizer with travel data.
        
        Args:
            travel_dataframe: Cleaned DataFrame containing trip data with
                            columns for carbon emissions, revenue, and trip metadata.
        
        Raises:
            ValueError: If required columns are missing from the dataframe.
        """
        self._validate_required_columns(travel_dataframe)
        
        # Store a copy to prevent external modifications
        self.travel_dataframe = travel_dataframe.copy()
        
        # Calculate baseline KPIs for comparison
        # These represent current state before any optimization
        self.baseline_total_co2 = self._calculate_baseline_co2()
        self.baseline_total_revenue = self._calculate_baseline_revenue()
        
        # For backwards compatibility, keep this alias
        self.baseline_total_cost = self.baseline_total_revenue
        
        logger.info(
            f"TravelOptimizer initialized with {len(self.travel_dataframe)} trips. "
            f"Baseline CO2: {self.baseline_total_co2:,.0f} kg, "
            f"Baseline Revenue: ${self.baseline_total_revenue:,.0f}"
        )
    
    def _validate_required_columns(self, dataframe: pd.DataFrame) -> None:
        """
        Verify that all required columns exist in the input dataframe.
        
        Args:
            dataframe: DataFrame to validate.
        
        Raises:
            ValueError: If any required column is missing.
        """
        required_columns = [
            CARBON_EMISSION_COLUMN,
            REVENUE_COLUMN,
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
        """Calculate total CO2 emissions from current travel patterns."""
        return float(self.travel_dataframe[CARBON_EMISSION_COLUMN].sum())
    
    def _calculate_baseline_revenue(self) -> float:
        """Calculate total revenue from current travel patterns."""
        return float(self.travel_dataframe[REVENUE_COLUMN].sum())
    
    def _calculate_reduction_percentage(self, optimized_value: float, baseline_value: float) -> float:
        """Calculate percentage reduction from baseline."""
        if baseline_value == 0:
            logger.warning("Baseline value is zero, cannot calculate reduction percentage")
            return 0.0
        return (1 - optimized_value / baseline_value) * 100
    
    def _calculate_retention_percentage(self, optimized_value: float, baseline_value: float) -> float:
        """Calculate percentage retained from baseline (higher is better for revenue)."""
        if baseline_value == 0:
            logger.warning("Baseline value is zero, cannot calculate retention percentage")
            return 0.0
        return (optimized_value / baseline_value) * 100
    
    def _calculate_efficiency_score(
        self,
        co2_reduction: float,
        revenue_impact: float
    ) -> float:
        """
        Calculate efficiency score: CO2 reduction per dollar of revenue impact.
        
        Higher scores mean more CO2 reduction for less revenue sacrifice.
        Positive revenue impact (revenue increase) gives infinite efficiency.
        
        Args:
            co2_reduction: Amount of CO2 reduced (kg).
            revenue_impact: Change in revenue (negative = loss, positive = gain).
        
        Returns:
            Efficiency score (higher is better).
        """
        if revenue_impact >= 0:
            # If revenue stays same or increases, efficiency is very high
            # Use a large number scaled by CO2 reduction
            return co2_reduction * 1000 if co2_reduction > 0 else 0.0
        else:
            # CO2 reduction per dollar of revenue lost
            return co2_reduction / abs(revenue_impact)
    
    def _binary_search_optimal_rate(
        self,
        eligible_trips_mask: pd.Series,
        co2_reduction_per_trip: float,
        revenue_factor_per_trip: float,
        min_co2_target_pct: float = 5.0,
        max_revenue_loss_pct: float = 10.0,
        tolerance: float = 0.001
    ) -> Tuple[float, float, float, float]:
        """
        Use binary search to find optimal application rate for a strategy.
        
        Finds the rate that maximizes CO2 reduction while keeping revenue
        loss within acceptable bounds, or finds the best trade-off point.
        
        Args:
            eligible_trips_mask: Boolean mask of trips eligible for this strategy.
            co2_reduction_per_trip: Factor to multiply CO2 by (e.g., 0.25 = 75% reduction).
            revenue_factor_per_trip: Factor to multiply revenue by (e.g., 0.9 = 10% reduction).
            min_co2_target_pct: Minimum CO2 reduction to aim for (%).
            max_revenue_loss_pct: Maximum acceptable revenue loss (%).
            tolerance: Convergence tolerance for binary search.
        
        Returns:
            Tuple of (optimal_rate, co2_reduction_pct, revenue_retention_pct, efficiency_score).
        """
        eligible_co2 = self.travel_dataframe.loc[eligible_trips_mask, CARBON_EMISSION_COLUMN].sum()
        eligible_revenue = self.travel_dataframe.loc[eligible_trips_mask, REVENUE_COLUMN].sum()
        
        if eligible_co2 == 0 or eligible_revenue == 0:
            return 0.0, 0.0, 100.0, 0.0
        
        # Binary search for optimal application rate
        low, high = 0.0, 1.0
        best_rate = 0.0
        best_score = -float('inf')
        best_metrics = (0.0, 100.0, 0.0)  # (co2_reduction_pct, revenue_retention_pct, efficiency)
        
        while high - low > tolerance:
            mid = (low + high) / 2
            
            # Calculate metrics at this application rate
            # CO2: We reduce by (1 - co2_reduction_per_trip) * rate of eligible trips
            co2_saved = eligible_co2 * (1 - co2_reduction_per_trip) * mid
            new_total_co2 = self.baseline_total_co2 - co2_saved
            co2_reduction_pct = self._calculate_reduction_percentage(new_total_co2, self.baseline_total_co2)
            
            # Revenue: We modify by revenue_factor_per_trip for rate of eligible trips
            revenue_change = eligible_revenue * (1 - revenue_factor_per_trip) * mid
            new_total_revenue = self.baseline_total_revenue - revenue_change
            revenue_retention_pct = self._calculate_retention_percentage(new_total_revenue, self.baseline_total_revenue)
            
            # Calculate objective: maximize CO2 reduction while keeping revenue high
            # Use a weighted score that balances both objectives
            revenue_loss_pct = 100 - revenue_retention_pct
            
            # Score function: reward CO2 reduction, penalize revenue loss
            # Higher weight on revenue preservation
            if revenue_loss_pct <= max_revenue_loss_pct:
                # Within acceptable revenue loss - maximize CO2 reduction
                score = co2_reduction_pct * 2 - revenue_loss_pct
            else:
                # Exceeding acceptable loss - heavy penalty
                score = co2_reduction_pct - revenue_loss_pct * 3
            
            efficiency = self._calculate_efficiency_score(co2_saved, -revenue_change)
            
            if score > best_score:
                best_score = score
                best_rate = mid
                best_metrics = (co2_reduction_pct, revenue_retention_pct, efficiency)
            
            # Decide which half to search
            # If revenue loss is acceptable, try higher rates for more CO2 reduction
            # If revenue loss is too high, try lower rates
            if revenue_loss_pct < max_revenue_loss_pct * 0.8:
                low = mid
            elif revenue_loss_pct > max_revenue_loss_pct:
                high = mid
            else:
                # Near the boundary - fine-tune
                # Try slightly higher to see if we can get more CO2 reduction
                test_rate = mid + tolerance * 2
                test_revenue_change = eligible_revenue * (1 - revenue_factor_per_trip) * test_rate
                test_revenue_retention = self._calculate_retention_percentage(
                    self.baseline_total_revenue - test_revenue_change,
                    self.baseline_total_revenue
                )
                if 100 - test_revenue_retention <= max_revenue_loss_pct:
                    low = mid
                else:
                    high = mid
        
        return best_rate, best_metrics[0], best_metrics[1], best_metrics[2]
    
    def _create_optimized_columns(
        self,
        dataframe: pd.DataFrame,
        co2_reduction_factor: float,
        revenue_factor: float,
        row_mask: Optional[pd.Series] = None,
        application_rate: float = 1.0
    ) -> pd.DataFrame:
        """
        Apply reduction factors to create optimized CO2 and revenue columns.
        
        Args:
            dataframe: DataFrame to add optimized columns to.
            co2_reduction_factor: Multiplier for CO2 (0.25 = 75% reduction).
            revenue_factor: Multiplier for revenue.
            row_mask: Optional boolean Series to apply reductions only to specific rows.
            application_rate: Rate at which to apply the strategy (0.0 to 1.0).
        
        Returns:
            DataFrame with new optimized_carbon_emission and optimized_revenue columns.
        """
        result_dataframe = dataframe.copy()
        
        # Initialize optimized columns with original values
        result_dataframe[OPTIMIZED_CO2_COLUMN] = (
            result_dataframe[CARBON_EMISSION_COLUMN].astype(float)
        )
        result_dataframe[OPTIMIZED_REVENUE_COLUMN] = (
            result_dataframe[REVENUE_COLUMN].astype(float)
        )
        
        if row_mask is not None:
            # Determine which rows to actually apply to based on application_rate
            eligible_indices = result_dataframe[row_mask].index
            num_to_apply = int(len(eligible_indices) * application_rate)
            
            if num_to_apply > 0:
                # Select trips to apply strategy to (could be random or by efficiency)
                # For reproducibility, we'll select based on highest CO2 per revenue ratio
                eligible_df = result_dataframe.loc[eligible_indices].copy()
                eligible_df['_efficiency'] = (
                    eligible_df[CARBON_EMISSION_COLUMN] / 
                    eligible_df[REVENUE_COLUMN].replace(0, 1)
                )
                selected_indices = eligible_df.nlargest(num_to_apply, '_efficiency').index
                
                # Apply reduction to selected rows
                result_dataframe.loc[selected_indices, OPTIMIZED_CO2_COLUMN] *= co2_reduction_factor
                result_dataframe.loc[selected_indices, OPTIMIZED_REVENUE_COLUMN] *= revenue_factor
        else:
            # Apply to all rows with application rate
            num_rows = len(result_dataframe)
            num_to_apply = int(num_rows * application_rate)
            
            if num_to_apply > 0:
                result_dataframe['_efficiency'] = (
                    result_dataframe[CARBON_EMISSION_COLUMN] / 
                    result_dataframe[REVENUE_COLUMN].replace(0, 1)
                )
                selected_indices = result_dataframe.nlargest(num_to_apply, '_efficiency').index
                result_dataframe.loc[selected_indices, OPTIMIZED_CO2_COLUMN] *= co2_reduction_factor
                result_dataframe.loc[selected_indices, OPTIMIZED_REVENUE_COLUMN] *= revenue_factor
                result_dataframe.drop(columns=['_efficiency'], inplace=True)
        
        return result_dataframe

    # ------------------------------------------------------------------------------------------------
    # Strategy-specific CO2 and Revenue impact factors
    # These represent the per-trip impact when a strategy is applied
    # ------------------------------------------------------------------------------------------------
    
    # Class Downgrade: ~12% CO2 reduction, ~5% revenue reduction per affected trip
    CLASS_DOWNGRADE_CO2_FACTOR = 0.88  # 12% CO2 reduction
    CLASS_DOWNGRADE_REVENUE_FACTOR = 0.95  # 5% revenue reduction (less premium revenue)
    
    # Short-haul Modal Shift: ~75% CO2 reduction, ~10% revenue reduction per affected trip
    SHORT_HAUL_CO2_FACTOR = 0.25  # 75% CO2 reduction
    SHORT_HAUL_REVENUE_FACTOR = 0.90  # 10% revenue reduction (rail tickets cheaper)
    
    # Train Priority: ~70% CO2 reduction, ~15% revenue reduction per affected trip
    TRAIN_PRIORITY_CO2_FACTOR = 0.30  # 70% CO2 reduction
    TRAIN_PRIORITY_REVENUE_FACTOR = 0.85  # 15% revenue reduction
    
    # Policy Enforcement: ~20% CO2 reduction, ~5% revenue increase per affected trip
    POLICY_ENFORCEMENT_CO2_FACTOR = 0.80  # 20% CO2 reduction
    POLICY_ENFORCEMENT_REVENUE_FACTOR = 1.05  # 5% revenue increase (better compliance)
    
    def apply_class_downgrade_strategy(self) -> OptimizationResult:
        """
        Simulate impact of downgrading flight classes to economy.
        
        Uses binary search to find optimal application rate that balances:
            - CO2 reduction (higher rate = more reduction)
            - Revenue retention (lower rate = more revenue kept)
        
        Business Impact:
            - CO2 Reduction: ~12% per affected trip
            - Revenue Impact: ~5% reduction per affected trip (less premium revenue)
            - Target: Business/First class flights
        
        Returns:
            OptimizationResult with optimal application rate and metrics.
        """
        # All trips are potentially eligible for class downgrade
        all_trips_mask = pd.Series([True] * len(self.travel_dataframe), index=self.travel_dataframe.index)
        affected_trips = len(self.travel_dataframe)
        
        # Use binary search to find optimal application rate
        optimal_rate, co2_reduction_pct, revenue_retention_pct, efficiency = self._binary_search_optimal_rate(
            eligible_trips_mask=all_trips_mask,
            co2_reduction_per_trip=self.CLASS_DOWNGRADE_CO2_FACTOR,
            revenue_factor_per_trip=self.CLASS_DOWNGRADE_REVENUE_FACTOR,
            max_revenue_loss_pct=15.0
        )
        
        # Apply strategy at optimal rate
        optimized_dataframe = self._create_optimized_columns(
            self.travel_dataframe,
            co2_reduction_factor=self.CLASS_DOWNGRADE_CO2_FACTOR,
            revenue_factor=self.CLASS_DOWNGRADE_REVENUE_FACTOR,
            row_mask=all_trips_mask,
            application_rate=optimal_rate
        )
        
        total_optimized_co2 = float(optimized_dataframe[OPTIMIZED_CO2_COLUMN].sum())
        total_optimized_revenue = float(optimized_dataframe[OPTIMIZED_REVENUE_COLUMN].sum())
        
        return OptimizationResult(
            strategy_name="Class Downgrade (Business/First → Economy)",
            optimized_dataframe=optimized_dataframe,
            total_optimized_co2=total_optimized_co2,
            total_optimized_revenue=total_optimized_revenue,
            co2_reduction_percentage=self._calculate_reduction_percentage(
                total_optimized_co2, self.baseline_total_co2
            ),
            revenue_retention_percentage=self._calculate_retention_percentage(
                total_optimized_revenue, self.baseline_total_revenue
            ),
            application_rate=optimal_rate,
            efficiency_score=efficiency,
            affected_trips=int(affected_trips * optimal_rate)
        )
    
    def apply_short_haul_modal_shift_strategy(self) -> OptimizationResult:
        """
        Simulate impact of shifting short-haul flights (<700km) to trains.
        
        Uses binary search to find optimal application rate that balances:
            - CO2 reduction (~75% per affected trip)
            - Revenue retention (rail generates less revenue than flights)
        
        Implementation Note:
            Hotel nights serve as a proxy for distance (≤2 nights = short-haul).
        
        Returns:
            OptimizationResult with optimal application rate and metrics.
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
                total_optimized_revenue=self.baseline_total_revenue,
                co2_reduction_percentage=0.0,
                revenue_retention_percentage=100.0,
                application_rate=0.0,
                efficiency_score=0.0,
                affected_trips=0
            )
        
        # Identify short-haul trips using hotel nights as distance proxy
        short_haul_trip_mask = (
            self.travel_dataframe[HOTEL_NIGHTS_COLUMN] <= SHORT_HAUL_HOTEL_NIGHTS_THRESHOLD
        )
        
        qualifying_trips = short_haul_trip_mask.sum()
        logger.info(
            f"Short-haul modal shift: {qualifying_trips} trips qualify "
            f"({qualifying_trips / len(self.travel_dataframe) * 100:.1f}%)"
        )
        
        if qualifying_trips == 0:
            return OptimizationResult(
                strategy_name="Short-Haul Modal Shift (<700km → Train)",
                optimized_dataframe=self.travel_dataframe.copy(),
                total_optimized_co2=self.baseline_total_co2,
                total_optimized_revenue=self.baseline_total_revenue,
                co2_reduction_percentage=0.0,
                revenue_retention_percentage=100.0,
                application_rate=0.0,
                efficiency_score=0.0,
                affected_trips=0
            )
        
        # Use binary search to find optimal application rate
        optimal_rate, co2_reduction_pct, revenue_retention_pct, efficiency = self._binary_search_optimal_rate(
            eligible_trips_mask=short_haul_trip_mask,
            co2_reduction_per_trip=self.SHORT_HAUL_CO2_FACTOR,
            revenue_factor_per_trip=self.SHORT_HAUL_REVENUE_FACTOR,
            max_revenue_loss_pct=12.0
        )
        
        optimized_dataframe = self._create_optimized_columns(
            self.travel_dataframe,
            co2_reduction_factor=self.SHORT_HAUL_CO2_FACTOR,
            revenue_factor=self.SHORT_HAUL_REVENUE_FACTOR,
            row_mask=short_haul_trip_mask,
            application_rate=optimal_rate
        )
        
        total_optimized_co2 = float(optimized_dataframe[OPTIMIZED_CO2_COLUMN].sum())
        total_optimized_revenue = float(optimized_dataframe[OPTIMIZED_REVENUE_COLUMN].sum())
        
        return OptimizationResult(
            strategy_name="Short-Haul Modal Shift (<700km → Train)",
            optimized_dataframe=optimized_dataframe,
            total_optimized_co2=total_optimized_co2,
            total_optimized_revenue=total_optimized_revenue,
            co2_reduction_percentage=self._calculate_reduction_percentage(
                total_optimized_co2, self.baseline_total_co2
            ),
            revenue_retention_percentage=self._calculate_retention_percentage(
                total_optimized_revenue, self.baseline_total_revenue
            ),
            application_rate=optimal_rate,
            efficiency_score=efficiency,
            affected_trips=int(qualifying_trips * optimal_rate)
        )
    
    # Trip Bundling factors: ~50% CO2 reduction per bundled trip, revenue neutral or slightly positive
    BUNDLING_CO2_SAVINGS_FACTOR = 0.50  # 50% of trip's CO2 can be saved
    BUNDLING_REVENUE_FACTOR = 1.02  # 2% revenue increase (longer stays often mean more business)
    
    def analyze_trip_bundling_opportunities(
        self,
        bundling_window_days: int = TRIP_BUNDLING_TIME_WINDOW_DAYS
    ) -> BundlingResult:
        """
        Identify opportunities to combine trips to the same destination.
        
        Uses binary search to find optimal bundling rate that maximizes
        CO2 savings while maintaining or increasing revenue.
        
        Algorithm:
            1. Group trips by (Departure, Arrival, Employee)
            2. Find consecutive trips within the time window
            3. Use binary search to find optimal bundling rate
            4. Calculate combined impact on CO2 and revenue
        
        Business Impact:
            - CO2 Savings: ~50% of redundant trip emissions
            - Revenue Impact: Often neutral or positive (longer stays)
            - Identifies: Trips that could be consolidated
        
        Returns:
            BundlingResult with optimal application rate and efficiency score.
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
                revenue_impact=0.0,
                bundleable_trip_pairs=0,
                application_rate=0.0,
                efficiency_score=0.0
            )
        
        # Sort trips chronologically for sequential comparison
        sorted_dataframe = self.travel_dataframe.sort_values(TIMESTAMP_COLUMN)
        
        # Identify all bundleable trip pairs
        bundleable_trips = []
        
        trip_groups = sorted_dataframe.groupby([
            DEPARTURE_COUNTRY_COLUMN,
            ARRIVAL_COUNTRY_COLUMN,
            EMPLOYEE_ID_COLUMN
        ])
        
        for _, group_dataframe in trip_groups:
            for trip_index in range(1, len(group_dataframe)):
                current_trip = group_dataframe.iloc[trip_index]
                previous_trip = group_dataframe.iloc[trip_index - 1]
                
                current_timestamp = current_trip[TIMESTAMP_COLUMN]
                previous_timestamp = previous_trip[TIMESTAMP_COLUMN]
                
                if pd.isna(current_timestamp) or pd.isna(previous_timestamp):
                    continue
                
                time_between_trips = current_timestamp - previous_timestamp
                
                if time_between_trips <= timedelta(days=bundling_window_days):
                    current_co2 = current_trip[CARBON_EMISSION_COLUMN]
                    current_revenue = current_trip[REVENUE_COLUMN]
                    
                    if pd.notna(current_co2) and pd.notna(current_revenue):
                        bundleable_trips.append({
                            'co2': current_co2,
                            'revenue': current_revenue,
                            'efficiency': current_co2 / max(current_revenue, 1)
                        })
        
        bundleable_pair_count = len(bundleable_trips)
        
        if bundleable_pair_count == 0:
            logger.info("No bundleable trip pairs found.")
            return BundlingResult(
                strategy_name="Trip Bundling",
                co2_savings=0.0,
                revenue_impact=0.0,
                bundleable_trip_pairs=0,
                application_rate=0.0,
                efficiency_score=0.0
            )
        
        # Sort by efficiency (highest CO2/revenue ratio first)
        bundleable_trips.sort(key=lambda x: x['efficiency'], reverse=True)
        
        # Use binary search to find optimal bundling rate
        total_bundleable_co2 = sum(t['co2'] for t in bundleable_trips)
        total_bundleable_revenue = sum(t['revenue'] for t in bundleable_trips)
        
        best_rate = 1.0
        best_score = -float('inf')
        best_metrics = (0.0, 0.0)
        
        for rate in np.linspace(0.1, 1.0, 20):
            num_to_bundle = int(bundleable_pair_count * rate)
            if num_to_bundle == 0:
                continue
            
            selected = bundleable_trips[:num_to_bundle]
            co2_savings = sum(t['co2'] * self.BUNDLING_CO2_SAVINGS_FACTOR for t in selected)
            revenue_change = sum(t['revenue'] * (self.BUNDLING_REVENUE_FACTOR - 1) for t in selected)
            
            # Score: maximize CO2 savings while keeping revenue impact positive
            if revenue_change >= 0:
                score = co2_savings * 2 + revenue_change
            else:
                score = co2_savings - abs(revenue_change) * 2
            
            if score > best_score:
                best_score = score
                best_rate = rate
                best_metrics = (co2_savings, revenue_change)
        
        co2_savings, revenue_impact = best_metrics
        efficiency = self._calculate_efficiency_score(co2_savings, revenue_impact)
        
        logger.info(
            f"Trip bundling analysis complete. Found {bundleable_pair_count} "
            f"bundleable trip pairs. Optimal rate: {best_rate:.1%}"
        )
        
        return BundlingResult(
            strategy_name="Trip Bundling",
            co2_savings=co2_savings,
            revenue_impact=revenue_impact,
            bundleable_trip_pairs=bundleable_pair_count,
            application_rate=best_rate,
            efficiency_score=efficiency
        )
    
    def apply_regional_train_priority_strategy(self) -> OptimizationResult:
        """
        Simulate impact of prioritizing trains for EU and Asian regional routes.
        
        Uses binary search to find optimal application rate that balances:
            - CO2 reduction (~70% per affected trip)
            - Revenue retention (rail generates less revenue)
        
        Target Routes:
            - Intra-European: DE, FR, IT, ES, NL, SE
            - East Asian: CN, JP, KR
            - South Asian: IN
        
        Returns:
            OptimizationResult with optimal application rate and metrics.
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
                total_optimized_revenue=self.baseline_total_revenue,
                co2_reduction_percentage=0.0,
                revenue_retention_percentage=100.0,
                application_rate=0.0,
                efficiency_score=0.0,
                affected_trips=0
            )
        
        # Identify routes within train-priority regions
        regional_route_mask = (
            self.travel_dataframe[DEPARTURE_COUNTRY_COLUMN].isin(
                EU_ASIA_TRAIN_PRIORITY_COUNTRIES
            ) &
            self.travel_dataframe[ARRIVAL_COUNTRY_COLUMN].isin(
                EU_ASIA_TRAIN_PRIORITY_COUNTRIES
            )
        )
        
        qualifying_trips = regional_route_mask.sum()
        logger.info(
            f"Regional train priority: {qualifying_trips} trips qualify "
            f"({qualifying_trips / len(self.travel_dataframe) * 100:.1f}%)"
        )
        
        if qualifying_trips == 0:
            return OptimizationResult(
                strategy_name="EU/Asia Regional Train Priority",
                optimized_dataframe=self.travel_dataframe.copy(),
                total_optimized_co2=self.baseline_total_co2,
                total_optimized_revenue=self.baseline_total_revenue,
                co2_reduction_percentage=0.0,
                revenue_retention_percentage=100.0,
                application_rate=0.0,
                efficiency_score=0.0,
                affected_trips=0
            )
        
        # Use binary search to find optimal application rate
        optimal_rate, co2_reduction_pct, revenue_retention_pct, efficiency = self._binary_search_optimal_rate(
            eligible_trips_mask=regional_route_mask,
            co2_reduction_per_trip=self.TRAIN_PRIORITY_CO2_FACTOR,
            revenue_factor_per_trip=self.TRAIN_PRIORITY_REVENUE_FACTOR,
            max_revenue_loss_pct=15.0
        )
        
        optimized_dataframe = self._create_optimized_columns(
            self.travel_dataframe,
            co2_reduction_factor=self.TRAIN_PRIORITY_CO2_FACTOR,
            revenue_factor=self.TRAIN_PRIORITY_REVENUE_FACTOR,
            row_mask=regional_route_mask,
            application_rate=optimal_rate
        )
        
        total_optimized_co2 = float(optimized_dataframe[OPTIMIZED_CO2_COLUMN].sum())
        total_optimized_revenue = float(optimized_dataframe[OPTIMIZED_REVENUE_COLUMN].sum())
        
        return OptimizationResult(
            strategy_name="EU/Asia Regional Train Priority",
            optimized_dataframe=optimized_dataframe,
            total_optimized_co2=total_optimized_co2,
            total_optimized_revenue=total_optimized_revenue,
            co2_reduction_percentage=self._calculate_reduction_percentage(
                total_optimized_co2, self.baseline_total_co2
            ),
            revenue_retention_percentage=self._calculate_retention_percentage(
                total_optimized_revenue, self.baseline_total_revenue
            ),
            application_rate=optimal_rate,
            efficiency_score=efficiency,
            affected_trips=int(qualifying_trips * optimal_rate)
        )
    
    def apply_policy_enforcement_strategy(self) -> OptimizationResult:
        """
        Simulate impact of enforcing travel policy compliance.
        
        This strategy is unique: it INCREASES revenue while reducing CO2.
        Out-of-policy trips often involve unnecessary premium expenses.
        Enforcing compliance reduces waste and increases effective revenue.
        
        Uses binary search to find optimal enforcement rate.
        
        Business Impact:
            - CO2 Reduction: ~20% on out-of-policy trips
            - Revenue Impact: ~5% INCREASE (better compliance = better margins)
            - Target: Out-of-policy trips (~18% of total)
        
        Returns:
            OptimizationResult with optimal application rate and metrics.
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
                total_optimized_revenue=self.baseline_total_revenue,
                co2_reduction_percentage=0.0,
                revenue_retention_percentage=100.0,
                application_rate=0.0,
                efficiency_score=0.0,
                affected_trips=0
            )
        
        # Identify out-of-policy trips
        out_of_policy_mask = (
            self.travel_dataframe[OUT_OF_POLICY_COLUMN] == OUT_OF_POLICY_YES_VALUE
        )
        
        out_of_policy_count = out_of_policy_mask.sum()
        out_of_policy_percentage = out_of_policy_count / len(self.travel_dataframe) * 100
        
        logger.info(
            f"Policy enforcement: {out_of_policy_count} out-of-policy trips "
            f"({out_of_policy_percentage:.1f}%)"
        )
        
        if out_of_policy_count == 0:
            return OptimizationResult(
                strategy_name="Travel Policy Enforcement",
                optimized_dataframe=self.travel_dataframe.copy(),
                total_optimized_co2=self.baseline_total_co2,
                total_optimized_revenue=self.baseline_total_revenue,
                co2_reduction_percentage=0.0,
                revenue_retention_percentage=100.0,
                application_rate=0.0,
                efficiency_score=0.0,
                affected_trips=0
            )
        
        # For policy enforcement, we WANT to maximize application rate
        # because it both reduces CO2 AND increases revenue
        # Use a simpler optimization: apply as much as possible
        optimal_rate = 1.0  # Full enforcement is optimal
        
        # Calculate metrics at full enforcement
        eligible_co2 = self.travel_dataframe.loc[out_of_policy_mask, CARBON_EMISSION_COLUMN].sum()
        eligible_revenue = self.travel_dataframe.loc[out_of_policy_mask, REVENUE_COLUMN].sum()
        
        co2_saved = eligible_co2 * (1 - self.POLICY_ENFORCEMENT_CO2_FACTOR) * optimal_rate
        revenue_gain = eligible_revenue * (self.POLICY_ENFORCEMENT_REVENUE_FACTOR - 1) * optimal_rate
        
        efficiency = self._calculate_efficiency_score(co2_saved, revenue_gain)
        
        optimized_dataframe = self._create_optimized_columns(
            self.travel_dataframe,
            co2_reduction_factor=self.POLICY_ENFORCEMENT_CO2_FACTOR,
            revenue_factor=self.POLICY_ENFORCEMENT_REVENUE_FACTOR,
            row_mask=out_of_policy_mask,
            application_rate=optimal_rate
        )
        
        total_optimized_co2 = float(optimized_dataframe[OPTIMIZED_CO2_COLUMN].sum())
        total_optimized_revenue = float(optimized_dataframe[OPTIMIZED_REVENUE_COLUMN].sum())
        
        return OptimizationResult(
            strategy_name="Travel Policy Enforcement",
            optimized_dataframe=optimized_dataframe,
            total_optimized_co2=total_optimized_co2,
            total_optimized_revenue=total_optimized_revenue,
            co2_reduction_percentage=self._calculate_reduction_percentage(
                total_optimized_co2, self.baseline_total_co2
            ),
            revenue_retention_percentage=self._calculate_retention_percentage(
                total_optimized_revenue, self.baseline_total_revenue
            ),
            application_rate=optimal_rate,
            efficiency_score=efficiency,
            affected_trips=int(out_of_policy_count * optimal_rate)
        )
    
    def run_all_optimizations(self) -> dict:
        """
        Execute all optimization strategies and compile results.
        
        Each strategy uses binary search to find its optimal application rate
        that balances CO2 reduction with revenue retention.
        
        Returns:
            Dictionary mapping strategy names to their results:
                - "class_downgrade": OptimizationResult
                - "short_haul_shift": OptimizationResult
                - "trip_bundling": BundlingResult
                - "train_priority": OptimizationResult
                - "policy_enforcement": OptimizationResult
        """
        logger.info("Running all optimization strategies with binary search...")
        
        results = {
            "class_downgrade": self.apply_class_downgrade_strategy(),
            "short_haul_shift": self.apply_short_haul_modal_shift_strategy(),
            "trip_bundling": self.analyze_trip_bundling_opportunities(),
            "train_priority": self.apply_regional_train_priority_strategy(),
            "policy_enforcement": self.apply_policy_enforcement_strategy(),
        }
        
        logger.info("All optimization strategies complete.")
        
        return results
    
    def rank_strategies(
        self,
        results: Dict[str, Union[OptimizationResult, BundlingResult]]
    ) -> List[StrategyRanking]:
        """
        Rank all strategies by their efficiency score.
        
        Efficiency = CO2 reduction per dollar of revenue impact.
        Strategies that reduce CO2 while increasing revenue rank highest.
        
        Args:
            results: Dictionary from run_all_optimizations().
        
        Returns:
            List of StrategyRanking objects sorted by efficiency (best first).
        """
        rankings = []
        
        for key, result in results.items():
            if isinstance(result, OptimizationResult):
                rankings.append({
                    'name': result.strategy_name,
                    'efficiency': result.efficiency_score,
                    'co2_reduction': result.co2_reduction_percentage,
                    'revenue_retention': result.revenue_retention_percentage,
                    'application_rate': result.application_rate
                })
            elif isinstance(result, BundlingResult):
                # Convert bundling result to comparable metrics
                co2_reduction_pct = (result.co2_savings / self.baseline_total_co2) * 100 if self.baseline_total_co2 > 0 else 0
                revenue_change_pct = (result.revenue_impact / self.baseline_total_revenue) * 100 if self.baseline_total_revenue > 0 else 0
                
                rankings.append({
                    'name': result.strategy_name,
                    'efficiency': result.efficiency_score,
                    'co2_reduction': co2_reduction_pct,
                    'revenue_retention': 100 + revenue_change_pct,  # Positive change = > 100%
                    'application_rate': result.application_rate
                })
        
        # Sort by efficiency score (highest first)
        rankings.sort(key=lambda x: x['efficiency'], reverse=True)
        
        # Create StrategyRanking objects
        return [
            StrategyRanking(
                rank=i + 1,
                strategy_name=r['name'],
                efficiency_score=r['efficiency'],
                co2_reduction_percentage=r['co2_reduction'],
                revenue_retention_percentage=r['revenue_retention'],
                application_rate=r['application_rate']
            )
            for i, r in enumerate(rankings)
        ]
    
    def find_optimal_combination(
        self,
        results: Dict[str, Union[OptimizationResult, BundlingResult]],
        max_revenue_loss_pct: float = 15.0
    ) -> CombinedOptimizationResult:
        """
        Find the optimal combination of strategies to maximize CO2 reduction
        while keeping revenue loss within acceptable bounds.
        
        Uses a greedy approach: apply strategies in order of efficiency,
        stopping when revenue loss threshold is reached.
        
        Args:
            results: Dictionary from run_all_optimizations().
            max_revenue_loss_pct: Maximum acceptable revenue loss (%).
        
        Returns:
            CombinedOptimizationResult with optimal strategy combination.
        """
        rankings = self.rank_strategies(results)
        
        # Track cumulative impact
        total_co2_reduction = 0.0
        total_revenue_retention = 100.0
        strategies_applied = []
        
        # Current totals (will be modified as strategies are applied)
        current_co2 = self.baseline_total_co2
        current_revenue = self.baseline_total_revenue
        
        for ranking in rankings:
            strategy_key = None
            for key, result in results.items():
                name = result.strategy_name
                if name == ranking.strategy_name:
                    strategy_key = key
                    break
            
            if strategy_key is None:
                continue
            
            result = results[strategy_key]
            
            # Calculate what applying this strategy would do
            if isinstance(result, OptimizationResult):
                new_revenue_retention = ranking.revenue_retention_percentage
                co2_reduction_from_this = ranking.co2_reduction_percentage
            else:  # BundlingResult
                revenue_change = result.revenue_impact
                new_revenue_retention = ((current_revenue + revenue_change) / self.baseline_total_revenue) * 100
                co2_reduction_from_this = (result.co2_savings / self.baseline_total_co2) * 100
            
            # Check if applying this strategy would exceed revenue loss threshold
            projected_revenue_loss = 100 - (total_revenue_retention * new_revenue_retention / 100)
            
            if projected_revenue_loss > max_revenue_loss_pct:
                # Try applying at a reduced rate to stay within bounds
                if isinstance(result, OptimizationResult) and result.application_rate < 1.0:
                    # Already at reduced rate, skip
                    continue
                else:
                    # Would exceed threshold, skip this strategy
                    continue
            
            # Apply this strategy
            strategies_applied.append(ranking.strategy_name)
            
            # Update cumulative metrics (simplified - assumes independent strategies)
            if isinstance(result, OptimizationResult):
                # Compound the reductions
                reduction_factor = 1 - (result.co2_reduction_percentage / 100)
                current_co2 *= reduction_factor
                
                retention_factor = result.revenue_retention_percentage / 100
                current_revenue *= retention_factor
            else:  # BundlingResult
                current_co2 -= result.co2_savings
                current_revenue += result.revenue_impact
        
        # Calculate final metrics
        final_co2_reduction = self._calculate_reduction_percentage(current_co2, self.baseline_total_co2)
        final_revenue_retention = self._calculate_retention_percentage(current_revenue, self.baseline_total_revenue)
        
        return CombinedOptimizationResult(
            strategies_applied=strategies_applied,
            total_co2_reduction_percentage=final_co2_reduction,
            total_revenue_retention_percentage=final_revenue_retention,
            final_co2=current_co2,
            final_revenue=current_revenue,
            strategy_rankings=rankings
        )
