import yaml
import re
from typing import Dict, List, NamedTuple
import sys
import os  # 添加os模块导入
import concurrent.futures
from pathlib import Path
import argparse

class Rule(NamedTuple):
    name: str
    pattern: str

def load_rules(yaml_file: str) -> List[Rule]:
    """从YAML文件加载规则"""
    with open(yaml_file, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)
    
    rules = []
    for group in data['rules']:
        for rule in group['rule']:
            if rule['loaded']:
                rules.append(Rule(
                    name=rule['name'],
                    pattern=rule['f_regex']
                ))
    return rules

def detect_sensitive_info(html_content: str, rules: List[Rule]) -> Dict[str, List[str]]:
    """检测HTML内容中的敏感信息"""
    print('开始执行本地模型检测...')
    results = {}
    
    for rule in rules:
        matches = re.finditer(rule.pattern, html_content)
        findings = []
        for match in matches:
            # 获取完整匹配文本
            found_text = match.group(0)
            findings.append(found_text.strip())
        
        if findings:
            results[rule.name] = findings
    
    return results

# def ai(content):
#     print('开始执行网络模型检测🤖...')
#     client = ZhipuAI(api_key="692fc08449d7e29a6313250cf126dca3.zqyBiW9PpyBJpujG")
#     content = f"我提供的html内容如下: {content}"

#     response = client.chat.completions.create(
#         model="glm-4-flash",
#         messages=[
#             {
#                 "role": "system",
#                 "content": "请扮演一个数据提取高级专家，在我提供的html中获取存在的敏感信息，转换为可读的文本内容" 
#             },
#             {
#                 "role": "user",
#                 "content": content
#             }
#         ],
#         top_p= 0.7,
#         temperature= 0.95,
#         max_tokens=1024,
#         tools = [{"type":"web_search","web_search":{"search_result":True}}],
#         # stream=True
#     )

#     return response.choices[0].message.content

# async def crawl(url):
#     async with AsyncWebCrawler(
#         verbose=True,
#         headless=True,
#         simulate_user=True,
#         override_navigator=True,
#         sleep_on_close=False,
#         magic=True,
#     ) as crawler:
#         result = await crawler.arun(
#             url=url,
#         )
#         return(result.html)
    
# async def crawl(url):
#     browser_cfg = BrowserConfig(
#     headless=True,
#     verbose=True,
#     )

#     run_cfg = CrawlerRunConfig(
#         simulate_user=True,
#         override_navigator=True,
#         magic=True,
#         cache_mode=CacheMode.BYPASS,
#         markdown_generator=DefaultMarkdownGenerator(),
#     )
#     async with AsyncWebCrawler(config=browser_cfg) as crawler:
#         result = await crawler.arun(
#             url=url,
#             config=run_cfg,
#         )
#         return(result.html)

def get_file_content(file_path: str) -> str:
    """读取文件内容"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        try:
            with open(file_path, 'r', encoding='gbk') as f:
                return f.read()
        except:
            return ""

def is_valid_file(file_path: str, max_file_size: int) -> bool:
    """检查文件是否需要扫描"""
    path = Path(file_path)
    
    try:
        if path.stat().st_size > max_file_size:
            return False
        return True
    except:
        return False

def process_file(file_path: str, rules: List[Rule]) -> tuple[str, Dict[str, List[str]]]:
    """处理单个文件"""
    print(f'正在扫描文件: {file_path}')
    content = get_file_content(file_path)
    if not content:
        return file_path, {}
    
    sensitive_info = detect_sensitive_info(content, rules)
    return file_path, sensitive_info

def scan_directory(directory: str, rules: List[Rule], max_file_size: int) -> Dict[str, Dict[str, List[str]]]:
    """并行扫描目录下的所有文件"""
    results = {}
    files_to_scan = []
    
    # 首先收集所有需要扫描的文件
    for root, _, files in os.walk(directory):
        for file in files:
            file_path = os.path.join(root, file)
            if is_valid_file(file_path, max_file_size):
                files_to_scan.append(file_path)
    
    # 使用线程池并行处理文件
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(32, os.cpu_count() * 4)) as executor:
        future_to_file = {
            executor.submit(process_file, file_path, rules): file_path 
            for file_path in files_to_scan
        }
        
        for future in concurrent.futures.as_completed(future_to_file):
            file_path, sensitive_info = future.result()
            if sensitive_info:
                results[file_path] = sensitive_info
                
    return results

def save_results(results: Dict[str, Dict[str, List[str]]], output_file: str):
    """将结果保存到文件"""
    with open(output_file, 'w', encoding='utf-8') as f:
        if results:
            f.write("发现的敏感信息:\n")
            for file_path, file_results in results.items():
                f.write(f"\n文件: {file_path}\n")
                for rule_name, findings in file_results.items():
                    f.write(f"\n  {rule_name}:\n")
                    for finding in findings:
                        f.write(f"    - {finding}\n")
        else:
            f.write("\n未发现敏感信息\n")

def main():
    parser = argparse.ArgumentParser(description='扫描目录中的敏感信息')
    parser.add_argument('-d', '--directory', default='.', help='要扫描的目录路径')
    parser.add_argument('-o', '--output', default='result.txt', help='输出文件路径 (默认: result.txt)')
    parser.add_argument('-s', '--max-size', type=float, default=10,
                        help='最大文件大小限制（MB）(默认: 10MB)')
    parser.add_argument('-p', '--pattern', default='hae.yaml',
                        help='规则文件路径 (默认: hae.yaml)')
    
    args = parser.parse_args()
    
    # 将MB转换为字节
    max_size_bytes = int(args.max_size * 1024 * 1024)
    
    # 检查规则文件是否存在
    if not os.path.exists(args.pattern):
        print(f"错误: 规则文件 '{args.pattern}' 不存在")
        sys.exit(1)
    
    # 加载规则
    rules = load_rules(args.pattern)
    
    # 扫描目录
    results = scan_directory(args.directory, rules, max_size_bytes)
    
    # 保存结果到文件
    save_results(results, args.output)
    print(f"\n扫描完成，结果已保存到: {args.output}")

if __name__ == "__main__":
    main()
