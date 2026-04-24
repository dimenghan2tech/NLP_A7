# IE Streamlit Demo

一个用于课程实验展示的信息抽取 Web 应用，基于 `Streamlit` 构建，集成：

- 命名实体识别（NER）
- BIO 标注展示
- 关系抽取（Relation Extraction）
- 知识图谱可视化

该项目适合 NLP 初学者做课程作业演示，也方便后续继续替换为更强的中文模型或大模型接口。

## 项目结构

```text
.
├─ streamlit_app.py      # Streamlit 页面入口
├─ ie_core.py            # 信息抽取核心逻辑
├─ requirements.txt      # Python 依赖
├─ runtime.txt           # Python 版本
├─ .streamlit/config.toml
├─ README.md
├─ 实验报告.md
├─ app.py                # 旧版 HTTP 服务入口（保留）
└─ index.html            # 旧版页面（保留）
```

## 功能说明

### 1. 命名实体识别与 BIO 标注

- 输入中文或英文文本
- 高亮显示实体类别：`PER`、`ORG`、`LOC`
- 支持切换查看 BIO 序列

### 2. 关系抽取

- 抽取 `Subject - Predicate - Object`
- 当前支持示例关系：
  - `FOUNDER_OF`
  - `WORKS_FOR`
  - `LOCATED_IN`

### 3. 知识图谱可视化

- 将实体映射为图谱节点
- 将关系映射为图谱边
- 使用 Plotly + NetworkX 实现交互式图谱

## 当前分析方案

- 英文：`spaCy en_core_web_sm + dependency parsing`
- 中文：规则与模板抽取

说明：
当前英文部分已接入预训练模型，中文部分为了课程演示稳定性，先采用规则方式。后续可继续升级为 HanLP、transformers 或大模型 API。

## 本地运行

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动 Streamlit

```bash
streamlit run streamlit_app.py
```

默认访问地址：

```text
http://localhost:8501
```

## 部署到 Streamlit Community Cloud

上传到 GitHub 后，在 Streamlit Cloud 中：

1. 选择你的 GitHub 仓库
2. Main file path 填写 `streamlit_app.py`
3. Python 版本读取 `runtime.txt`
4. 依赖自动读取 `requirements.txt`

## GitHub 上传建议

建议保留以下核心文件：

- `streamlit_app.py`
- `ie_core.py`
- `requirements.txt`
- `runtime.txt`
- `.streamlit/config.toml`
- `README.md`
- `实验报告.md`

如果你只想保留 Streamlit 版本，也可以不提交旧版的：

- `app.py`
- `index.html`

## 适用场景

- NLP 课程实验
- 信息抽取基础演示
- 知识图谱入门展示
- Streamlit 小型课程项目
