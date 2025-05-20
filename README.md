# InfoLeak 敏感信息检测工具

InfoLeak 是一个用于检测文件和目录中敏感信息的命令行工具。它可以并行扫描多个文件，支持自定义规则，并能够生成详细的检测报告。

## 更新

- 更新hae.yaml 解决无法匹配yaml中部分a: b 类型敏感信息的bug

## 功能特点

- 支持多文件并行扫描
- 自定义规则配置（YAML格式）
- 可配置文件大小限制
- 支持 UTF-8 和 GBK 编码
- 多线程处理提高扫描效率
- 生成可读性强的检测报告

## 安装依赖

```bash
pip install pyyaml
```

## 使用方法

### 基本用法

```bash
python infoleak.py -d /path/to/scan
```

### 完整参数说明

```bash
python infoleak.py [-h] [-d DIRECTORY] [-o OUTPUT] [-s MAX_SIZE] [-p PATTERN]
```

参数说明：
- `-d, --directory`：指定要扫描的目录路径（默认：当前目录）
- `-o, --output`：指定结果输出文件路径（默认：result.txt）
- `-s, --max-size`：设置最大文件大小限制，单位为MB（默认：10MB）
- `-p, --pattern`：指定规则文件路径（默认：hae.yaml）
- `-h, --help`：显示帮助信息

### 使用示例

1. 扫描当前目录：
```bash
python infoleak.py
```

2. 扫描指定目录并自定义输出文件：
```bash
python infoleak.py -d /path/to/scan -o scan_results.txt
```

3. 设置最大文件大小限制为 5MB：
```bash
python infoleak.py -d /path/to/scan -s 5
```

4. 使用自定义规则文件：
```bash
python infoleak.py -d /path/to/scan -p custom_rules.yaml
```

## 规则配置

规则文件使用 YAML 格式，结构如下：

```yaml
rules:
  - rule:
      - name: "规则名称"
        f_regex: "正则表达式模式"
        loaded: true
```

### 规则文件示例

```yaml
rules:
  - rule:
      - name: "邮箱地址"
        f_regex: "[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}"
        loaded: true
      - name: "手机号码"
        f_regex: "1[3-9]\\d{9}"
        loaded: true
```

### 示例

> 测试了下本地的小程序

```shell
python3 infoleak.py -d /Users/xrd/Library/Containers/com.tencent.xinWeChat/Data/.wxapplet/packages/xxxxx/123/__APP__
```

![CleanShot2025-03-25at17.13.11@2x](./assets/CleanShot2025-03-25at17.13.11@2x.png)
