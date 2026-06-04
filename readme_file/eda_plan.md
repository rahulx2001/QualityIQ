# Product Quality Intelligence Platform — EDA & Text Preprocessing Plan

This document outlines the pointwise, step-by-step roadmap for **Exploratory Data Analysis (EDA)** and **Text Preprocessing** tailored for support complaints data. Following this plan ensures we extract maximum business insights and construct high-quality feature representations for our downstream ML models (Isolation Forest for Anomaly Detection, DBSCAN for Ticket Clustering, and XGBoost for Severity Classification).

---

## 📊 Part 1: Exploratory Data Analysis (EDA) — 12 Steps

### 🔍 A. Basic Data Health & Sanity
1. **Load & Inspect**
   - **Action**: Run `df.shape`, `df.info()`, `df.dtypes`, and `df.head()`.
   - **Why**: Understand the scale of the dataset (10,000 rows × 18 columns), inspect data types (float, integer, object), and get an initial visual sense of the raw rows.

2. **Data Type Correction**
   - **Action**: Convert `date` and `purchase_date` columns to pandas datetime objects (`pd.to_datetime`).
   - **Why**: Raw CSVs parse dates as generic text strings. Converting them to datetime objects enables chronological sorting, date difference arithmetic (e.g., product age in months), and time-series aggregation.

3. **Missing Value Diagnostics**
   - **Action**: Check for null values (`df.isnull().sum()`) and visualize missingness using `missingno.matrix(df)`.
   - **Why**: NLP preprocessors and ML model libraries (like scikit-learn) crash on null values (`NaN` in text description). We must confirm that the dataset has complete coverage or handle imputation before advancing.

4. **Duplicate Descriptions Check**
   - **Action**: Calculate duplicate ticket descriptions using `df['description'].duplicated().sum()`.
   - **Why**: In real-world support tickets, high-frequency exact-text duplicates indicate system-generated IoT warnings, interface errors, or user copy-paste loops. Recognizing duplicates early determines whether we need to filter text before feeding it to text embeddings (since duplicates create highly dense, artificial semantic clusters).

---

### 📈 B. Univariate Analysis (Single-Column Distributions)
5. **Severity Class Balance Analysis**
   - **Action**: Plot a count/bar chart of Low, Medium, and Critical tickets using `sns.countplot()`.
   - **Why**: ডাউনস্ট্রীম (downstream) **XGBoost Severity Classifier** depends on class balance. If class distribution is highly imbalanced (e.g., 90% Low, 2% Critical), we will need to implement class weights or SMOTE during model training.

6. **Product Defect Slicing**
   - **Action**: Horizontal bar chart of defective products by ticket count.
   - **Why**: Identifies the primary product lines causing customer friction, allowing engineering resources to prioritize the most problematic consumer goods (e.g., Refrigerators vs. TVs).

7. **Component Defect Slicing**
   - **Action**: Horizontal bar chart of top 10 defective components by failure count.
   - **Why**: Slices defect counts at the modular hardware level (e.g., Compressor, PCB, Motor) to identify specific component groups with failure rates disproportionate to their production metrics.

8. **Geographical Ticket Distribution**
   - **Action**: Plot defect counts across geographical zones (North, South, East, West, Central).
   - **Why**: Helps identify localized warehouse, shipping, or regional storage concerns (e.g., high refrigerator compressor failures in hot southern zones).

9. **Support Channel Analysis**
   - **Action**: Bar chart of incoming support channels (Email, Web, Phone, App).
   - **Why**: Slices ticket intake sources to evaluate load distribution and inform customer service resource planning.

---

### 🔬 C. Bivariate, Temporal & Advanced Insights
10. **Temporal Spikes (Anomaly Detection Preview)**
    - **Action**: Time-series plot of daily ticket counts overlaid with baseline mean ($\mu$) and standard-deviation boundary lines ($\mu + 2\sigma$).
    - **Why**: Visually validates the temporal anomaly spikes in the dataset. This is the exact target signature that our **Isolation Forest Anomaly Detector** will target in production.

11. **Cross-Feature Risk Slicing (Product × Severity)**
    - **Action**: Stacked bar chart showing the severity distribution within each product line.
    - **Why**: Helps pinpoint high-risk product categories. A product might have lower overall complaint volumes, but if 80% of its tickets are "Critical," it warrants immediate recall or engineering review.

12. **Text Description Length Analysis**
    - **Action**: Histogram of complaint character counts (`df['description'].str.len()`).
    - **Why**: Informs our NLP vectorization strategy. If descriptions are extremely short (<20 characters), basic TF-IDF is optimal. If descriptions are rich narratives (~120+ characters), deep sentence-embeddings (MiniLM-L6-v2) combined with density clustering (DBSCAN) will yield highly precise root-cause defect groupings.

---

## ⚙️ Part 2: NLP & Text Preprocessing Plan — 6 Steps

1. **Text Normalization (Regex Cleaning)**
   - Strip out double spacing, convert all text to lowercase, remove HTML tags/special characters, and keep only standard alphanumeric characters and critical punctuation.

2. **Tokenization & Stop Words Removal**
   - Split long text strings into individual word units (tokens) and remove English stop words (e.g., *the, is, an, to, and*). These words carry high frequency but zero engineering or diagnostic signal.

3. **Lemmatization (spaCy)**
   - Reduce inflected words to their dictionary root form (e.g., *heating, heated, heats* all map back to the root lemma *heat*). This reduces vocabulary vocabulary dimensionality and groups semantic duplicates.

4. **N-gram Feature Extraction**
   - Extract common bi-grams and tri-grams (e.g., *compressor_noise, battery_swelling, screen_flicker*) to identify compound quality phrases.

5. **Dense Embedding Generation (MiniLM-L6-v2)**
   - Convert cleaned text descriptions into 384-dimensional dense vectors using a pre-trained sentence transformer. This mathematically encodes semantic context (e.g., "warm inside" and "not cooling" will reside close in vector space).

6. **Feature Matrix Formulation**
   - Merge the dense vector embeddings with engineered numeric features (e.g., `age_months`, `days_to_resolve`, one-hot encoded product/component tags) to construct a consolidated model-ready feature matrix.
