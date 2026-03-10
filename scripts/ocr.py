#!/usr/bin/env python3
"""
李进OCR大法 - PDF扫描件OCR识别工具
基于MinerU API，支持单文件和批量处理
"""
import os
import sys
sys.stdout.reconfigure(line_buffering=True)

import base64
import json
import time
import logging
import zipfile
import requests
import shutil
from datetime import datetime
from pathlib import Path

# API配置
API_TOKEN = "eyJ0eXBlIjoiSldUIiwiYWxnIjoiSFM1MTIifQ.eyJqdGkiOiI0OTEwMDk4MCIsInJvbCI6IlJPTEVfUkVHSVNURVIiLCJpc3MiOiJPcGVuWExhYiIsImlhdCI6MTc3MjI4NjYyOSwiY2xpZW50SWQiOiJsa3pkeDU3bnZ5MjJqa3BxOXgydyIsInBob25lIjoiIiwib3BlbklkIjpudWxsLCJ1dWlkIjoiM2ZkNTViOTMtYzg1YS00ODVmLTgzNjMtOGZjN2ZjN2MwYTJmIiwiZW1haWwiOiIiLCJleHAiOjE3ODAwNjI2Mjl9.hOKMI0s6xbEBImrYvBKzk6Iq_knQp678qTV-WclE8N5KGyJn3-i1dSsYfEWs5o2AJMWPb2Mt2zZflqoRSs_kXA"
BASE_URL = "https://mineru.net/api/v4"
OUTPUT_DIR = os.path.expanduser("~/Documents/OCR_Output")

# 配置日志
LOG_FILE = os.path.expanduser("~/.openclaw/workspace/lijin_ocr.log")
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, mode='w'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def check_token_validity():
    """检查API Token有效期"""
    try:
        parts = API_TOKEN.split('.')
        if len(parts) != 3:
            return None, None
        
        payload_b64 = parts[1]
        padding = 4 - len(payload_b64) % 4
        if padding != 4:
            payload_b64 += '=' * padding
        
        payload = json.loads(base64.b64decode(payload_b64))
        exp_timestamp = payload.get('exp', 0)
        exp_date = datetime.fromtimestamp(exp_timestamp)
        now = datetime.now()
        remaining_days = (exp_date - now).days
        
        return remaining_days, exp_date.strftime('%Y-%m-%d')
    except Exception as e:
        logger.error(f"Token解析失败: {e}")
        return None, None

def print_welcome():
    """打印欢迎信息和Token状态"""
    remaining_days, exp_date = check_token_validity()
    
    print("="*60)
    print("🦐 李进OCR大法")
    print("="*60)
    print()
    print("我可以帮你对PDF扫描件进行OCR识别并导出为Word文档，支持两种模式：")
    print()
    print("**单文件模式**：直接把PDF文件路径发给我即可。")
    print()
    print("**批量模式**：把包含多个PDF的文件夹路径发给我，")
    print("我会自动扫描文件夹中所有符合要求的PDF并批量处理。")
    print()
    print("文件要求：每个PDF大小 < 200MB，页数 < 600页。")
    print()
    
    if remaining_days is not None:
        if remaining_days <= 0:
            print("❌ API Token已过期！")
            print("请前往 https://mineru.net/apiManage/token 重新申请Token，")
            print("然后更新此脚本中的API_TOKEN变量。")
            return False
        else:
            print(f"API有效期还剩 **{remaining_days}天**（{exp_date}到期）。")
            print("到期后请前往 https://mineru.net/apiManage/token 重新申请Token，")
            print("然后更新此脚本中的API_TOKEN变量即可。")
    
    print("="*60)
    return True

def check_pypdf2():
    """检查并提示安装PyPDF2"""
    try:
        from PyPDF2 import PdfReader
        return True
    except ImportError:
        print("❌ 请先安装 PyPDF2: pip3 install PyPDF2")
        return False

def get_headers():
    return {"Authorization": f"Bearer {API_TOKEN}", "Content-Type": "application/json"}

