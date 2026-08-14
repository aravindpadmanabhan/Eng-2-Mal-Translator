"""Streamlit dashboard for English–Malayalam MT and information extraction."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from nlpa_a2 import NLPipeline
from nlpa_a2.export import to_csv_zip, to_json
from nlpa_a2.translation import IndicTrans2Translator
from nlpa_a2.visualization import highlight_html

st.set_page_config(page_title="English–Malayalam NLP Lab", page_icon="🌐", layout="wide")

st.title("English–Malayalam Translation & Information Extraction")
st.caption("AI4Bharat IndicTrans2 neural MT and explainable bilingual IE")

PIPELINE_CACHE_REVISION = "indictrans2-attention-v1"

@st.cache_resource
def get_pipeline(cache_revision: str) -> NLPipeline:
    del cache_revision  # Included in the key to invalidate older cached model objects.
    return NLPipeline(translator=IndicTrans2Translator())

SAMPLES = {
    "English sample": "Anita visited Kochi on 2025-02-10 and launched a new health project.",
    "Malayalam sample": "അനിത 2025-02-10 ന് കൊച്ചി സന്ദർശിച്ചു ഒപ്പം പുതിയ ആരോഗ്യ പദ്ധതി ആരംഭിച്ചു.",
}

with st.sidebar:
    st.header("Controls")
    sample = st.selectbox("Example", list(SAMPLES))
    source_name = st.selectbox("Source language", ["Auto detect", "English", "Malayalam"])
    target_name = st.selectbox("Target language", ["Malayalam", "English"], index=0 if source_name != "Malayalam" else 1)
    if st.button("Reload translation models", help="Clear cached models after code or backend changes"):
        get_pipeline.clear()
        st.session_state.pop("result", None)
        st.success("Model cache cleared. Run translation again.")
    st.divider()
    show_alignment = st.toggle("Show word alignment", True)
    show_entities = st.toggle("Show named entities", True)
    show_relations = st.toggle("Show relations", True)
    show_events = st.toggle("Show events & time", True)

text = st.text_area("Source text", value=SAMPLES[sample], height=140, max_chars=5000)
run = st.button("Translate and extract", type="primary", use_container_width=True)

if run:
    codes = {"Auto detect": "auto", "English": "eng_Latn", "Malayalam": "mal_Mlym"}
    targets = {"English": "eng_Latn", "Malayalam": "mal_Mlym"}
    try:
        with st.spinner("Running translation and extraction…"):
            st.session_state.result = get_pipeline(PIPELINE_CACHE_REVISION).process(text, codes[source_name], targets[target_name])
    except Exception as exc:
        st.error(str(exc))

result = st.session_state.get("result")
if result:
    left, right = st.columns(2)
    left.subheader("Source")
    left.write(result.source_text)
    right.subheader("Translation")
    right.write(result.translated_text)
    st.caption(f"{result.source_language} → {result.target_language} · MT: {result.model_versions['translation']} · {result.timings_ms['total']:.2f} ms")
    for warning in result.warnings:
        st.warning(warning)

    if show_alignment:
        st.subheader("Word alignment")
        st.caption(f"Alignment method: {result.alignment.method}")
        source_labels = [f"{token} [{index + 1}]" for index, token in enumerate(result.alignment.source_tokens)]
        target_labels = [f"{token} [{index + 1}]" for index, token in enumerate(result.alignment.target_tokens)]
        frame = pd.DataFrame(result.alignment.scores, index=source_labels, columns=target_labels)
        st.plotly_chart(px.imshow(result.alignment.scores, x=target_labels, y=source_labels, zmin=0, zmax=1, color_continuous_scale="Blues", aspect="auto", labels={"x":"Target tokens", "y":"Source tokens", "color":"P(t|s)"}), use_container_width=True)
        with st.expander("Accessible alignment table"):
            st.dataframe(frame)

    if show_entities:
        st.subheader("Named entities")
        st.markdown(highlight_html(result.source_text, result.entities), unsafe_allow_html=True)
        st.caption("PERSON · LOCATION · ORGANIZATION")
        st.dataframe([{"ID": e.id, "Text": e.text, "Type": e.label, "Confidence": e.confidence} for e in result.entities], use_container_width=True)
        if result.translated_entities:
            st.write("**Named entities in translated text:**")
            st.markdown(highlight_html(result.translated_text, result.translated_entities), unsafe_allow_html=True)
            st.dataframe([{"ID": e.id, "Text": e.text, "Type": e.label, "Confidence": e.confidence} for e in result.translated_entities], use_container_width=True)

    if show_relations:
        st.subheader("Relations")
        by_id = {entity.id: entity.text for entity in result.entities}
        rows = [{"Entity A": by_id[r.subject_id], "Relation": r.predicate, "Entity B": by_id[r.object_id], "Confidence": r.confidence} for r in result.relations]
        if rows:
            import math
            node_ids = list({r.subject_id for r in result.relations} | {r.object_id for r in result.relations})
            n = len(node_ids)
            if n == 1:
                positions = {node_ids[0]: (0.0, 0.0)}
            else:
                positions = {nid: (math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i, nid in enumerate(node_ids)}
            edge_x: list[float | None] = []
            edge_y: list[float | None] = []
            annotations = []
            for rel in result.relations:
                x0, y0 = positions[rel.subject_id]
                x1, y1 = positions[rel.object_id]
                edge_x += [x0, x1, None]
                edge_y += [y0, y1, None]
                annotations.append({"x": (x0 + x1) / 2, "y": (y0 + y1) / 2, "text": rel.predicate,
                                     "showarrow": False, "font": {"size": 10, "color": "#475569"}, "bgcolor": "white"})
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=edge_x, y=edge_y, mode="lines",
                                     line={"width": 1.5, "color": "#94a3b8"}, hoverinfo="none", showlegend=False))
            fig.add_trace(go.Scatter(
                x=[positions[nid][0] for nid in node_ids],
                y=[positions[nid][1] for nid in node_ids],
                mode="markers+text",
                marker={"size": 22, "color": "#3b82f6", "line": {"width": 1, "color": "#1d4ed8"}},
                text=[by_id[nid] for nid in node_ids], textposition="top center",
                hovertemplate="%{text}<extra></extra>", showlegend=False,
            ))
            fig.update_layout(
                annotations=annotations,
                margin={"l": 20, "r": 20, "t": 20, "b": 20}, height=320,
                xaxis={"showgrid": False, "zeroline": False, "showticklabels": False},
                yaxis={"showgrid": False, "zeroline": False, "showticklabels": False},
            )
            st.plotly_chart(fig, use_container_width=True)
        st.dataframe(rows, use_container_width=True)
        if not rows:
            st.info("No supported semantic relation was found.")

    if show_events:
        st.subheader("Events & time")
        spans = [event.trigger for event in result.events] + result.temporal_expressions
        st.markdown(highlight_html(result.source_text, spans), unsafe_allow_html=True)
        st.dataframe([{"Trigger": e.trigger.text, "Event": e.event_type, "Participants": ", ".join(e.participant_ids), "Time links": ", ".join(e.temporal_ids), "Confidence": e.confidence} for e in result.events], use_container_width=True)
        st.dataframe([{"ID": t.id, "Expression": t.text, "Normalized": t.normalized} for t in result.temporal_expressions], use_container_width=True)

    st.subheader("Download knowledge base")
    d1, d2 = st.columns(2)
    d1.download_button("Download JSON", to_json(result), "nlpa_result.json", "application/json", use_container_width=True)
    d2.download_button("Download CSV bundle", to_csv_zip(result), "nlpa_csv_tables.zip", "application/zip", use_container_width=True)
