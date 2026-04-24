import html
from typing import Dict, Optional

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ie_core import ENTITY_COLORS, extract


st.set_page_config(
    page_title="信息抽取实验平台",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)


SAMPLES = {
    "英文简单句": "Steve Jobs founded Apple in California. Later, Tim Cook leads Apple.",
    "嵌套实体挑战": "University of California, Los Angeles is located in Los Angeles.",
    "中文商业句": "马化腾创立了腾讯，腾讯位于深圳。李雷在腾讯工作。",
    "复杂新闻句": "Sam Altman leads OpenAI in California. OpenAI works with Microsoft.",
}


def inject_css():
    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at top left, rgba(191, 219, 254, 0.55), transparent 26%),
                radial-gradient(circle at top right, rgba(167, 243, 208, 0.42), transparent 24%),
                linear-gradient(180deg, #f7fbff 0%, #f8fafc 38%, #ffffff 100%);
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #f8fbff 0%, #eef6ff 100%);
            border-right: 1px solid #dbe7f5;
        }
        .hero {
            padding: 1.5rem 1.65rem;
            border-radius: 24px;
            background: linear-gradient(135deg, #0f172a 0%, #1d4ed8 62%, #38bdf8 100%);
            color: white;
            box-shadow: 0 20px 45px rgba(15, 23, 42, 0.16);
            margin-bottom: 1rem;
        }
        .hero h1 {
            margin: 0 0 0.5rem 0;
            font-size: 2.05rem;
            letter-spacing: 0.01em;
        }
        .hero p {
            margin: 0;
            line-height: 1.8;
            font-size: 1rem;
            opacity: 0.94;
        }
        .section-card {
            background: rgba(255, 255, 255, 0.92);
            border: 1px solid #e2e8f0;
            border-radius: 22px;
            padding: 1.1rem 1.15rem;
            box-shadow: 0 12px 28px rgba(15, 23, 42, 0.06);
            margin-bottom: 1rem;
        }
        .section-title {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.8rem;
            margin-bottom: 0.8rem;
        }
        .section-title h3 {
            margin: 0;
            font-size: 1.08rem;
            color: #0f172a;
        }
        .badge {
            display: inline-block;
            padding: 0.28rem 0.68rem;
            border-radius: 999px;
            background: #eff6ff;
            border: 1px solid #bfdbfe;
            color: #1d4ed8;
            font-size: 0.78rem;
            font-weight: 700;
        }
        .metric-box {
            padding: 0.95rem 1rem;
            border-radius: 18px;
            background: rgba(255, 255, 255, 0.9);
            border: 1px solid #dbeafe;
            box-shadow: 0 10px 22px rgba(59, 130, 246, 0.08);
            text-align: center;
        }
        .metric-box .label {
            color: #64748b;
            font-size: 0.86rem;
            margin-bottom: 0.25rem;
        }
        .metric-box .value {
            color: #0f172a;
            font-size: 1.5rem;
            font-weight: 800;
        }
        .step-box {
            padding: 0.95rem 1rem;
            border-radius: 16px;
            background: #ffffff;
            border: 1px solid #dbeafe;
            margin-bottom: 0.85rem;
        }
        .step-box strong {
            color: #0f172a;
        }
        .step-box p {
            margin: 0.35rem 0 0 0;
            color: #64748b;
            line-height: 1.65;
            font-size: 0.92rem;
        }
        .entity {
            display: inline-block;
            margin: 0.12rem 0.16rem;
            padding: 0.2rem 0.52rem;
            border-radius: 0.62rem;
            font-weight: 700;
            border: 1px solid rgba(255,255,255,0.75);
            box-shadow: inset 0 0 0 1px rgba(255,255,255,0.25);
        }
        .result-box {
            padding: 1rem 1.05rem;
            border-radius: 16px;
            background: #f8fafc;
            border: 1px dashed #cbd5e1;
            line-height: 1.95;
            min-height: 150px;
        }
        .bio-box {
            padding: 1rem 1.05rem;
            border-radius: 16px;
            background: #f8fafc;
            border: 1px dashed #cbd5e1;
            font-family: Consolas, Monaco, monospace;
            white-space: pre-wrap;
            line-height: 1.8;
            min-height: 150px;
        }
        .hint {
            color: #64748b;
            font-size: 0.94rem;
            line-height: 1.75;
        }
        .soft-note {
            padding: 0.95rem 1rem;
            border-radius: 16px;
            background: linear-gradient(135deg, #eff6ff, #f8fafc);
            border: 1px solid #dbeafe;
            color: #334155;
            font-size: 0.92rem;
            line-height: 1.75;
        }
        .legend {
            display: flex;
            gap: 0.8rem;
            flex-wrap: wrap;
            margin-top: 0.85rem;
        }
        .legend-item {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            color: #64748b;
            font-size: 0.86rem;
        }
        .swatch {
            width: 0.72rem;
            height: 0.72rem;
            border-radius: 999px;
            display: inline-block;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero():
    st.markdown(
        """
        <div class="hero">
          <h1>信息抽取实验平台</h1>
          <p>这是一个面向初学者的 Streamlit 实验页面。你可以输入中文或英文文本，依次观察命名实体识别、BIO 标注、
          关系抽取，以及知识图谱如何把线性文本转换成结构化结果。</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metrics(result: Dict):
    cols = st.columns(4)
    values = [
        ("实体数量", result["analysis"]["entity_count"]),
        ("关系数量", result["analysis"]["relation_count"]),
        ("Token 数量", result["analysis"]["token_count"]),
        ("当前语言", result["language"].upper()),
    ]
    for col, (label, value) in zip(cols, values):
        col.markdown(
            f"""
            <div class="metric-box">
              <div class="label">{label}</div>
              <div class="value">{value}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_highlight(result: Dict) -> str:
    text = result["text"]
    entities = result["entities"]
    cursor = 0
    chunks = []

    for entity in entities:
        chunks.append(html.escape(text[cursor:entity["start"]]))
        color = ENTITY_COLORS.get(entity["label"], "#64748b")
        bg = f"{color}22"
        chunks.append(
            f'<span class="entity" style="background:{bg}; color:{color};">'
            f'{html.escape(entity["text"])} [{entity["label"]}]'
            f"</span>"
        )
        cursor = entity["end"]

    chunks.append(html.escape(text[cursor:]))
    return "".join(chunks) if entities else "未识别到实体。"


def render_bio(result: Dict) -> str:
    return "\n".join(f"{item['token']:<12} -> {item['tag']}" for item in result["bio"])


def build_kg_figure(result: Dict) -> Optional[go.Figure]:
    graph = result["graph"]
    if not graph["nodes"]:
        return None

    g = nx.DiGraph()
    for node in graph["nodes"]:
        g.add_node(node["id"], **node)
    for edge in graph["edges"]:
        g.add_edge(edge["source"], edge["target"], label=edge["label"])

    pos = nx.spring_layout(g, seed=7, k=1.25)

    edge_x = []
    edge_y = []
    for source, target in g.edges():
        x0, y0 = pos[source]
        x1, y1 = pos[target]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        line=dict(width=1.8, color="#94a3b8"),
        hoverinfo="none",
        mode="lines",
    )

    node_x = []
    node_y = []
    node_text = []
    node_color = []
    node_size = []
    node_labels = []
    for _, attrs in g.nodes(data=True):
        x, y = pos[attrs["id"]]
        node_x.append(x)
        node_y.append(y)
        node_text.append(f"{attrs['label']} ({attrs['type']})")
        node_color.append(attrs["color"])
        node_size.append(attrs["size"])
        node_labels.append(attrs["label"])

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=node_labels,
        textposition="bottom center",
        hovertext=node_text,
        hoverinfo="text",
        marker=dict(size=node_size, color=node_color, line=dict(color="white", width=2)),
    )

    annotations = []
    for source, target, attrs in g.edges(data=True):
        x0, y0 = pos[source]
        x1, y1 = pos[target]
        annotations.append(
            dict(
                x=(x0 + x1) / 2,
                y=(y0 + y1) / 2,
                text=attrs["label"],
                showarrow=False,
                font=dict(size=12, color="#334155"),
                bgcolor="rgba(255,255,255,0.82)",
                bordercolor="#e2e8f0",
                borderwidth=1,
            )
        )

    fig = go.Figure(data=[edge_trace, node_trace])
    fig.update_layout(
        margin=dict(l=10, r=10, t=10, b=10),
        height=470,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=False, zeroline=False, visible=False),
        yaxis=dict(showgrid=False, zeroline=False, visible=False),
        annotations=annotations,
        dragmode="pan",
    )
    return fig


inject_css()
render_hero()

with st.sidebar:
    st.header("实验导航")
    st.markdown(
        """
        <div class="step-box">
          <strong>第 1 步：选择或输入文本</strong>
          <p>可以直接使用示例，也可以粘贴自己的中文或英文句子。</p>
        </div>
        <div class="step-box">
          <strong>第 2 步：点击开始抽取</strong>
          <p>先看实体高亮，再切换到底层 BIO 序列，对照边界变化。</p>
        </div>
        <div class="step-box">
          <strong>第 3 步：观察关系与图谱</strong>
          <p>把 Subject、Predicate、Object 与知识图谱中的节点和边联系起来。</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    sample_name = st.selectbox("选择示例文本", list(SAMPLES.keys()))
    use_bio = st.checkbox("查看底层 BIO 标注", value=False)
    if st.button("载入示例", use_container_width=True):
        st.session_state["input_text"] = SAMPLES[sample_name]
    st.markdown(
        """
        <div class="soft-note">
          推荐演示顺序：<br>
          1. 英文简单句<br>
          2. 中文商业句<br>
          3. 嵌套实体挑战
        </div>
        """,
        unsafe_allow_html=True,
    )


default_text = st.session_state.get("input_text", SAMPLES["英文简单句"])
input_text = st.text_area(
    "输入中文或英文文本",
    value=default_text,
    height=185,
    key="input_text",
    placeholder="请输入要进行信息抽取的文本",
)

run = st.button("开始抽取", type="primary", use_container_width=True)

if run or "latest_result" not in st.session_state:
    cleaned = input_text.strip()
    if cleaned:
        st.session_state["latest_result"] = extract(cleaned)

result = st.session_state.get("latest_result")

if result:
    render_metrics(result)
    st.write("")

    left, right = st.columns([1.06, 0.94])

    with left:
        st.markdown(
            """
            <div class="section-card">
              <div class="section-title">
                <h3>模块 1：命名实体识别与 BIO 标注</h3>
                <span class="badge">适合先观察</span>
              </div>
            """,
            unsafe_allow_html=True,
        )
        if use_bio:
            st.markdown(f'<div class="bio-box">{render_bio(result)}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="result-box">{render_highlight(result)}</div>', unsafe_allow_html=True)
            st.markdown(
                """
                <div class="legend">
                  <span class="legend-item"><i class="swatch" style="background:#f97316"></i>Person</span>
                  <span class="legend-item"><i class="swatch" style="background:#2563eb"></i>Organization</span>
                  <span class="legend-item"><i class="swatch" style="background:#16a34a"></i>Location</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown(
            f"""
            <div class="soft-note" style="margin-top:0.9rem;">
              提示：{result['notes']['nested_hint']}<br>
              当前分析引擎：{result['analysis']['engine']}<br>
              引擎说明：{result['notes']['engine_note']}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(
            """
            <div class="section-card">
              <div class="section-title">
                <h3>模块 2：关系抽取结果</h3>
                <span class="badge">SPO 结构</span>
              </div>
            """,
            unsafe_allow_html=True,
        )
        relation_df = pd.DataFrame(result["relations"])
        if relation_df.empty:
            st.info("当前文本未抽取到显式关系。可以尝试输入 founded、located in、创立了、位于 等更明显的关系句式。")
        else:
            relation_df = relation_df.rename(
                columns={
                    "source": "Subject",
                    "relation": "Predicate",
                    "target": "Object",
                    "source_kind": "Extractor",
                }
            )
            st.dataframe(relation_df, use_container_width=True, hide_index=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown(
            """
            <div class="section-card">
              <div class="section-title">
                <h3>模块 3：知识图谱可视化</h3>
                <span class="badge">拖拽与缩放</span>
              </div>
            """,
            unsafe_allow_html=True,
        )
        figure = build_kg_figure(result)
        if figure is None:
            st.info("暂无可视化节点。")
        else:
            st.plotly_chart(figure, use_container_width=True, config={"scrollZoom": True})
        st.markdown(
            """
            <div class="hint">
              图谱中，不同颜色代表不同实体类别；边上的标签表示实体间的语义关系。
              鼠标可以拖动图谱，也可以滚轮缩放。
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(
            """
            <div class="section-card">
              <div class="section-title">
                <h3>实体明细表</h3>
                <span class="badge">便于核对</span>
              </div>
            """,
            unsafe_allow_html=True,
        )
        entity_df = pd.DataFrame(result["entities"])
        if entity_df.empty:
            st.info("暂无实体结果。")
        else:
            entity_df = entity_df.rename(
                columns={
                    "text": "Entity",
                    "label": "Type",
                    "start": "Start",
                    "end": "End",
                    "source": "Extractor",
                }
            )
            st.dataframe(entity_df, use_container_width=True, hide_index=True)
        st.markdown("</div>", unsafe_allow_html=True)
