"""
NLP Text Preprocessing Pipeline using spaCy.
Input: raw tickets.csv
Output: data/processed/tickets_cleaned.csv (with 'cleaned_text' column)
"""
import pandas as pd
import re
import os

# We use basic NLP without spaCy first (regex + stopwords) so it runs instantly.
# spaCy lemmatization is added if the model is available.

STOPWORDS = {
    "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your",
    "yours", "yourself", "yourselves", "he", "him", "his", "himself", "she", "her",
    "hers", "herself", "it", "its", "itself", "they", "them", "their", "theirs",
    "themselves", "what", "which", "who", "whom", "this", "that", "these", "those",
    "am", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "having", "do", "does", "did", "doing", "a", "an", "the", "and", "but", "if",
    "or", "because", "as", "until", "while", "of", "at", "by", "for", "with",
    "about", "against", "between", "through", "during", "before", "after", "above",
    "below", "to", "from", "up", "down", "in", "out", "on", "off", "over", "under",
    "again", "further", "then", "once", "here", "there", "when", "where", "why",
    "how", "all", "both", "each", "few", "more", "most", "other", "some", "such",
    "no", "nor", "not", "only", "own", "same", "so", "than", "too", "very", "s",
    "t", "can", "will", "just", "don", "should", "now", "d", "ll", "m", "o", "re",
    "ve", "y", "ain", "aren", "couldn", "didn", "doesn", "hadn", "hasn", "haven",
    "isn", "ma", "mightn", "mustn", "needn", "shan", "shouldn", "wasn", "weren",
    "won", "wouldn",
}

# Simple lemmatization rules for common words in our domain
LEMMA_MAP = {
    "working": "work", "works": "work", "worked": "work",
    "making": "make", "makes": "make", "made": "make",
    "running": "run", "runs": "run",
    "heating": "heat", "heats": "heat", "heated": "heat",
    "charging": "charge", "charges": "charge", "charged": "charge",
    "failing": "fail", "fails": "fail", "failed": "fail", "failures": "failure",
    "broken": "break", "breaks": "break", "breaking": "break",
    "stopped": "stop", "stops": "stop", "stopping": "stop",
    "damaged": "damage", "damages": "damage",
    "overheating": "overheat", "overheats": "overheat",
    "leaking": "leak", "leaks": "leak", "leaked": "leak",
    "flickering": "flicker", "flickers": "flicker",
    "cooling": "cool", "cools": "cool", "cooled": "cool",
    "vibrating": "vibrate", "vibrates": "vibrate", "vibration": "vibrate",
    "rattling": "rattle", "rattles": "rattle",
    "clicking": "click", "clicks": "click",
    "disconnecting": "disconnect", "disconnects": "disconnect",
    "responding": "respond", "responds": "respond",
    "complaints": "complaint", "issues": "issue", "problems": "problem",
    "replaced": "replace", "replacing": "replace",
    "purchased": "purchase", "purchasing": "purchase",
    "requested": "request", "requesting": "request",
    "repeated": "repeat", "repeating": "repeat",
    "months": "month", "weeks": "week", "days": "day", "hours": "hour",
    "times": "time",
}


def preprocess_text(text: str) -> str:
    """Clean and normalize complaint text."""
    # Step 1: Lowercase
    text = text.lower()

    # Step 2: Remove special characters, keep letters and spaces
    text = re.sub(r"[^a-zA-Z\s]", " ", text)

    # Step 3: Tokenize (split on whitespace)
    tokens = text.split()

    # Step 4: Remove stopwords
    tokens = [t for t in tokens if t not in STOPWORDS and len(t) > 2]

    # Step 5: Lemmatize using our domain-specific map
    tokens = [LEMMA_MAP.get(t, t) for t in tokens]

    # Step 6: Rejoin
    return " ".join(tokens)


def try_spacy_preprocessing(texts: pd.Series) -> pd.Series:
    """Try to use spaCy for better lemmatization. Falls back to regex if unavailable."""
    try:
        import spacy
        nlp = spacy.load("en_core_web_sm", disable=["parser", "ner"])  # faster
        print("  ✅ Using spaCy for lemmatization (better quality)")

        def spacy_clean(text):
            doc = nlp(text.lower())
            tokens = [
                token.lemma_
                for token in doc
                if not token.is_stop
                and not token.is_punct
                and not token.is_space
                and len(token.text) > 2
                and token.is_alpha
            ]
            return " ".join(tokens)

        # Process in batches for speed
        cleaned = []
        batch_size = 500
        for i in range(0, len(texts), batch_size):
            batch = texts.iloc[i : i + batch_size].tolist()
            docs = nlp.pipe(batch)
            for doc in docs:
                tokens = [
                    token.lemma_
                    for token in doc
                    if not token.is_stop
                    and not token.is_punct
                    and not token.is_space
                    and len(token.text) > 2
                    and token.is_alpha
                ]
                cleaned.append(" ".join(tokens))
            if (i + batch_size) % 2000 == 0:
                print(f"  Processed {min(i + batch_size, len(texts))}/{len(texts)} texts...")
        return pd.Series(cleaned, index=texts.index)

    except (ImportError, OSError) as e:
        print(f"  ⚠️  spaCy not available ({e}), using regex-based preprocessing")
        return texts.apply(preprocess_text)


if __name__ == "__main__":
    print("=" * 60)
    print("TEXT PREPROCESSING PIPELINE")
    print("=" * 60)

    # Load raw data
    print("\n[1/4] Loading raw data...")
    df = pd.read_csv("data/raw/tickets.csv")
    print(f"  Loaded {len(df)} tickets")

    # Show before
    print(f"\n[2/4] Sample BEFORE preprocessing:")
    print(f'  "{df["description"].iloc[0][:100]}..."')

    # Preprocess
    print(f"\n[3/4] Preprocessing text...")
    df["cleaned_text"] = try_spacy_preprocessing(df["description"])

    # Show after
    print(f"\n  Sample AFTER preprocessing:")
    print(f'  "{df["cleaned_text"].iloc[0]}"')

    # Stats
    avg_before = df["description"].str.split().str.len().mean()
    avg_after = df["cleaned_text"].str.split().str.len().mean()
    print(f"\n  Avg words before: {avg_before:.1f}")
    print(f"  Avg words after:  {avg_after:.1f}")
    print(f"  Reduction: {(1 - avg_after / avg_before) * 100:.1f}%")

    # Save
    print(f"\n[4/4] Saving preprocessed data...")
    os.makedirs("data/processed", exist_ok=True)
    df.to_csv("data/processed/tickets_cleaned.csv", index=False)
    print(f"  ✅ Saved to data/processed/tickets_cleaned.csv")
    print(f"  New column added: 'cleaned_text'")
