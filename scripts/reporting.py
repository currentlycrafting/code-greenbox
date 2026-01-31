"""
Reporting Module for Corporate Travel Emissions Optimizer.

This module handles all output formatting and report generation. It converts
optimization results into human-readable reports suitable for executive
presentations and stakeholder communication.

Responsibilities:
    - Format baseline metrics for display
    - Generate strategy comparison reports with rankings
    - Show optimal combination of strategies
    - Create summary dashboards
    - Export results to various formats
"""

import logging
from typing import Dict, List, Optional, Union

from config import (
    CURRENCY_SYMBOL,
    CO2_UNIT,
    DECIMAL_PLACES_PERCENTAGE,
)
from travel_optimizer import (
    TravelOptimizer,
    OptimizationResult,
    BundlingResult,
    StrategyRanking,
    CombinedOptimizationResult,
)

# Configure logging for this module
logger = logging.getLogger(__name__)


class ReportGenerationError(Exception):
    """
    Custom exception raised when report generation fails.
    
    This exception provides context about what went wrong during
    report formatting or output operations.
    """
    pass


def format_number_with_commas(value: float, decimal_places: int = 0) -> str:
    """
    Format a number with thousand separators for readability.
    
    Large numbers like CO2 totals and costs are much easier to read when
    formatted with commas separating thousands.
    
    Args:
        value: Numeric value to format.
        decimal_places: Number of decimal places to include. Defaults to 0.
    
    Returns:
        Formatted string with thousand separators.
    
    Example:
        >>> format_number_with_commas(112525859)
        '112,525,859'
        >>> format_number_with_commas(1302.456, 2)
        '1,302.46'
    """
    if decimal_places == 0:
        return f"{value:,.0f}"
    else:
        return f"{value:,.{decimal_places}f}"


def format_currency(value: float, symbol: str = CURRENCY_SYMBOL) -> str:
    """
    Format a monetary value with currency symbol and thousand separators.
    
    Args:
        value: Monetary amount to format.
        symbol: Currency symbol to prepend. Defaults to "$".
    
    Returns:
        Formatted currency string (e.g., "$187,000,000").
    
    Example:
        >>> format_currency(187000000)
        '$187,000,000'
    """
    return f"{symbol}{format_number_with_commas(value)}"


def format_co2(value: float, unit: str = CO2_UNIT) -> str:
    """
    Format a CO2 emissions value with unit label.
    
    Args:
        value: CO2 amount in kilograms.
        unit: Unit label to append. Defaults to "kg".
    
    Returns:
        Formatted CO2 string (e.g., "112,525,859 kg").
    
    Example:
        >>> format_co2(112525859)
        '112,525,859 kg'
    """
    return f"{format_number_with_commas(value)} {unit}"


def format_percentage(
    value: float,
    decimal_places: int = DECIMAL_PLACES_PERCENTAGE
) -> str:
    """
    Format a percentage value with specified precision.
    
    Args:
        value: Percentage as a number (e.g., 12.5 for 12.5%).
        decimal_places: Number of decimal places. Defaults to 2.
    
    Returns:
        Formatted percentage string (e.g., "12.50%").
    
    Example:
        >>> format_percentage(12.5)
        '12.50%'
    """
    return f"{value:.{decimal_places}f}%"


def print_section_header(title: str, width: int = 50) -> None:
    """
    Print a formatted section header for visual separation in reports.
    
    Args:
        title: Header text to display.
        width: Total width of the header line. Defaults to 50.
    
    Example:
        >>> print_section_header("BASELINE METRICS")
        ============== BASELINE METRICS ==============
    """
    padding = (width - len(title) - 2) // 2
    header_line = "=" * padding + f" {title} " + "=" * padding
    print(f"\n{header_line}")


