"""The first snapshot's cash flow is already part of its total value.

A snapshot's ``cash_flow`` is the external cash that landed between the
previous snapshot and this one. For the first snapshot (for example a
deposit scheduled with ``fire_on_anchor=True``) that amount is included
in the value the first period is measured from, so the first monthly and
yearly return must not subtract it again.
"""
from datetime import datetime, timezone
from unittest import TestCase

from investing_algorithm_framework.domain import PortfolioSnapshot
from investing_algorithm_framework.services.metrics import (
    get_monthly_returns,
    get_yearly_returns,
)
from investing_algorithm_framework.services.metrics.equity_curve import (
    get_twr_equity_curve,
)


def _snapshot(month, day, total_value, cash_flow=0.0):
    return PortfolioSnapshot(
        total_value=total_value,
        cash_flow=cash_flow,
        created_at=datetime(2023, month, day, tzinfo=timezone.utc),
    )


class TestFirstSnapshotCashFlow(TestCase):

    def setUp(self):
        # 500 is deposited before the first snapshot, then the portfolio
        # gains 10% in January without any further cash flow.
        self.snapshots = [
            _snapshot(1, 1, 1500, cash_flow=500),
            _snapshot(1, 31, 1650),
        ]

    def test_monthly_return_ignores_first_snapshot_cash_flow(self):
        result = get_monthly_returns(self.snapshots)

        self.assertEqual(len(result), 1)
        self.assertAlmostEqual(result[0][0], 0.10)

    def test_yearly_return_ignores_first_snapshot_cash_flow(self):
        result = get_yearly_returns(self.snapshots)

        self.assertEqual(len(result), 1)
        self.assertAlmostEqual(result[0][0], 0.10)

    def test_first_period_matches_twr_equity_curve(self):
        growth = get_twr_equity_curve(self.snapshots)[-1][0]

        self.assertAlmostEqual(
            get_monthly_returns(self.snapshots)[0][0], growth - 1
        )
        self.assertAlmostEqual(
            get_yearly_returns(self.snapshots)[0][0], growth - 1
        )

    def test_later_cash_flow_in_first_month_is_still_subtracted(self):
        snapshots = [
            _snapshot(1, 1, 1500, cash_flow=500),
            _snapshot(1, 15, 1700, cash_flow=200),
            _snapshot(1, 31, 1870),
            _snapshot(2, 28, 2057),
        ]

        monthly = get_monthly_returns(snapshots)

        # January: (1870 - 200) / 1500 - 1; February: 2057 / 1870 - 1
        self.assertEqual(len(monthly), 2)
        self.assertAlmostEqual(monthly[0][0], 1670 / 1500 - 1)
        self.assertAlmostEqual(monthly[1][0], 0.10)
