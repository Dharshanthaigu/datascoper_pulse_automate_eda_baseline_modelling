"""
tests/test_merger.py
=====================
Tests for pulse.core.merger.merge_customers_orders
"""

import pandas as pd
import pytest
from pulse.core.loader import load_csv
from pulse.core.cleaner import clean
from pulse.core.merger import merge_customers_orders


@pytest.fixture(scope="module")
def cleaned_data():
    """Load + clean the real customers/orders CSVs once for all tests."""
    customers, _ = clean(load_csv("data/raw/customers.csv"))
    orders, _ = clean(load_csv("data/raw/orders.csv"))
    return customers, orders

def test_merge_returns_dataframe_and_audit(cleaned_data):
    customers, orders = cleaned_data
    merged, audit = merge_customers_orders(customers,orders)

    assert isinstance(merged, pd.DataFrame)
    assert isinstance(audit, dict)

def test_merge_has_expected_columns(cleaned_data):
    customers, orders = cleaned_data
    merged, audit = merge_customers_orders(customers,orders)

    # original customer columns should survive the merge
    for col in customers.columns:
        assert col in merged.columns
    
    # new aggregate columns should be added
    assert "total_amount" in merged.columns
    assert "order_count" in merged.columns

def test_no_row_explosion(cleaned_data):
    """
    Inner join is against a *pre-aggregated* orders table (one row per
    customer_id after groupby), so merged row count must equal the number
    of customers who have at least one order -- never more than that,
    and never more than len(customers).
    """
    customers, orders = cleaned_data
    merged, audit = merge_customers_orders(customers, orders)

    assert len(merged) <= len(customers)
    assert len(merged) == len(customers) - audit["customers_without_orders"]



def test_order_count_matches_raw_orders(cleaned_data):
    """Every order in the cleaned orders table should be accounted for
    in the aggregated order_count column (sum across all customers)."""
    customers, orders = cleaned_data
    merged, audit = merge_customers_orders(customers,orders)

    assert merged["order_count"].sum() == audit["total_orders_aggregated"]
    assert audit["total_orders_aggregated"] == len(orders)

def test_total_amount_is_non_negative(cleaned_data):
    """amount values are random positive floats (or filled via median
    in cleaning), so the aggregated sum per customer should never be
    negative."""
    customers, orders = cleaned_data
    merged, audit = merge_customers_orders(customers,orders)

    assert(merged["total_amount"] >= 0).all()

def test_missing_key_raises_keyerror():
    bad_customers = pd.DataFrame({"id": [1, 2]})
    bad_orders = pd.DataFrame({"customer_id": [1, 2], "amount": [10, 20], "order_id": ["O1", "O2"]})

    with pytest.raises(KeyError):
        merge_customers_orders(bad_customers, bad_orders)


