import os
import json
import urllib.parse

# 配置
ROOT_DIR = "财务报销系统产品文档"
OUTPUT_FILE = "index.html"

# HTML 模板
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>财务报销系统产品文档</title>
    <style>
        /* Basic Reset & Layout */
        body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; display: flex; height: 100vh; overflow: hidden; }
        #sidebar { width: 300px; background: #f7f7f7; border-right: 1px solid #e0e0e0; overflow-y: auto; padding: 20px; flex-shrink: 0; display: flex; flex-direction: column; }
        #content { flex-grow: 1; overflow-y: auto; padding: 0; background: white; position: relative; }
        
        /* Sidebar Styles */
        .sidebar-header { margin-bottom: 20px; padding-bottom: 10px; border-bottom: 1px solid #ddd; }
        .sidebar-header h3 { margin: 0; font-size: 1.2em; color: #333; }
        
        /* Tree View Styles */
        .tree-item { margin-bottom: 2px; }
        .item-name { cursor: pointer; display: block; padding: 6px 10px; border-radius: 4px; font-size: 14px; color: #333; text-decoration: none; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .item-name:hover { background-color: #e1e4e8; }
        
        .folder > .item-name { font-weight: 600; }
        .file > .item-name { color: #555; }
        .file.active > .item-name { background-color: #0366d6; color: white; }
        
        .children { margin-left: 18px; display: none; border-left: 1px solid #e0e0e0; }
        .children.open { display: block; }
        
        .folder-icon::before { content: "▶ "; font-size: 0.8em; display: inline-block; transition: transform 0.2s; color: #888; }
        .folder.open > .item-name .folder-icon::before { transform: rotate(90deg); }
        .file-icon::before { content: "📄 "; opacity: 0.6; }

        /* Markdown Styles */
        .markdown-body { box-sizing: border-box; min-width: 200px; max-width: 980px; margin: 0 auto; padding: 45px; }
        
        /* Iframe Styles for HTML Prototypes */
        .prototype-frame { width: 100%; height: 100%; border: none; display: block; }

        /* Loading Indicator */
        #loading { display: none; position: absolute; top: 20px; right: 20px; background: rgba(0,0,0,0.7); color: white; padding: 5px 10px; border-radius: 4px; font-size: 12px; }

        /* Scrollbar */
        ::-webkit-scrollbar { width: 8px; height: 8px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #ccc; border-radius: 4px; }
        ::-webkit-scrollbar-thumb:hover { background: #999; }

        @media (max-width: 768px) {
            #sidebar { position: fixed; left: -300px; top: 0; bottom: 0; z-index: 100; transition: left 0.3s; box-shadow: 2px 0 5px rgba(0,0,0,0.1); }
            #sidebar.show { left: 0; }
            .markdown-body { padding: 20px; }
            #mobile-menu-toggle { display: block !important; position: fixed; bottom: 20px; right: 20px; width: 50px; height: 50px; background: #0366d6; color: white; border-radius: 50%; text-align: center; line-height: 50px; font-size: 24px; cursor: pointer; z-index: 101; box-shadow: 0 2px 10px rgba(0,0,0,0.2); }
        }
        #mobile-menu-toggle { display: none; }
    </style>
    <!-- Marked.js -->
    <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
    <!-- GitHub Markdown CSS -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/github-markdown-css/5.2.0/github-markdown-light.min.css">
</head>
<body>
    <div id="mobile-menu-toggle" onclick="toggleSidebar()">☰</div>
    
    <div id="sidebar">
        <div class="sidebar-header">
            <h3>📚 产品文档库</h3>
        </div>
        <div id="tree-root"></div>
    </div>
    
    <div id="content">
        <div id="loading">加载中...</div>
        <div id="markdown-display" class="markdown-body">
            <div style="text-align: center; margin-top: 50px; color: #666;">
                <h1>👋 欢迎使用财务报销系统产品文档</h1>
                <p>请点击左侧目录选择文档进行阅读</p>
            </div>
        </div>
    </div>

    <script>
        const docData = __DATA_PLACEHOLDER__;
        const treeRoot = document.getElementById('tree-root');
        const contentContainer = document.getElementById('content');
        const sidebar = document.getElementById('sidebar');
        const loading = document.getElementById('loading');

        function toggleSidebar() {
            sidebar.classList.toggle('show');
        }

        function showLoading() { loading.style.display = 'block'; }
        function hideLoading() { loading.style.display = 'none'; }

        // Helper to fix image paths in markdown content
        function fixImagePaths(content, basePath) {
            // Regex to match markdown images: ![alt](url)
            return content.replace(/!\[(.*?)\]\((.*?)\)/g, (match, alt, url) => {
                // Skip absolute URLs
                if (url.startsWith('http') || url.startsWith('//') || url.startsWith('data:')) {
                    return match;
                }
                // Construct new path
                // Ensure basePath ends with / if not empty
                const prefix = basePath ? (basePath.endsWith('/') ? basePath : basePath + '/') : '';
                return `![${alt}](${prefix}${url})`;
            });
        }

        function renderTree(nodes, container) {
            // Sort: Directories first, then files
            nodes.sort((a, b) => {
                if (a.type === b.type) return a.name.localeCompare(b.name);
                return a.type === 'directory' ? -1 : 1;
            });

            nodes.forEach(item => {
                const el = document.createElement('div');
                el.className = 'tree-item ' + (item.type === 'directory' ? 'folder' : 'file');
                
                const nameDiv = document.createElement('div');
                nameDiv.className = 'item-name';
                
                // Icon
                const iconSpan = document.createElement('span');
                iconSpan.className = item.type === 'directory' ? 'folder-icon' : 'file-icon';
                nameDiv.appendChild(iconSpan);
                
                // Text
                const textSpan = document.createElement('span');
                textSpan.textContent = item.name;
                nameDiv.appendChild(textSpan);

                el.appendChild(nameDiv);

                if (item.type === 'directory') {
                    const childrenContainer = document.createElement('div');
                    childrenContainer.className = 'children';
                    renderTree(item.children, childrenContainer);
                    
                    nameDiv.onclick = (e) => {
                        e.stopPropagation();
                        el.classList.toggle('open');
                        childrenContainer.classList.toggle('open');
                    };
                    el.appendChild(childrenContainer);
                } else {
                    nameDiv.onclick = async (e) => {
                        e.stopPropagation();
                        // Highlight active
                        document.querySelectorAll('.file').forEach(f => f.classList.remove('active'));
                        el.classList.add('active');
                        
                        // Close sidebar on mobile
                        if (window.innerWidth <= 768) {
                            sidebar.classList.remove('show');
                        }

                        // Load content
                        if (item.type === 'html') {
                            contentContainer.innerHTML = '';
                            const iframe = document.createElement('iframe');
                            iframe.className = 'prototype-frame';
                            // Use direct path for iframe
                            iframe.src = item.path;
                            contentContainer.appendChild(iframe);
                        } else {
                            // Markdown
                            showLoading();
                            try {
                                const response = await fetch(item.path);
                                if (!response.ok) throw new Error('Network response was not ok');
                                let text = await response.text();
                                
                                // Fix image paths
                                // Get directory of the current file
                                const pathParts = item.path.split('/');
                                pathParts.pop(); // Remove filename
                                const fileDir = pathParts.join('/');
                                
                                text = fixImagePaths(text, fileDir);

                                // Reset container
                                contentContainer.innerHTML = '<div id="markdown-display" class="markdown-body"></div>';
                                const mdDisplay = document.getElementById('markdown-display');
                                mdDisplay.innerHTML = marked.parse(text);
                                contentContainer.scrollTop = 0;
                            } catch (error) {
                                console.error('Error loading document:', error);
                                contentContainer.innerHTML = `<div style="padding: 20px; color: red;">
                                    <h3>无法加载文档</h3>
                                    <p>${error.message}</p>
                                    <p><strong>注意：</strong> 如果您是直接双击打开此文件，浏览器可能会阻止加载本地资源 (CORS 策略)。<br>
                                    请尝试使用本地服务器运行，例如：<code>python3 -m http.server 8000</code></p>
                                </div>`;
                            } finally {
                                hideLoading();
                            }
                        }
                    };
                }
                container.appendChild(el);
            });
        }

        renderTree(docData, treeRoot);
    </script>
</body>
</html>
"""

def scan_directory(path, rel_path=""):
    result = []
    try:
        items = os.listdir(path)
    except OSError as e:
        print(f"Error accessing {path}: {e}")
        return []

    for item in items:
        if item.startswith('.'): continue # Skip hidden files
        
        full_path = os.path.join(path, item)
        
        # Calculate relative path for web usage (forward slashes)
        # rel_path is the directory relative to ROOT_DIR
        # item_rel_path is the path of the current item relative to ROOT_DIR
        # But for the frontend, we need path relative to index.html, which is ROOT_DIR/item_rel_path
        
        # Current item's path relative to the script execution dir (where index.html is)
        web_path = os.path.join(ROOT_DIR, rel_path, item).replace('\\', '/')
        
        # URL encode the path parts to handle Chinese characters safely
        # But keep the slashes
        web_path_encoded = urllib.parse.quote(web_path)

        if os.path.isdir(full_path):
            # Recurse
            new_rel_path = os.path.join(rel_path, item)
            children = scan_directory(full_path, new_rel_path)
            if children: 
                result.append({
                    "name": item,
                    "type": "directory",
                    "children": children
                })
        elif item.lower().endswith('.md'):
            result.append({
                "name": item,
                "type": "file",
                "path": web_path_encoded
            })
        elif item.lower().endswith('.html'):
            result.append({
                "name": item,
                "type": "html",
                "path": web_path_encoded
            })
    
    return result

def main():
    print(f"Scanning directory: {ROOT_DIR}...")
    if not os.path.exists(ROOT_DIR):
        print(f"Error: Directory '{ROOT_DIR}' not found.")
        return

    data = scan_directory(ROOT_DIR)
    
    # Serialize data to JSON
    json_data = json.dumps(data, ensure_ascii=False)
    
    # Inject into HTML
    final_html = HTML_TEMPLATE.replace('__DATA_PLACEHOLDER__', json_data)
    
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(final_html)
    
    print(f"Successfully generated {OUTPUT_FILE}")
    print("-" * 50)
    print("注意：由于浏览器安全策略（CORS），直接双击打开 index.html 可能无法加载文档内容。")
    print("请使用以下命令启动本地服务器进行预览：")
    print("\033[92mpython3 -m http.server 8000\033[0m")
    print("然后在浏览器访问：http://localhost:8000")
    print("-" * 50)

if __name__ == "__main__":
    main()