def print_baseline_report(optimizer: TravelOptimizer) -> None:
    """
    Print the baseline metrics before any optimizations are applied.
    
    This report establishes the current state of corporate travel,
    serving as the reference point for all optimization comparisons.
    
    Args:
        optimizer: Initialized TravelOptimizer with baseline calculations.
    
    Output Includes:
        - Total CO2 emissions in kg
        - Total revenue in dollars
        - Trip count (if available)
    
    Example:
        >>> print_baseline_report(optimizer)
        =============== BASELINE METRICS ===============
        Total CO2 Emissions: 112,525,859 kg
        Total Revenue:       $187,000,000
        Total Trips:         87,053
    """
    print_section_header("BASELINE METRICS")
    
    print(f"Total CO2 Emissions: {format_co2(optimizer.baseline_total_co2)}")
    print(f"Total Revenue:       {format_currency(optimizer.baseline_total_revenue)}")
    print(f"Total Trips:         {format_number_with_commas(len(optimizer.travel_dataframe))}")


def print_optimization_result(
    result: OptimizationResult,
    baseline_co2: float,
    baseline_revenue: float
) -> None:
    """
    Print formatted results for a single optimization strategy.
    
    This function creates a consistent output format for all optimization
    strategies, showing both absolute values and percentage improvements.
    
    Args:
        result: OptimizationResult from running a strategy.
        baseline_co2: Original CO2 total for comparison.
        baseline_revenue: Original revenue total for comparison.
    
    Output Includes:
        - Strategy name as header
        - Application rate (from binary search optimization)
        - Optimized CO2 with reduction percentage
        - Revenue retained with retention percentage
        - Efficiency score (CO2 reduction per dollar of revenue impact)
        - Number of affected trips
    """
    print_section_header(result.strategy_name)
    
    print(f"Application Rate:    {format_percentage(result.application_rate * 100)}")
    print(f"Affected Trips:      {format_number_with_commas(result.affected_trips)}")
    print(f"Optimized CO2:       {format_co2(result.total_optimized_co2)}")
    print(f"CO2 Reduction:       {format_percentage(result.co2_reduction_percentage)}")
    print(f"Optimized Revenue:   {format_currency(result.total_optimized_revenue)}")
    print(f"Revenue Retained:    {format_percentage(result.revenue_retention_percentage)}")
    print(f"Efficiency Score:    {result.efficiency_score:,.2f} (kg CO2 / $ impact)")


def print_bundling_result(result: BundlingResult) -> None:
    """
    Print formatted results for the trip bundling analysis.
    
    Trip bundling results show potential savings from combining trips.
    
    Args:
        result: BundlingResult from trip bundling analysis.
    
    Output Includes:
        - Application rate (from binary search optimization)
        - Potential CO2 savings in kg
        - Revenue impact (positive = increase)
        - Number of bundleable trip pairs identified
        - Efficiency score
    """
    print_section_header(result.strategy_name)
    
    print(f"Application Rate:         {format_percentage(result.application_rate * 100)}")
    print(f"Bundleable Trip Pairs:    {format_number_with_commas(result.bundleable_trip_pairs)}")
    print(f"CO2 Savings:              {format_co2(result.co2_savings)}")
    
    # Format revenue impact with + sign if positive
    if result.revenue_impact >= 0:
        print(f"Revenue Impact:           +{format_currency(result.revenue_impact)}")
    else:
        print(f"Revenue Impact:           -{format_currency(abs(result.revenue_impact))}")
    
    print(f"Efficiency Score:         {result.efficiency_score:,.2f} (kg CO2 / $ impact)")


def print_strategy_rankings(rankings: List[StrategyRanking]) -> None:
    """
    Print the efficiency rankings of all strategies.
    
    Strategies are ranked by their efficiency score (CO2 reduction per
    dollar of revenue impact). Higher efficiency means better trade-off.
    
    Args:
        rankings: List of StrategyRanking objects from optimizer.rank_strategies().
    """
    print_section_header("STRATEGY RANKINGS (by Efficiency)")
    
    print("\nRank | Strategy                              | Efficiency | CO2 Red. | Rev. Ret. | App. Rate")
    print("-" * 100)
    
    for r in rankings:
        name = r.strategy_name[:37].ljust(37)
        efficiency = f"{r.efficiency_score:>10,.1f}"
        co2_red = format_percentage(r.co2_reduction_percentage).rjust(8)
        rev_ret = format_percentage(r.revenue_retention_percentage).rjust(9)
        app_rate = format_percentage(r.application_rate * 100).rjust(9)
        
        print(f"{r.rank:>4} | {name} | {efficiency} | {co2_red} | {rev_ret} | {app_rate}")


