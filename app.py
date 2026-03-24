"""
Day 04 — NoSQL Schema Design Benchmarking Tool
Theme: NoSQL
Tags: nosql, data-modeling, benchmarking, streamlit

Demonstrates: Comparing embedded vs normalized document designs in NoSQL,
simulating query latency, storage cost, and flexibility trade-offs.
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import json

st.set_page_config(page_title="NoSQL Schema Benchmarker", page_icon="🗄️", layout="wide")
st.title("🗄️ NoSQL Schema Design Benchmarker")
st.markdown("Compare **Embedded**, **Referenced**, and **Hybrid** document designs across key metrics.")

# ── Schema examples ────────────────────────────────────────────────────────────
SCHEMAS = {
    "Embedded (Denormalized)": {
        "description": "All related data nested inside one document.",
        "example": {
            "_id": "order_001",
            "customer": {"name": "Man Patel", "email": "man@example.com", "city": "Paris"},
            "items": [
                {"product": "Laptop", "qty": 1, "price": 999},
                {"product": "Mouse",  "qty": 2, "price": 25}
            ],
            "total": 1049,
            "status": "shipped"
        },
        "read_latency_ms":   1.2,
        "write_latency_ms":  3.5,
        "storage_factor":    2.1,
        "join_ops":          0,
        "update_complexity": "High (update all copies)",
        "consistency":       "Eventual",
        "best_for":          "Read-heavy, hierarchical data"
    },
    "Referenced (Normalized)": {
        "description": "Documents store foreign keys, like relational DB.",
        "example": {
            "_id": "order_001",
            "customer_id": "cust_042",
            "item_ids":    ["item_101", "item_102"],
            "total":       1049,
            "status":      "shipped"
        },
        "read_latency_ms":   8.4,
        "write_latency_ms":  1.2,
        "storage_factor":    1.0,
        "join_ops":          3,
        "update_complexity": "Low (update once)",
        "consistency":       "Strong",
        "best_for":          "Write-heavy, frequently updated data"
    },
    "Hybrid": {
        "description": "Embed frequently-read fields, reference rarely-needed ones.",
        "example": {
            "_id": "order_001",
            "customer": {"name": "Man Patel", "city": "Paris"},
            "customer_id": "cust_042",
            "items": [{"product": "Laptop", "qty": 1, "price": 999}],
            "total": 1049,
            "status": "shipped"
        },
        "read_latency_ms":   2.8,
        "write_latency_ms":  2.1,
        "storage_factor":    1.5,
        "join_ops":          1,
        "update_complexity": "Medium",
        "consistency":       "Mixed",
        "best_for":          "Balanced read/write workloads"
    }
}

# ── Sidebar: workload ──────────────────────────────────────────────────────────
st.sidebar.header("⚙️ Workload Simulation")
read_ratio  = st.sidebar.slider("Read ratio (%)", 0, 100, 70)
write_ratio = 100 - read_ratio
doc_count   = st.sidebar.number_input("Documents (millions)", 0.1, 100.0, 1.0, 0.1)
query_rate  = st.sidebar.slider("Queries/second", 10, 10000, 500, 10)
st.sidebar.markdown(f"**Read/Write:** {read_ratio}% / {write_ratio}%")

# ── Workload-adjusted score ────────────────────────────────────────────────────
def compute_score(schema):
    rl = schema["read_latency_ms"]
    wl = schema["write_latency_ms"]
    weighted_latency = (rl * read_ratio + wl * write_ratio) / 100
    storage_cost = schema["storage_factor"] * doc_count * 0.5  # $0.50/GB equiv
    join_penalty = schema["join_ops"] * 1.5
    score = 100 - weighted_latency * 5 - storage_cost * 0.1 - join_penalty
    return round(max(score, 0), 1), round(weighted_latency, 2)

rows = []
for name, s in SCHEMAS.items():
    score, wl = compute_score(s)
    rows.append({"Schema": name, "Score": score, "Weighted Latency (ms)": wl,
                 "Read (ms)": s["read_latency_ms"], "Write (ms)": s["write_latency_ms"],
                 "Storage factor": s["storage_factor"], "Join ops": s["join_ops"],
                 "Best for": s["best_for"]})

df = pd.DataFrame(rows).sort_values("Score", ascending=False)
best = df.iloc[0]["Schema"]

# ── KPIs ───────────────────────────────────────────────────────────────────────
st.subheader("🏆 Recommendation")
st.success(f"**Best schema for {read_ratio}%R / {write_ratio}%W workload:** {best}")

c1, c2, c3 = st.columns(3)
for i, (_, row) in enumerate(df.iterrows()):
    [c1, c2, c3][i].metric(row["Schema"].split()[0], f"Score: {row['Score']}", f"Latency: {row['Weighted Latency (ms)']}ms")

st.divider()

# ── Charts ─────────────────────────────────────────────────────────────────────
col_a, col_b = st.columns(2)
COLORS = ["#1D9E75", "#378ADD", "#7F77DD"]

with col_a:
    st.subheader("📊 Performance Score")
    fig, ax = plt.subplots(figsize=(5, 3))
    ax.bar(df["Schema"].str.split().str[0], df["Score"], color=COLORS)
    ax.set_ylabel("Score (higher = better)")
    ax.set_ylim(0, 105)
    for i, v in enumerate(df["Score"]):
        ax.text(i, v + 1, str(v), ha="center", fontsize=10)
    plt.tight_layout()
    st.pyplot(fig)

with col_b:
    st.subheader("⚡ Latency Comparison (ms)")
    x = np.arange(3)
    labels = [s.split()[0] for s in df["Schema"]]
    fig2, ax2 = plt.subplots(figsize=(5, 3))
    ax2.bar(x - 0.2, df["Read (ms)"],  0.35, label="Read",  color="#1D9E75")
    ax2.bar(x + 0.2, df["Write (ms)"], 0.35, label="Write", color="#D85A30")
    ax2.set_xticks(x); ax2.set_xticklabels(labels)
    ax2.set_ylabel("Latency (ms)")
    ax2.legend()
    plt.tight_layout()
    st.pyplot(fig2)

# ── Schema examples ────────────────────────────────────────────────────────────
st.subheader("📄 Document Structure Examples")
tabs = st.tabs(list(SCHEMAS.keys()))
for tab, (name, schema) in zip(tabs, SCHEMAS.items()):
    with tab:
        st.caption(schema["description"])
        col1, col2 = st.columns(2)
        with col1:
            st.code(json.dumps(schema["example"], indent=2), language="json")
        with col2:
            st.markdown(f"**Consistency:** {schema['consistency']}")
            st.markdown(f"**Update complexity:** {schema['update_complexity']}")
            st.markdown(f"**Best for:** {schema['best_for']}")

st.dataframe(df[["Schema","Score","Weighted Latency (ms)","Storage factor","Join ops","Best for"]], use_container_width=True)
