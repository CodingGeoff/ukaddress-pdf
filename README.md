# ukaddress — 英国地址检测样例项目

一个零依赖的 Python 样例库，演示如何在自由文本里**检测英国地址**，并把它拆成结构化字段。

- **邮编校验**：按英国邮编的位置规则和 124 个邮编区域校验、规范化、拆解
- **地址解析**：把一条地址拆成 单元 / 建筑名 / 门牌号 / 街道 / 片区 / 城镇 / 郡 / 邮编 / 国家
- **文本检测**：在邮件、聊天记录、表单等文本中定位地址，返回起止位置和置信度
- **脱敏**：把检测到的地址替换成占位符
- **命令行**：`ukaddress detect | parse | postcode`


## PDF 网页工具：澳洲地址 → 英国地址

`web/` 是一个可部署到 GitHub Pages 的纯前端工具。在线地址：<https://codinggeoff.github.io/ukaddress-pdf/>。

- 上传或拖放文本型 PDF，在浏览器本地识别澳洲地址，文件不上传服务器。
- 支持澳洲 8 个州及领地的缩写/全称，并校验州与四位邮编的数字范围。
- 支持单行、多行、Unit/Level、PO Box、GPO Box、Locked Bag 等常见写法。
- 逐条显示原文、页码、置信度和替换预览，可取消勾选或统一使用自定义英国地址。
- 导出时把页面栅格化后再写入新地址，避免旧地址残留在隐藏文本层。
- 默认替换为**格式合法的合成英国示例地址**，不保证真实存在或可投递。

```bash
cd web
npm ci --legacy-peer-deps
npm run dev                 # 本地开发
npm test                    # 前端单元测试
npx playwright install chromium
npm run test:e2e            # 真实浏览器上传、替换、下载并回读 PDF
npm run build               # 输出 web/dist
```

限制：当前不直接 OCR 纯扫描件；复杂表格、多栏排版、缺少州名或邮编的地址需要人工核对。导出 PDF 的其他文字也会因栅格化而不可选择。

## 目录结构

```
├── pyproject.toml
├── src/ukaddress/
│   ├── data.py        参考数据：邮编区域、街道类型词、郡、主要城镇…
│   ├── postcode.py    邮编校验与文本提取
│   ├── parser.py      单条地址解析
│   ├── detector.py    文本地址检测与打分
│   └── cli.py         命令行
├── examples/          demo.py 与 sample.txt
├── web/               PDF 上传、澳洲地址识别与替换的静态网站
└── tests/             Python pytest 测试（186 项）
```

## 安装与运行

需要 Python 3.10+。

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

.venv/bin/python examples/demo.py      # 演示
.venv/bin/python -m pytest             # 测试
```

## 快速开始

### 检测文本中的地址

```python
from ukaddress import detect_addresses

text = "Please send the parcel to 10 Downing Street, London SW1A 2AA by Friday."
for match in detect_addresses(text):
    print(match.text)                 # 10 Downing Street, London SW1A 2AA
    print(match.start, match.end)     # 26 60
    print(match.confidence)           # 0.95
    print(match.address.street)       # Downing Street
    print(match.address.to_dict())
```

多行地址块、中英混排、没有逗号的写法都支持：

```python
detect_addresses("Ship to:\nFlat 2\n221B Baker Street\nLondon\nNW1 6XE\nUnited Kingdom")
detect_addresses("请把合同寄到10 Downing Street, London SW1A 2AA，谢谢。")
detect_addresses("Send to 10 Downing Street London SW1A 2AA")
```

常用选项：

```python
detect_addresses(text, min_confidence=0.8)       # 只要完整地址
detect_addresses(text, require_postcode=False)   # 额外返回没有邮编的“门牌 + 街道”
contains_uk_address(text)                        # 布尔判断，默认阈值 0.6
redact_addresses(text)                           # "Send to [UK_ADDRESS] today."
```

### 解析单条地址

```python
from ukaddress import parse_address

address = parse_address("Flat 3, 12 Hill Street, Mayfair, London W1J 5LS, UK")
address.sub_building     # 'Flat 3'
address.building_number  # '12'
address.street           # 'Hill Street'
address.locality         # 'Mayfair'
address.town             # 'London'
str(address.postcode)    # 'W1J 5LS'
address.country          # 'United Kingdom'
address.is_complete      # True
address.lines()          # 信封格式的地址行
```

### 校验邮编

```python
from ukaddress import is_valid_postcode, normalise_postcode, parse_postcode

is_valid_postcode("sw1a2aa")        # True
normalise_postcode("sw1a2aa")       # 'SW1A 2AA'

