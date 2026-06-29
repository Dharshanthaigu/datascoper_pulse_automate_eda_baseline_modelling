"""
pulse.core.merger
==================
Merges customers and orders on customer_id, aggregates order
behavior per customer via groupby, and returns both the merged
dataframe and an audit report of what happened during the merge.
"""
import pandas as pd
from typing import Dict, Any, Tuple
from pulse.utils.logger import get_logger

logger = get_logger(__name__)


def merge_customers_orders(
    customers: pd.DataFrame,
    orders: pd.DataFrame,
    key: str = "customer_id",
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Merge cleaned customers + orders, aggregate order stats per
    customer, and return (merged_df, audit_report).

    Steps:
      1. Record pre-merge shapes
      2. groupby(customer_id) on orders -> total_amount, order_count
      3. Inner join that aggregate onto customers via customer_id
      4. Record post-merge shape + any customers with zero orders
         (would be dropped by an inner join, so we report that count
         explicitly rather than silently lose them)
    """
    audit: Dict[str, Any] = {
        "customers_shape": customers.shape,
        "orders_shape": orders.shape,
        "join_key": key,
        "join_type": "inner",
        "customers_without_orders": 0,
        "merged_shape": None,
        "total_orders_aggregated": 0,
    }

    if key not in customers.columns:
        raise KeyError(f"'{key}' not found in customers columns: {list(customers.columns)}")
    if key not in orders.columns:
        raise KeyError(f"'{key}' not found in orders columns: {list(orders.columns)}")

    # Step 1 — aggregate orders per customer
    agg = (
        orders.groupby(key)
        .agg(
            total_amount=("amount", "sum"),
            order_count=("order_id", "count"),
        )
        .reset_index()
    )
    audit["total_orders_aggregated"] = int(agg["order_count"].sum())
    logger.info(f"Aggregated orders for {len(agg)} unique customers")

    # Step 2 — how many customers have no orders at all (would be
    # dropped by the inner join below; we count them before that happens)
    customer_ids = set(customers[key])
    ordered_ids = set(agg[key])
    no_orders = customer_ids - ordered_ids
    audit["customers_without_orders"] = len(no_orders)
    if no_orders:
        logger.info(f"{len(no_orders)} customers have zero orders (will be dropped by inner join)")

    # Step 3 — inner join customers + aggregated order stats
    merged = customers.merge(agg, on=key, how="inner")
    audit["merged_shape"] = merged.shape

    logger.info(
        f"Merge done: customers{audit['customers_shape']} + "
        f"orders{audit['orders_shape']} -> merged{audit['merged_shape']}"
    )

    return merged, audit