def print_optimal_combination(combination: CombinedOptimizationResult, optimizer: TravelOptimizer) -> None:
    """
    Print the optimal combination of strategies.
    
    Shows which strategies to apply together to maximize CO2 reduction
    while keeping revenue loss within acceptable bounds.
    
    Args:
        combination: CombinedOptimizationResult from optimizer.find_optimal_combination().
        optimizer: TravelOptimizer for baseline reference.
    """
    print_section_header("OPTIMAL STRATEGY COMBINATION")
    
    print("\nStrategies to Apply (in order of efficiency):")
    for i, strategy in enumerate(combination.strategies_applied, 1):
        print(f"  {i}. {strategy}")
    
    print(f"\n{'='*50}")
    print("COMBINED IMPACT:")
    print(f"  Total CO2 Reduction:    {format_percentage(combination.total_co2_reduction_percentage)}")
    print(f"  Revenue Retained:       {format_percentage(combination.total_revenue_retention_percentage)}")
    print(f"  Final CO2:              {format_co2(combination.final_co2)}")
    print(f"  Final Revenue:          {format_currency(combination.final_revenue)}")
    
    # Show the improvement
    co2_saved = optimizer.baseline_total_co2 - combination.final_co2
    revenue_change = combination.final_revenue - optimizer.baseline_total_revenue
    
    print(f"\n  CO2 Saved:              {format_co2(co2_saved)}")
    if revenue_change >= 0:
        print(f"  Revenue Change:         +{format_currency(revenue_change)}")
    else:
        print(f"  Revenue Change:         -{format_currency(abs(revenue_change))}")


def print_full_optimization_report(
    optimizer: TravelOptimizer,
    results: Dict[str, Union[OptimizationResult, BundlingResult]]
) -> None:
    """
    Print a comprehensive report of all optimization strategies.
    
    This function generates a complete executive summary showing:
        1. Baseline metrics
        2. Individual strategy results with optimal application rates
        3. Strategy rankings by efficiency
        4. Optimal combination recommendation
    
    Args:
        optimizer: Initialized TravelOptimizer for baseline values.
        results: Dictionary of results from optimizer.run_all_optimizations().
    """
    # Print baseline for reference
    print_baseline_report(optimizer)
    
    # Print each strategy result
    for strategy_key, result in results.items():
        if isinstance(result, BundlingResult):
            print_bundling_result(result)
        elif isinstance(result, OptimizationResult):
            print_optimization_result(
                result,
                optimizer.baseline_total_co2,
                optimizer.baseline_total_revenue
            )
        else:
            logger.warning(
                f"Unknown result type for strategy '{strategy_key}': {type(result)}"
            )
    
    # Rank strategies and show rankings
    rankings = optimizer.rank_strategies(results)
    print_strategy_rankings(rankings)
    
    # Find and show optimal combination
    optimal_combination = optimizer.find_optimal_combination(results)
    print_optimal_combination(optimal_combination, optimizer)
    
    # Print completion footer
    print_section_header("OPTIMIZATION COMPLETE")


