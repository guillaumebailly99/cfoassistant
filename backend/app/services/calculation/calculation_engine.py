import logging
import re
from datetime import date
from typing import Dict, List, Optional

from simpleeval import SimpleEval

from app.models.aggregate import (
    AccountBreakdownItem,
    AccountVarianceItem,
    AggregateBreakdown,
    AggregateComparison,
    AggregateDefinition,
    AggregateResult,
)
from app.repositories.operation_repository import OperationRepository
from app.services.calculation.aggregate_loader import load_aggregates
from app.services.calculation.period_parser import PeriodParser

logger = logging.getLogger(__name__)

class CalculationEngine:
    """Engine for calculating financial aggregates."""

    def __init__(self, operation_repo: OperationRepository) -> None:
        """Initialize the calculation engine.

        Args:
            operation_repo: Repository for accessing operation data.
        """
        self.repo = operation_repo
        self.parser = PeriodParser(operation_repo)

    def calculate_all_aggregates(
        self,
        period_query: str,
        config_name: str = "default"
    ) -> List[AggregateResult]:
        """Calculate all aggregates for a given period.

        Args:
            period_query: Natural language period (e.g., "Q3 2025", "January").
            config_name: Name of the aggregate configuration to use.

        Returns:
            List of AggregateResult objects.
        """
        # 1. Parse period
        period_range = self.parser.parse(period_query)

        # 2. Load aggregates
        aggregates = load_aggregates(config_name)

        # 3. Resolve calculation order (topological sort)
        ordered_aggregates = self._resolve_calculation_order(aggregates)

        # 4. Calculate each aggregate
        results: Dict[str, AggregateResult] = {}

        for agg in ordered_aggregates:
            if agg.formula == "SUM":
                val, count, files = self.repo.get_aggregate_sum(
                    agg.accounts,
                    period_range.start_date,
                    period_range.end_date
                )
                # Apply sign (e.g., -1 for expenses if we want them as positive values)
                # Formula is (credit - debit) * sign
                val = val * agg.sign

                results[agg.code] = AggregateResult(
                    code=agg.code,
                    name=agg.name,
                    value=val,
                    period=period_query,
                    start_date=period_range.start_date,
                    end_date=period_range.end_date,
                    accounts_matched=count,
                    source_files=files
                )
            elif agg.formula == "CALC":
                val = self._evaluate_calc(agg.expression, results)
                # Apply sign
                val = val * agg.sign

                # CALC aggregates don't directly match accounts/files
                results[agg.code] = AggregateResult(
                    code=agg.code,
                    name=agg.name,
                    value=val,
                    period=period_query,
                    start_date=period_range.start_date,
                    end_date=period_range.end_date
                )

        # Return results in the order they were defined in the config
        # (original order, not calculation order)
        final_results = []
        agg_codes = [agg.code for agg in aggregates]
        for code in agg_codes:
            if code in results:
                final_results.append(results[code])

        return final_results

    def calculate_aggregate(
        self,
        code: str,
        period_query: str,
        config_name: str = "default"
    ) -> Optional[AggregateResult]:
        """Calculate a specific aggregate for a given period.

        Args:
            code: The aggregate code.
            period_query: Natural language period.
            config_name: Aggregate configuration name.

        Returns:
            AggregateResult or None if not found.
        """
        # For simplicity and to handle dependencies correctly, we calculate all
        # but only return the requested one.
        results = self.calculate_all_aggregates(period_query, config_name)
        for res in results:
            if res.code == code:
                return res
        return None

    def get_aggregate_breakdown(
        self,
        code: str,
        period_query: str,
        config_name: str = "default"
    ) -> Optional[AggregateBreakdown]:
        """Get breakdown by account for a specific aggregate.

        Args:
            code: The aggregate code.
            period_query: Natural language period.
            config_name: Aggregate configuration name.

        Returns:
            AggregateBreakdown or None if not found.
        """
        # 1. Parse period
        period_range = self.parser.parse(period_query)

        # 2. Load aggregates and find the target
        aggregates = load_aggregates(config_name)
        target_agg = next((agg for agg in aggregates if agg.code == code), None)

        if not target_agg:
            return None

        if target_agg.formula == "SUM":
            # 3. Get breakdown from repo
            breakdown_data = self.repo.get_aggregate_breakdown(
                target_agg.accounts,
                period_range.start_date,
                period_range.end_date
            )

            items = []
            total_value = 0.0
            # First pass to calculate total
            temp_items = []
            for acc_num, acc_label, val, count in breakdown_data:
                val_float = float(val)
                val_signed = val_float * target_agg.sign
                total_value += val_signed
                temp_items.append((acc_num, acc_label, val_signed, count))

            # Second pass to calculate percentages
            for acc_num, acc_label, val_signed, count in temp_items:
                percentage = (val_signed / total_value * 100) if total_value != 0 else 0
                items.append(AccountBreakdownItem(
                    account_number=acc_num,
                    account_label=acc_label,
                    value=val_signed,
                    percentage=percentage,
                    match_count=count
                ))
        else:
            # Breakdown for CALC aggregates: recursively sum contributions of dependencies
            # 1. Find dependencies in expression
            found_codes = re.findall(r"\b[A-Z][A-Z0-9_]*\b", target_agg.expression)

            all_contributions: Dict[str, AccountBreakdownItem] = {}

            for dep_code in found_codes:
                # We only break down codes that are defined in the same config
                if not any(agg.code == dep_code for agg in aggregates):
                    continue

                dep_breakdown = self.get_aggregate_breakdown(
                    dep_code, period_query, config_name
                )
                if not dep_breakdown:
                    continue

                for item in dep_breakdown.contributions:
                    if item.account_number in all_contributions:
                        existing = all_contributions[item.account_number]
                        existing.value += item.value
                    else:
                        all_contributions[item.account_number] = item.model_copy()

            # The total value should match the calculated one
            res = self.calculate_aggregate(code, period_query, config_name)
            total_value = res.value if res else 0.0

            # Recalculate percentages and prepare items list
            items = list(all_contributions.values())
            for item in items:
                item.percentage = (item.value / total_value * 100) if total_value != 0 else 0

            # Sort by value (absolute)
            items.sort(key=lambda x: abs(x.value), reverse=True)

        return AggregateBreakdown(
            code=target_agg.code,
            name=target_agg.name,
            total_value=total_value,
            period=period_query,
            start_date=period_range.start_date,
            end_date=period_range.end_date,
            contributions=items,
            calculated_at=date.today()
        )

    def compare_aggregate(
        self,
        code: str,
        period1_query: str,
        period2_query: str,
        config_name: str = "default"
    ) -> Optional[AggregateComparison]:
        """Compare an aggregate across two periods.

        Args:
            code: The aggregate code.
            period1_query: First period (base).
            period2_query: Second period (comparison).
            config_name: Aggregate configuration name.

        Returns:
            AggregateComparison or None if not found.
        """
        # 1. Get breakdown for both periods
        # breakdown1 is base, breakdown2 is current
        breakdown1 = self.get_aggregate_breakdown(code, period1_query, config_name)
        breakdown2 = self.get_aggregate_breakdown(code, period2_query, config_name)

        if not breakdown1 or not breakdown2:
            return None

        # 2. Calculate variances
        p1_val = breakdown1.total_value
        p2_val = breakdown2.total_value
        abs_change = p2_val - p1_val

        pct_change = None
        if p1_val != 0:
            pct_change = (abs_change / abs(p1_val)) * 100

        # 3. Account-level variance analysis
        items1 = {item.account_number: item for item in breakdown1.contributions}
        items2 = {item.account_number: item for item in breakdown2.contributions}

        all_accounts = set(items1.keys()) | set(items2.keys())
        variance_items: List[AccountVarianceItem] = []

        for acc_num in all_accounts:
            item1 = items1.get(acc_num)
            item2 = items2.get(acc_num)

            v1 = item1.value if item1 else 0.0
            v2 = item2.value if item2 else 0.0
            label = (
                (item1.account_label if item1 else None) or
                (item2.account_label if item2 else None)
            )

            diff = v2 - v1
            if diff != 0:
                variance_items.append(AccountVarianceItem(
                    account_number=acc_num,
                    account_label=label,
                    period1_value=v1,
                    period2_value=v2,
                    absolute_change=diff
                ))

        # 4. Sort by absolute variance and pick top 5
        variance_items.sort(key=lambda x: abs(x.absolute_change), reverse=True)
        top_drivers = variance_items[:5]

        return AggregateComparison(
            code=code,
            name=breakdown1.name,
            period1_value=p1_val,
            period2_value=p2_val,
            absolute_change=abs_change,
            percent_change=pct_change,
            period1=period1_query,
            period2=period2_query,
            top_drivers=top_drivers
        )

    def _resolve_calculation_order(
        self,
        aggregates: List[AggregateDefinition]
    ) -> List[AggregateDefinition]:
        """Order aggregates based on their dependencies (topological sort)."""
        adj: Dict[str, List[str]] = {}
        agg_map: Dict[str, AggregateDefinition] = {agg.code: agg for agg in aggregates}

        for agg in aggregates:
            deps = []
            if agg.formula == "CALC" and agg.expression:
                # Extract potential aggregate codes from expression
                # (Uppercase alphanumeric strings starting with a letter)
                found_codes = re.findall(r'\b[A-Z][A-Z0-9_]*\b', agg.expression)
                for code in found_codes:
                    if code in agg_map:
                        deps.append(code)
            adj[agg.code] = deps

        visited = set()
        stack = []

        def visit(u: str):
            if u in visited:
                return
            visited.add(u)
            for v in adj.get(u, []):
                visit(v)
            stack.append(agg_map[u])

        for code in agg_map:
            visit(code)

        return stack

    def _evaluate_calc(self, expression: str, results: Dict[str, AggregateResult]) -> float:
        """Evaluate a CALC expression using already calculated results."""
        # Map aggregate codes to their calculated values
        names = {code: res.value for code, res in results.items()}

        # SimpleEval is safe as it doesn't allow arbitrary code execution
        s = SimpleEval(names=names)
        try:
            result = s.eval(expression)
            if result is None:
                logger.warning(f"Expression '{expression}' evaluated to None")
                return 0.0
            return float(result)
        except Exception as e:
            logger.error(f"Error evaluating expression '{expression}': {e}", exc_info=True)
            return 0.0