postcode = parse_postcode("EH1 2NG")
postcode.outward, postcode.inward   # ('EH1', '2NG')
postcode.area_name                  # 'Edinburgh'
postcode.nation                     # 'Scotland'
```

### 命令行

```bash
ukaddress detect "Send to 10 Downing Street, London SW1A 2AA today"
ukaddress detect --file examples/sample.txt --min-confidence 0.8 --json
cat letter.txt | ukaddress detect --redact
ukaddress parse "Flat 3, 12 Hill Street, Mayfair, London W1J 5LS"
ukaddress postcode "ch5 1aa"
```

退出码：`detect` 找到地址为 0、未找到为 1；`postcode` 合法为 0、非法为 1。
未安装时可用 `PYTHONPATH=src python -m ukaddress ...`。

## 检测原理

1. **邮编作锚点**。英国邮编结构严格，误报率低。先用正则找候选，再逐条校验：
   - 结构为 `A9 9AA`、`A99 9AA`、`AA9 9AA`、`AA99 9AA`、`A9A 9AA`、`AA9A 9AA` 之一
   - 区域码必须在 124 个邮编区域内（含 Jersey、Guernsey、Isle of Man）
   - 带字母后缀的分区（如 `SW1A`、`W1J`）只出现在伦敦区域，且后缀字母有限定
   - 内向码的两个字母不含 `C I K M O V`
   - 特例 `GIR 0AA`
2. **向前回溯**。以逗号、换行切分邮编之前的文本，从后往前逐段判断是否像地址行
   （门牌 + 街道、`Flat 2`、建筑名、城镇名…）。遇到句号、冒号、空行、引号等边界即停止；
   如果某一段是普通句子，只截取句尾像地址的部分（`send it to 10 Downing Street`）。
3. **向后扩展**。邮编后紧跟的 `UK`、`United Kingdom`、`Scotland` 等并入地址。
4. **解析并打分**。把截取到的片段交给解析器，再按命中的信号累加置信度。

### 置信度

| 信号 | 含义 | 分值 |
| --- | --- | --- |
| `postcode` | 含合法邮编 | 0.45 |
| `postcode_canonical` | 邮编为标准写法（大写、中间一个空格） | 0.05 |
| `numbered_street` | 门牌号 + 街道 | 0.25 |
| `premise` | 仅有街道、建筑名或邮政信箱（与上一项二选一） | 0.15 |
| `town` | 有城镇 | 0.15 |
| `known_place` | 城镇在主要城镇表中，或识别出郡 | 0.05 |
| `extra_detail` | 有国家或单元/楼层 | 0.05 |

参考值：完整地址 0.85–1.0，“城镇 + 邮编”约 0.7，只有邮编 0.45–0.5，
没有邮编的街道地址 0.25–0.5。每个结果的 `signals` 字段列出了命中的信号。

## 测试

```bash
.venv/bin/python -m pytest -v
cd web && npm test && npm run test:e2e
```

当前测试合计：Python 186 项、前端单元测试 40 项、浏览器端到端测试 3 项。GitHub Actions 只有在全部测试通过后才部署 Pages。

| 文件 | 覆盖内容 |
| --- | --- |
| `tests/test_postcode.py` | 合法/非法邮编、规范化、各字段、所属地区、全部 124 个区域、文本提取与位置、形似邮编的干扰项 |
| `tests/test_parser.py` | 单行/多行/无逗号地址、单元与楼层、建筑名、郡与国家的各种写法、`St` 的歧义、空输入 |
| `tests/test_detector.py` | 句中地址、多行地址块、多个地址、中英混排、CRLF、误报样例、置信度排序、阈值过滤、无邮编模式、脱敏、位置一致性 |
| `tests/test_cli.py` | 三个子命令、JSON 输出、文件与标准输入、退出码、`python -m ukaddress` |

## 局限

这是基于规则的样例，不是地址库查询：

- 邮编只做**格式**校验，无法判断某个邮编是否真实存在、是否仍在使用，
  也不校验街道和邮编是否对应。需要这类保证时应接入 Royal Mail PAF 或 ONS 邮编数据。
- `nation` 按邮编区域推断。`CH`、`DG`、`HR`、`LD`、`NP`、`SY`、`TD` 等区域跨越边界，
  结果只是近似值（`is_cross_border` 会标出）。Jersey、Guernsey、Isle of Man 使用英国邮编体系，
  但属于皇家属地而非英国本土。
- 回溯依赖首字母大写来区分地址和普通文字。全小写文本只能识别
  “门牌 + 街道类型词”和已知城镇；整段首字母大写的标题式文本可能多截或少截。
- 不含门牌号的地址开头靠建筑关键词（House、Cottage、Castle…）判断，
  没有关键词的建筑名可能被当作片区，或在句子里被漏掉。
- 没有逗号时，街道和城镇的切分依赖街道类型词和内置的主要城镇表，冷门地名可能切错。
- 军邮（BFPO）、海外领地邮编（如 `GX11 1AA`）不在支持范围内。
