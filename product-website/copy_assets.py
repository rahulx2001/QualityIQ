import shutil
import os

src = '/Users/rahulkumarsinghj/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline/dashboard/dist/assets'
dst = '/Users/rahulkumarsinghj/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline/product-website/dashboard/assets'

if not os.path.exists(dst):
    os.makedirs(dst)

for item in os.listdir(src):
    s = os.path.join(src, item)
    d = os.path.join(dst, item)
    shutil.copy2(s, d)
    print(f"Copied {item}")