def scan_pdfs(path):
    """扫描PDF文件"""
    from PyPDF2 import PdfReader
    
    if os.path.isfile(path) and path.lower().endswith('.pdf'):
        paths = [path]
    elif os.path.isdir(path):
        paths = []
        for root, dirs, files in os.walk(path):
            for file in files:
                if file.lower().endswith('.pdf'):
                    paths.append(os.path.join(root, file))
    else:
        raise ValueError(f"无效路径: {path}")
    
    if not paths:
        raise ValueError("未找到PDF文件")
    
    logger.info(f"📁 扫描到 {len(paths)} 个PDF文件")
    
    valid_files = []
    invalid_files = []
    
    print(f"\n📄 找到 {len(paths)} 个PDF文件:\n")
    
    for pdf_path in paths:
        try:
            file_size = os.path.getsize(pdf_path)
            file_size_mb = file_size / (1024 * 1024)
            
            reader = PdfReader(pdf_path)
            num_pages = len(reader.pages)
            
            filename = os.path.basename(pdf_path)
            
            size_ok = file_size_mb < 200
            pages_ok = num_pages < 600
            
            if size_ok and pages_ok:
                valid_files.append({
                    'path': pdf_path,
                    'name': filename,
                    'size_mb': file_size_mb,
                    'pages': num_pages
                })
                print(f"✅ {filename}")
                print(f"   大小: {file_size_mb:.2f}MB | 页数: {num_pages}页")
            else:
                reasons = []
                if not size_ok:
                    reasons.append(f"大小超限({file_size_mb:.1f}MB > 200MB)")
                if not pages_ok:
                    reasons.append(f"页数超限({num_pages}页 > 600页)")
                invalid_files.append({'name': filename, 'reason': ', '.join(reasons)})
                print(f"❌ {filename}")
                print(f"   {', '.join(reasons)}")
                
        except Exception as e:
            logger.error(f"❌ 读取失败: {pdf_path} - {e}")
            print(f"❌ {os.path.basename(pdf_path)} - 读取失败: {e}")
    
    print()
    if not valid_files:
        raise ValueError("没有符合要求的PDF文件")
    
    logger.info(f"✅ {len(valid_files)} 个文件通过预检")
    if invalid_files:
        logger.warning(f"⚠️ {len(invalid_files)} 个文件被跳过")
    
    return valid_files

def step1_apply_upload_urls(files):
    """申请上传链接"""
    logger.info("Step 1: 申请上传链接...")
    
    url = f"{BASE_URL}/file-urls/batch"
    payload = {
        "files": [{"name": f["name"], "is_ocr": True} for f in files],
        "model_version": "vlm",
        "extra_formats": ["docx"],
        "enable_formula": True,
        "enable_table": True,
        "language": "ch"
    }
    
    resp = requests.post(url, json=payload, headers=get_headers())
    resp.raise_for_status()
    data = resp.json()
    
    if data.get("code") != 0:
        raise Exception(f"API错误: {data.get('message')}")
    
    result = data["data"]
    batch_id = result["batch_id"]
    file_urls = result["file_urls"]
    
    logger.info(f"✅ 获取上传链接成功, batch_id: {batch_id}")
    return batch_id, file_urls

def step2_upload_files(files, file_urls):
    """上传PDF文件"""
    logger.info("Step 2: 上传PDF文件...")
    
    for i, file_info in enumerate(files):
        file_path = file_info["path"]
        upload_url = file_urls[i]
        
        logger.info(f"上传 {file_info['name']}...")
        with open(file_path, 'rb') as f:
            resp = requests.put(upload_url, data=f)
            resp.raise_for_status()
        logger.info(f"✅ {file_info['name']} 上传完成")

def step3_poll_results(batch_id, files):
    """轮询处理结果"""
    logger.info("Step 3: 轮询处理结果...")
    
    url = f"{BASE_URL}/extract-results/batch/{batch_id}"
    max_wait = 15 * 60
    start_time = time.time()
    
    while time.time() - start_time < max_wait:
        resp = requests.get(url, headers=get_headers())
        resp.raise_for_status()
        data = resp.json()
        
        if data.get("code") != 0:
            raise Exception(f"API错误: {data.get('message')}")
        
        results = data["data"]["extract_result"]
        all_done = True
        
        for i, result in enumerate(results):
            state = result["state"]
            name = files[i]["name"]
            pages = result.get("page_size", 0)
            processed = result.get("processed_pages", 0)
            
            if state == "done":
                logger.info(f"✅ {name}: 完成 ({pages}页)")
                print(f"✅ {name}: 完成 ({pages}页)")
            elif state == "failed":
                logger.error(f"❌ {name}: 失败 - {result.get('error', '未知错误')}")
                print(f"❌ {name}: 失败")
            else:
                all_done = False
                logger.info(f"⏳ {name}: 处理中 {processed}/{pages}页")
                print(f"⏳ {name}: 处理中 {processed}/{pages}页")
        
        if all_done:
            return results
        
        time.sleep(10)
    
    raise TimeoutError("处理超时（15分钟）")

