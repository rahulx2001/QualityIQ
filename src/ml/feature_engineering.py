"""
Feature Engineering Pipeline.
Input: data/processed/tickets_cleaned.csv
Output: data/processed/features.csv (with 20+ engineered features ready for ML)
"""
import pandas as pd
import numpy as np
import os
from sklearn.preprocessing import LabelEncoder


def build_text_features(df: pd.DataFrame) -> pd.DataFrame:
    """Extract features from raw description text."""
    print("  Building text features...")
    desc = df["description"]

    df["text_length"] = desc.str.len()
    df["word_count"] = desc.str.split().str.len()
    df["exclamation_count"] = desc.str.count("!")
    df["question_count"] = desc.str.count(r"\?")
    df["caps_ratio"] = desc.apply(lambda x: sum(1 for c in x if c.isupper()) / max(len(x), 1))

    # Domain-specific keyword flags
    negative_words = ["broken", "fail", "damage", "defect", "worst", "terrible", "dead", "stopped", "not working"]
    urgency_words = ["urgent", "immediately", "asap", "dangerous", "safety", "emergency"]
    safety_words = ["fire", "smoke", "shock", "injury", "burn", "spark", "swell", "explod"]

    desc_lower = desc.str.lower()
    df["negative_word_count"] = desc_lower.apply(lambda x: sum(1 for w in negative_words if w in x))
    df["urgency_word_count"] = desc_lower.apply(lambda x: sum(1 for w in urgency_words if w in x))
    df["has_safety_mention"] = desc_lower.apply(lambda x: int(any(w in x for w in safety_words)))

    return df


def build_metadata_features(df: pd.DataFrame) -> pd.DataFrame:
    """Encode categorical columns and derive time-based features."""
    print("  Building metadata features...")

    # Label encode categorical columns
    encoders = {}
    for col in ["product_category", "product_name", "component", "region", "city", "source"]:
        le = LabelEncoder()
        df[f"{col}_encoded"] = le.fit_transform(df[col].astype(str))
        encoders[col] = le

    # Time-based features
    df["date"] = pd.to_datetime(df["date"])
    df["purchase_date"] = pd.to_datetime(df["purchase_date"])
    df["month"] = df["date"].dt.month
    df["day_of_week"] = df["date"].dt.dayofweek
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

    # Boolean encoding
    df["is_repeat_encoded"] = df["is_repeat"].astype(int)

    return df


def build_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create aggregated/derived features for anomaly detection."""
    print("  Building derived features...")

    # Complaint rate per product (normalized)
    product_counts = df["product_name"].value_counts()
    df["product_complaint_rate"] = df["product_name"].map(product_counts)

    # Complaint rate per component
    component_counts = df["component"].value_counts()
    df["component_complaint_rate"] = df["component"].map(component_counts)

    # Weekly complaint count per product
    df["week"] = df["date"].dt.isocalendar().week.astype(int)
    weekly_product = df.groupby(["product_name", "week"]).size().reset_index(name="weekly_count")
    df = df.merge(weekly_product, on=["product_name", "week"], how="left")

    # Severity encoding (numeric for ML)
    severity_map = {"Low": 0, "Medium": 1, "Critical": 2}
    df["severity_encoded"] = df["severity"].map(severity_map)

    return df


if __name__ == "__main__":
    print("=" * 60)
    print("FEATURE ENGINEERING PIPELINE")
    print("=" * 60)

    # Load preprocessed data
    print("\n[1/5] Loading preprocessed data...")
    input_path = "data/processed/tickets_cleaned.csv"
    if not os.path.exists(input_path):
        print(f"  ⚠️  {input_path} not found. Run preprocessor.py first!")
        print("  Falling back to raw data...")
        input_path = "data/raw/tickets.csv"

    df = pd.read_csv(input_path)
    print(f"  Loaded {len(df)} tickets with {len(df.columns)} columns")

    # Build features
    print("\n[2/5] Text features...")
    df = build_text_features(df)

    print("\n[3/5] Metadata features...")
    df = build_metadata_features(df)

    print("\n[4/5] Derived features...")
    df = build_derived_features(df)

    # Save
    print("\n[5/5] Saving feature-engineered data...")
    os.makedirs("data/processed", exist_ok=True)
    output_path = "data/processed/features.csv"
    df.to_csv(output_path, index=False)

    # Summary
    feature_cols = [c for c in df.columns if c.endswith("_encoded") or c.endswith("_count") or c.endswith("_rate")
                    or c in ["text_length", "word_count", "caps_ratio", "has_safety_mention",
                             "month", "day_of_week", "is_weekend", "weekly_count", "severity_encoded"]]

    print(f"\n  ✅ Saved to {output_path}")
    print(f"  Total columns: {len(df.columns)}")
    print(f"  Engineered features ({len(feature_cols)}):")
    for col in sorted(feature_cols):
        print(f"    • {col}")

    print(f"\n  Sample row (features only):")
    print(df[feature_cols].iloc[0].to_string())
