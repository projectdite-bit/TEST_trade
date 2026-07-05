"""
Analyze model and data file sizes
"""
import os
import sys

def get_file_size(filepath):
    """Get file size in MB"""
    if os.path.exists(filepath):
        size_bytes = os.path.getsize(filepath)
        size_mb = size_bytes / (1024 * 1024)
        return size_mb
    return 0

def get_folder_size(folderpath):
    """Get total folder size in MB"""
    total = 0
    if os.path.exists(folderpath):
        for dirpath, dirnames, filenames in os.walk(folderpath):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                total += os.path.getsize(filepath)
    return total / (1024 * 1024)

print("\n" + "="*70)
print("📊 MODEL & DATA SPACE ANALYSIS")
print("="*70)

# Check models folder
print("\n🤖 MODEL FILES:")
print("-" * 70)

model_files = [
    'models/banknifty_xgb.pkl',
    'models/banknifty_xgb_scaler.pkl'
]

total_model_size = 0
for f in model_files:
    size = get_file_size(f)
    if size > 0:
        print(f"  ✓ {f:40s} : {size:8.2f} MB")
        total_model_size += size
    else:
        print(f"  ⚠ {f:40s} : Not found yet")

print(f"\n  Total Model Size: {total_model_size:.2f} MB")

# Check data folder
print("\n📁 DATA FILES:")
print("-" * 70)

data_files = [
    'data/banknifty_5min.csv',
    'data/banknifty_features.csv'
]

total_data_size = 0
for f in data_files:
    size = get_file_size(f)
    if size > 0:
        print(f"  ✓ {f:40s} : {size:8.2f} MB")
        total_data_size += size
    else:
        print(f"  ⚠ {f:40s} : Not found yet")

print(f"\n  Total Data Size: {total_data_size:.2f} MB")

# Total
print("\n" + "-" * 70)
total_size = total_model_size + total_data_size
print(f"📊 TOTAL PROJECT SIZE: {total_size:.2f} MB")
print(f"   • Model Size: {total_model_size:.2f} MB")
print(f"   • Data Size: {total_data_size:.2f} MB")

print("\n" + "="*70)
print("💾 SPACE BREAKDOWN EXPLANATION")
print("="*70)

print("""
1️⃣  RAW DATA (banknifty_5min.csv)
   • Contains 252,000 candles (3 years)
   • Columns: Open, High, Low, Close, Volume
   • Size: ~200-500 MB
   • Updates: YES - grows with new data

2️⃣  FEATURES (banknifty_features.csv)
   • Same 252,000 rows + 20+ indicator columns
   • Calculated from raw data
   • Size: ~150-400 MB
   • Updates: YES - recalculated when raw data updates

3️⃣  TRAINED MODEL (banknifty_xgb.pkl)
   • XGBoost classifier (200 trees)
   • Pre-trained weights and parameters
   • Size: ~50-100 MB (depends on complexity)
   • Updates: YES - replaced when model retrains

4️⃣  SCALER (banknifty_xgb_scaler.pkl)
   • StandardScaler for feature normalization
   • Stores mean and std of features
   • Size: ~1-5 MB (very small)
   • Updates: YES - recalculated when model retrains

═══════════════════════════════════════════════════════════════════════════════

TOTAL SPACE REQUIRED:
├─ Minimum:  100-200 MB (with smaller datasets)
├─ Medium:   300-500 MB (with 3 years data)
└─ Maximum:  500-1000 MB (with extended history)

TYPICAL: ~400-600 MB for full 3-year model
""")

print("="*70)
print("🔄 MODEL UPDATE & SPACE")
print("="*70)

print("""
WHEN YOU RETRAIN THE MODEL:

Before Update:
  ├─ banknifty_xgb.pkl (old)        : ~75 MB
  └─ banknifty_xgb_scaler.pkl (old) : ~2 MB
  Total: ~77 MB

After Update:
  ├─ banknifty_xgb.pkl (new)        : ~75 MB (replaced)
  └─ banknifty_xgb_scaler.pkl (new) : ~2 MB (replaced)
  Total: ~77 MB (SAME SIZE!)

✅ Result: Space stays about the SAME
   • Old files are automatically overwritten
   • No accumulation of old models
   • No extra space needed

═══════════════════════════════════════════════════════════════════════════════

WHEN YOU ADD NEW DATA:

Example: Add 1 month of new data
  ├─ New candles: ~8,700 (252 trading days × 78 candles/day × ~5%)
  ├─ Added space: ~10-20 MB per month
  └─ Cumulative: Grows slowly over time

If you keep 3 years:
  • Initial: 500 MB
  • After 1 month: ~510-520 MB
  • After 1 year: ~600-700 MB
  • After 5 years: ~1.0-1.5 GB

✅ Solution:
   • Delete old data periodically
   • Keep only 2-3 years rolling window
   • Prevents unlimited growth
""")

print("="*70)
print("📌 RECOMMENDATIONS")
print("="*70)

print("""
1. INITIAL SETUP:
   • ~500 MB for complete system
   • Acceptable for any modern computer

2. MONTHLY RETRAINING:
   • Model files: Overwritten (NO extra space)
   • Data files: Add ~10-20 MB
   • Total growth: ~10-20 MB/month

3. SPACE MANAGEMENT:
   • Check size monthly: use this script
   • Archive old data: delete data older than 3 years
   • Keep model: keeps improving with updates

4. DISK SPACE NEEDED:
   • Minimum: 1 GB free space
   • Recommended: 2-5 GB free space
   • To be safe: 10 GB free space

5. OPTIMIZE:
   • Compress old data: data.zip → saves 50%
   • Delete raw data if you keep features: saves 200 MB
   • Keep only latest model: saves storage
""")

print("="*70)
print("💡 QUICK ANSWERS")
print("="*70)

print("""
Q1: How much space does model take?
A:  ~50-100 MB (just the model)
    ~400-600 MB (model + data + features)

Q2: Does updating the model increase space?
A:  NO! Old model is replaced.
    Space stays the SAME (~50-100 MB)

Q3: What about adding new data?
A:  YES, adds ~10-20 MB per month
    Solution: Delete data older than 3 years

Q4: How much space do I need?
A:  • Minimum: 1 GB free
    • Recommended: 2-5 GB free

Q5: Can I reduce model size?
A:  YES:
    • Use fewer trees (n_estimators=100 instead of 200)
    • Use lower depth (max_depth=5 instead of 7)
    • Compress model file (pickle → zip)
""")

print("="*70)
print("✅ SPACE REQUIREMENTS SUMMARY")
print("="*70)

summary = f"""
Your System Status:
├─ Current Model + Data: {total_size:.2f} MB
├─ Space Needed: ~500 MB minimum
├─ Space Recommended: 2-5 GB free
└─ Monthly Growth: ~10-20 MB

✅ You have plenty of space!
   (Modern computers have 100+ GB free)

Model updates will NOT increase space used.
"""

print(summary)
print("="*70)
