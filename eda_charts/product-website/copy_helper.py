import shutil
import os

src = '../dashboard/dist'
dst = './dashboard'
dst_root = '.'

# Helper to copy directory tree
def copy_tree(src_dir, dst_dir):
    if not os.path.exists(dst_dir):
        os.makedirs(dst_dir)
    for root, dirs, files in os.walk(src_dir):
        rel_path = os.path.relpath(root, src_dir)
        dest_path = os.path.join(dst_dir, rel_path) if rel_path != '.' else dst_dir
        if not os.path.exists(dest_path):
            os.makedirs(dest_path)
        for file in files:
            shutil.copy2(os.path.join(root, file), os.path.join(dest_path, file))
            print(f"Copied {os.path.join(rel_path, file) if rel_path != '.' else file} to {dst_dir}")

# Copy dist files to dashboard folder (for iframe)
copy_tree(src, dst)

# Copy assets folder directly to root product-website folder (fallback for root path resolving)
copy_tree(os.path.join(src, 'assets'), os.path.join(dst_root, 'assets'))

# Post-process index.html inside dashboard to prepend /dashboard to asset paths
copied_index_path = os.path.join(dst, 'index.html')
if os.path.exists(copied_index_path):
    with open(copied_index_path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    # Replace references to absolute paths with /dashboard prefixed ones
    html_content = html_content.replace('href="/favicon.svg"', 'href="/dashboard/favicon.svg"')
    html_content = html_content.replace('href="/icons.svg"', 'href="/dashboard/icons.svg"')
    html_content = html_content.replace('src="/assets/', 'src="/dashboard/assets/')
    html_content = html_content.replace('href="/assets/', 'href="/dashboard/assets/')
    
    # Also handle relative paths if Vite built them that way
    html_content = html_content.replace('href="./favicon.svg"', 'href="/dashboard/favicon.svg"')
    html_content = html_content.replace('href="./icons.svg"', 'href="/dashboard/icons.svg"')
    html_content = html_content.replace('src="./assets/', 'src="/dashboard/assets/')
    html_content = html_content.replace('href="./assets/', 'href="/dashboard/assets/')
    
    with open(copied_index_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print("Post-processed dashboard/index.html to fix asset paths")
