"""
Reporting Module for Corporate Travel Emissions Optimizer.

This module handles all output formatting and report generation. It converts
optimization results into human-readable reports suitable for executive
presentations and stakeholder communication.

Responsibilities:
    - Format baseline metrics for display
    - Generate strategy comparison reports
    - Create summary dashboards
    - Export results to various formats
"""

import logging
from typing import Dict, Optional, Union

from config import (
    CURRENCY_SYMBOL,
    CO2_UNIT,
    DECIMAL_PLACES_PERCENTAGE,
)
from travel_optimizer import (
    TravelOptimizer,
    OptimizationResult,
    BundlingResult,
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
        - Total travel costs in dollars
        - Trip count (if available)
    
    Example:
        >>> print_baseline_report(optimizer)
        =============== BASELINE METRICS ===============
        Total CO2 Emissions: 112,525,859 kg
        Total Travel Costs:  $187,000,000
        Total Trips:         87,053
    """
    print_section_header("BASELINE METRICS")
    
    print(f"Total CO2 Emissions: {format_co2(optimizer.baseline_total_co2)}")
    print(f"Total Travel Costs:  {format_currency(optimizer.baseline_total_cost)}")
    print(f"Total Trips:         {format_number_with_commas(len(optimizer.travel_dataframe))}")


def print_optimization_result(
    result: OptimizationResult,
    baseline_co2: float,
    baseline_cost: float
) -> None:
    """
    Print formatted results for a single optimization strategy.
    
    This function creates a consistent output format for all optimization
    strategies, showing both absolute values and percentage improvements.
    
    Args:
        result: OptimizationResult from running a strategy.
        baseline_co2: Original CO2 total for comparison.
        baseline_cost: Original cost total for comparison.
    
    Output Includes:
        - Strategy name as header
        - Optimized CO2 with reduction percentage
        - Optimized cost with savings percentage
    
    Example:
        >>> print_optimization_result(class_downgrade_result, base_co2, base_cost)
        ======== Class Downgrade (Business/First → Economy) ========
        Optimized CO2:   99,023,156 kg
        CO2 Reduction:   12.00%
        Optimized Cost:  $153,340,000
        Cost Savings:    18.00%
    """
    print_section_header(result.strategy_name)
    
    print(f"Optimized CO2:   {format_co2(result.total_optimized_co2)}")
    print(f"CO2 Reduction:   {format_percentage(result.co2_reduction_percentage)}")
    print(f"Optimized Cost:  {format_currency(result.total_optimized_cost)}")
    print(f"Cost Savings:    {format_percentage(result.cost_savings_percentage)}")


def print_bundling_result(result: BundlingResult) -> None:
    """
    Print formatted results for the trip bundling analysis.
    
    Trip bundling results are different from other strategies because they
    show potential savings rather than optimized totals.
    
    Args:
        result: BundlingResult from trip bundling analysis.
    
    Output Includes:
        - Potential CO2 savings in kg
        - Potential cost savings in dollars
        - Number of bundleable trip pairs identified
    
    Example:
        >>> print_bundling_result(bundling_result)
        ================ Trip Bundling ================
        Potential CO2 Savings:    1,500,000 kg
        Potential Cost Savings:   $2,400,000
        Bundleable Trip Pairs:    3,245
    """
    print_section_header(result.strategy_name)
    
    print(f"Potential CO2 Savings:    {format_co2(result.co2_savings)}")
    print(f"Potential Cost Savings:   {format_currency(result.cost_savings)}")
    print(f"Bundleable Trip Pairs:    {format_number_with_commas(result.bundleable_trip_pairs)}")


def print_full_optimization_report(
    optimizer: TravelOptimizer,
    results: Dict[str, Union[OptimizationResult, BundlingResult]]
) -> None:
    """
    Print a comprehensive report of all optimization strategies.
    
    This function generates a complete executive summary showing baseline
    metrics followed by results from each optimization strategy.
    
    Args:
        optimizer: Initialized TravelOptimizer for baseline values.
        results: Dictionary of results from optimizer.run_all_optimizations().
    
    Output Sections:
        1. Baseline metrics (current state)
        2. Class downgrade strategy results
        3. Short-haul modal shift results
        4. Trip bundling opportunities
        5. Regional train priority results
        6. Policy enforcement results
        7. Simulation complete footer
    
    Example:
        >>> results = optimizer.run_all_optimizations()
        >>> print_full_optimization_report(optimizer, results)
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
                optimizer.baseline_total_cost
            )
        else:
            logger.warning(
                f"Unknown result type for strategy '{strategy_key}': {type(result)}"
            )
    
    # Print completion footer
    print_section_header("SIMULATION COMPLETE")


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
    
    Example:
        >>> table = generate_summary_table(optimizer, results)
        >>> print(table)
        | Strategy              | CO2 Reduction | Cost Savings |
        |-----------------------|---------------|--------------|
        | Class Downgrade       | 12.00%        | 18.00%       |
        | Short-Haul Shift      | 8.50%         | 5.20%        |
        | ...                   | ...           | ...          |
    """
    lines = []
    
    # Table header
    lines.append("| Strategy                    | CO2 Reduction | Cost Savings |")
    lines.append("|-----------------------------|---------------|--------------|")
    
    # Table rows for each strategy
    for strategy_key, result in results.items():
        if isinstance(result, OptimizationResult):
            strategy_name = result.strategy_name[:27].ljust(27)
            co2_reduction = format_percentage(result.co2_reduction_percentage).rjust(13)
            cost_savings = format_percentage(result.cost_savings_percentage).rjust(12)
            lines.append(f"| {strategy_name} | {co2_reduction} | {cost_savings} |")
        elif isinstance(result, BundlingResult):
            strategy_name = result.strategy_name[:27].ljust(27)
            # Calculate bundling percentages relative to baseline
            if optimizer.baseline_total_co2 > 0:
                co2_pct = (result.co2_savings / optimizer.baseline_total_co2) * 100
            else:
                co2_pct = 0.0
            if optimizer.baseline_total_cost > 0:
                cost_pct = (result.cost_savings / optimizer.baseline_total_cost) * 100
            else:
                cost_pct = 0.0
            
            co2_reduction = format_percentage(co2_pct).rjust(13)
            cost_savings = format_percentage(cost_pct).rjust(12)
            lines.append(f"| {strategy_name} | {co2_reduction} | {cost_savings} |")
    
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
        Dictionary with baseline metrics and strategy results, all values
        converted to simple Python types (no pandas objects).
    
    Example:
        >>> export_data = export_results_to_dict(optimizer, results)
        >>> import json
        >>> json.dumps(export_data)  # Safe for JSON serialization
    """
    export_dict = {
        "baseline": {
            "total_co2_kg": optimizer.baseline_total_co2,
            "total_cost_usd": optimizer.baseline_total_cost,
            "total_trips": len(optimizer.travel_dataframe),
        },
        "strategies": {}
    }
    
    for strategy_key, result in results.items():
        if isinstance(result, OptimizationResult):
            export_dict["strategies"][strategy_key] = {
                "strategy_name": result.strategy_name,
                "total_optimized_co2_kg": result.total_optimized_co2,
                "total_optimized_cost_usd": result.total_optimized_cost,
                "co2_reduction_percentage": result.co2_reduction_percentage,
                "cost_savings_percentage": result.cost_savings_percentage,
            }
        elif isinstance(result, BundlingResult):
            export_dict["strategies"][strategy_key] = {
                "strategy_name": result.strategy_name,
                "co2_savings_kg": result.co2_savings,
                "cost_savings_usd": result.cost_savings,
                "bundleable_trip_pairs": result.bundleable_trip_pairs,
            }
    
    return export_dict
