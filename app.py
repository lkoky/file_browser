from flask import Flask, jsonify, send_from_directory, request, redirect, url_for
import os
import sys
import argparse

app = Flask(__name__)

# 解析命令行参数
parser = argparse.ArgumentParser(description='目录文件浏览器')
parser.add_argument('--root-dir', type=str, help='指定根目录路径')
args = parser.parse_args()

# 服务器上的文件目录 - 可配置
# 优先级: 命令行参数 > 环境变量 > 默认值
ROOT_DIR = args.root_dir or os.environ.get('FILE_BROWSER_ROOT_DIR')

if not ROOT_DIR:
    # 在Windows开发环境中使用当前目录作为测试目录
    if sys.platform.startswith('win'):
        ROOT_DIR = os.path.abspath('../dataDoc')
    else:
        ROOT_DIR = '/data/file'

# 确保ROOT_DIR是绝对路径
ROOT_DIR = os.path.abspath(ROOT_DIR)

# 打印调试信息
print(f"\n=== 目录文件浏览器配置 ===")
print(f"ROOT_DIR: {ROOT_DIR}")
print(f"ROOT_DIR存在: {os.path.exists(ROOT_DIR)}")
print(f"ROOT_DIR是目录: {os.path.isdir(ROOT_DIR)}")
if os.path.exists(ROOT_DIR):
    print(f"ROOT_DIR内容: {os.listdir(ROOT_DIR)[:10]}..." if len(os.listdir(ROOT_DIR)) > 10 else f"ROOT_DIR内容: {os.listdir(ROOT_DIR)}")
print(f"当前工作目录: {os.getcwd()}")
print(f"==========================\n")

@app.route('/helpDoc/api/files', methods=['GET'])
def get_files():
    """获取指定目录下的文件列表"""
    path = request.args.get('path', '')
    full_path = os.path.join(ROOT_DIR, path.lstrip('/'))
    
    # 添加调试信息
    print(f"ROOT_DIR: {ROOT_DIR}")
    print(f"Request path: {path}")
    print(f"Full path: {full_path}")
    print(f"Full path exists: {os.path.exists(full_path)}")
    print(f"Full path is directory: {os.path.isdir(full_path) if os.path.exists(full_path) else False}")
    
    # 确保路径安全，不允许访问ROOT_DIR外的文件
    if not full_path.startswith(ROOT_DIR):
        return jsonify({'error': '访问被拒绝'}), 403
    
    if not os.path.exists(full_path):
        return jsonify({'error': '目录不存在'}), 404
    
    if not os.path.isdir(full_path):
        return jsonify({'error': '不是目录'}), 400
    
    files = []
    try:
        for entry in os.scandir(full_path):
            file_info = {
                'name': entry.name,
                'path': os.path.relpath(entry.path, ROOT_DIR),
                'size': entry.stat().st_size if entry.is_file() else 0,
                'lastModified': entry.stat().st_mtime * 1000,  # 转换为毫秒
                'kind': 'file' if entry.is_file() else 'directory'
            }
            files.append(file_info)
    except OSError as e:
        return jsonify({'error': str(e)}), 500
    
    return jsonify(files)

@app.route('/helpDoc/api/files/download/<path:file_path>', methods=['GET'])
def download_file(file_path):
    """下载文件"""
    full_path = os.path.join(ROOT_DIR, file_path)
    
    # 确保路径安全
    if not full_path.startswith(ROOT_DIR):
        return jsonify({'error': '访问被拒绝'}), 403
    
    if not os.path.exists(full_path):
        return jsonify({'error': '文件不存在'}), 404
    
    if os.path.isdir(full_path):
        return jsonify({'error': '不能下载目录'}), 400
    
    directory = os.path.dirname(full_path)
    filename = os.path.basename(full_path)
    
    return send_from_directory(directory, filename, as_attachment=True)

@app.route('/helpDoc/api/files/view/<path:file_path>', methods=['GET'])
def view_file(file_path):
    """查看文件内容（用于文本和图片文件）"""
    full_path = os.path.join(ROOT_DIR, file_path)
    
    # 确保路径安全
    if not full_path.startswith(ROOT_DIR):
        return jsonify({'error': '访问被拒绝'}), 403
    
    if not os.path.exists(full_path):
        return jsonify({'error': '文件不存在'}), 404
    
    if os.path.isdir(full_path):
        return jsonify({'error': '不是文件'}), 400
    
    directory = os.path.dirname(full_path)
    filename = os.path.basename(full_path)
    
    return send_from_directory(directory, filename, as_attachment=False)

@app.route('/')
def root_redirect():
    """根路径重定向到带helpDoc前缀的路径"""
    return redirect(url_for('serve_static', path=''))

@app.route('/helpDoc/', defaults={'path': ''})
@app.route('/helpDoc/<path:path>')
def serve_static(path):
    """提供静态文件访问"""
    if not path:
        path = 'directory_browser.html'
    
    return send_from_directory('.', path)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5009, debug=True)