def generate_summary_table(
    optimizer: TravelOptimizer,
    results: Dict[str, Union[OptimizationResult, BundlingResult]]
) -> str:
    """
    Generate a text-based summary table comparing all strategies.
    
    This function creates a compact tabular view of all optimization
    results, useful for quick comparisons and presentations.
    
    Args:
        optimizer: Initialized TravelOptimizer for baseline values.
        results: Dictionary of results from optimizer.run_all_optimizations().
    
    Returns:
        Multi-line string containing the formatted summary table.
    """
    lines = []
    
    # Table header - showing CO2 reduction, revenue retention, and efficiency
    lines.append("| Strategy                    | CO2 Reduction | Rev. Retained | Efficiency | App. Rate |")
    lines.append("|-----------------------------|---------------|---------------|------------|-----------|")
    
    # Table rows for each strategy
    for strategy_key, result in results.items():
        if isinstance(result, OptimizationResult):
            strategy_name = result.strategy_name[:27].ljust(27)
            co2_reduction = format_percentage(result.co2_reduction_percentage).rjust(13)
            rev_retained = format_percentage(result.revenue_retention_percentage).rjust(13)
            efficiency = f"{result.efficiency_score:>10,.1f}"
            app_rate = format_percentage(result.application_rate * 100).rjust(9)
            lines.append(f"| {strategy_name} | {co2_reduction} | {rev_retained} | {efficiency} | {app_rate} |")
        elif isinstance(result, BundlingResult):
            strategy_name = result.strategy_name[:27].ljust(27)
            # Calculate bundling percentages relative to baseline
            if optimizer.baseline_total_co2 > 0:
                co2_pct = (result.co2_savings / optimizer.baseline_total_co2) * 100
            else:
                co2_pct = 0.0
            if optimizer.baseline_total_revenue > 0:
                rev_change_pct = (result.revenue_impact / optimizer.baseline_total_revenue) * 100
            else:
                rev_change_pct = 0.0
            
            co2_reduction = format_percentage(co2_pct).rjust(13)
            rev_retained = format_percentage(100 + rev_change_pct).rjust(13)
            efficiency = f"{result.efficiency_score:>10,.1f}"
            app_rate = format_percentage(result.application_rate * 100).rjust(9)
            lines.append(f"| {strategy_name} | {co2_reduction} | {rev_retained} | {efficiency} | {app_rate} |")
    
    return "\n".join(lines)


def export_results_to_dict(
    optimizer: TravelOptimizer,
    results: Dict[str, Union[OptimizationResult, BundlingResult]]
) -> dict:
    """
    Convert optimization results to a serializable dictionary.
    
    This function transforms results into a format suitable for JSON
    export, database storage, or API responses.
    
    Args:
        optimizer: Initialized TravelOptimizer for baseline values.
        results: Dictionary of results from optimizer.run_all_optimizations().
    
    Returns:
        Dictionary with baseline metrics, strategy results, rankings,
        and optimal combination, all values converted to simple Python types.
    """
    # Get rankings and optimal combination
    rankings = optimizer.rank_strategies(results)
    optimal_combo = optimizer.find_optimal_combination(results)
    
    export_dict = {
        "baseline": {
            "total_co2_kg": optimizer.baseline_total_co2,
            "total_revenue_usd": optimizer.baseline_total_revenue,
            "total_trips": len(optimizer.travel_dataframe),
        },
        "strategies": {},
        "rankings": [],
        "optimal_combination": {
            "strategies_applied": optimal_combo.strategies_applied,
            "total_co2_reduction_percentage": optimal_combo.total_co2_reduction_percentage,
            "total_revenue_retention_percentage": optimal_combo.total_revenue_retention_percentage,
            "final_co2_kg": optimal_combo.final_co2,
            "final_revenue_usd": optimal_combo.final_revenue,
        }
    }
    
    for strategy_key, result in results.items():
        if isinstance(result, OptimizationResult):
            export_dict["strategies"][strategy_key] = {
                "strategy_name": result.strategy_name,
                "total_optimized_co2_kg": result.total_optimized_co2,
                "total_optimized_revenue_usd": result.total_optimized_revenue,
                "co2_reduction_percentage": result.co2_reduction_percentage,
                "revenue_retention_percentage": result.revenue_retention_percentage,
                "application_rate": result.application_rate,
                "efficiency_score": result.efficiency_score,
                "affected_trips": result.affected_trips,
            }
        elif isinstance(result, BundlingResult):
            export_dict["strategies"][strategy_key] = {
                "strategy_name": result.strategy_name,
                "co2_savings_kg": result.co2_savings,
                "revenue_impact_usd": result.revenue_impact,
                "bundleable_trip_pairs": result.bundleable_trip_pairs,
                "application_rate": result.application_rate,
                "efficiency_score": result.efficiency_score,
            }
    
    # Add rankings
    for r in rankings:
        export_dict["rankings"].append({
            "rank": r.rank,
            "strategy_name": r.strategy_name,
            "efficiency_score": r.efficiency_score,
            "co2_reduction_percentage": r.co2_reduction_percentage,
            "revenue_retention_percentage": r.revenue_retention_percentage,
            "application_rate": r.application_rate,
        })
    
    return export_dict
