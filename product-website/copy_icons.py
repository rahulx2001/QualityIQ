import shutil
import os

icons = {
    '/Users/rahulkumarsinghj/.gemini/antigravity-ide/brain/4baeae06-52ca-45db-90ba-996098d9c7a1/starter_tier_icon_1780671013952.png': '/Users/rahulkumarsinghj/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline/product-website/assets/benefits/starter_tier.png',
    '/Users/rahulkumarsinghj/.gemini/antigravity-ide/brain/4baeae06-52ca-45db-90ba-996098d9c7a1/growth_tier_icon_1780671028541.png': '/Users/rahulkumarsinghj/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline/product-website/assets/benefits/growth_tier.png',
    '/Users/rahulkumarsinghj/.gemini/antigravity-ide/brain/4baeae06-52ca-45db-90ba-996098d9c7a1/enterprise_tier_icon_1780671047064.png': '/Users/rahulkumarsinghj/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline/product-website/assets/benefits/enterprise_tier.png'
}

for src, dst in icons.items():
    if os.path.exists(src):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        print(f"Copied {src} to {dst}")
    else:
        print(f"Source not found: {src}")