def step4_download_and_extract(results, files):
    """下载并解压结果"""
    logger.info("Step 4: 下载并解压结果...")
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_files = []
    failed_files = []
    
    for i, result in enumerate(results):
        file_name = files[i]["name"]
        base_name = os.path.splitext(file_name)[0]
        
        if result["state"] != "done":
            failed_files.append({
                'name': file_name,
                'reason': result.get('error', '未知错误')
            })
            continue
        
        zip_url = result["full_zip_url"]
        
        logger.info(f"下载 {file_name} 的结果...")
        
        # 下载zip
        resp = requests.get(zip_url)
        resp.raise_for_status()
        
        zip_path = f"/tmp/{base_name}.zip"
        with open(zip_path, 'wb') as f:
            f.write(resp.content)
        
        # 解压
        extract_dir = f"/tmp/{base_name}_extracted"
        os.makedirs(extract_dir, exist_ok=True)
        
        with zipfile.ZipFile(zip_path, 'r') as z:
            z.extractall(extract_dir)
        
        # 查找docx文件
        docx_files = list(Path(extract_dir).rglob("*.docx"))
        if docx_files:
            docx_path = docx_files[0]
            output_path = os.path.join(OUTPUT_DIR, f"{base_name}.docx")
            shutil.copy2(docx_path, output_path)
            output_files.append(output_path)
            logger.info(f"✅ 已保存: {output_path}")
        else:
            failed_files.append({'name': file_name, 'reason': '未找到docx文件'})
        
        # 清理临时文件
        os.remove(zip_path)
        shutil.rmtree(extract_dir)
    
    return output_files, failed_files

def main():
    # 打印欢迎信息并检查Token
    if not print_welcome():
        sys.exit(1)
    
    # 检查依赖
    if not check_pypdf2():
        sys.exit(1)
    
    # 获取输入路径
    if len(sys.argv) < 2:
        print("\n用法: python ocr.py <PDF文件路径或文件夹路径>")
        print("\n示例:")
        print("  python ocr.py /Users/xxx/Desktop/book.pdf")
        print("  python ocr.py /Users/xxx/Desktop/books/")
        sys.exit(1)
    
    input_path = sys.argv[1]
    
    try:
        # 扫描PDF文件
        print(f"\n📁 扫描: {input_path}")
        files = scan_pdfs(input_path)
        print(f"\n✅ 共 {len(files)} 个文件待处理\n")
        
        # Step 1: 申请上传链接
        batch_id, file_urls = step1_apply_upload_urls(files)
        
        # Step 2: 上传文件
        step2_upload_files(files, file_urls)
        
        # Step 3: 轮询结果
        print("\n⏳ 开始OCR处理，请耐心等待...")
        results = step3_poll_results(batch_id, files)
        
        # Step 4: 下载并解压
        output_files, failed_files = step4_download_and_extract(results, files)
        
        # 完成报告
        print("\n" + "="*60)
        print("✅ OCR处理完成!")
        print("="*60)
        print(f"\n📁 输出目录: {OUTPUT_DIR}")
        print(f"\n📄 成功文件 ({len(output_files)}个):")
        for f in output_files:
            print(f"   {os.path.basename(f)}")
        
        if failed_files:
            print(f"\n❌ 失败文件 ({len(failed_files)}个):")
            for f in failed_files:
                print(f"   {f['name']}: {f['reason']}")
        
        print("="*60)
        
    except Exception as e:
        logger.error(f"❌ 处理失败: {e}", exc_info=True)
        print(f"\n❌ 处理失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
