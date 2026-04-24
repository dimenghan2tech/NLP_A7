import re
from functools import lru_cache
from typing import Dict, List, Optional

import spacy


ENTITY_COLORS = {
    "PER": "#f97316",
    "ORG": "#2563eb",
    "LOC": "#16a34a",
    "MISC": "#7c3aed",
}

LABEL_MAP = {
    "PERSON": "PER",
    "ORG": "ORG",
    "GPE": "LOC",
    "LOC": "LOC",
    "FAC": "LOC",
    "NORP": "MISC",
    "PRODUCT": "MISC",
    "EVENT": "MISC",
}

CN_ORG_PATTERNS = [
    r"[\u4e00-\u9fff]{2,20}(?:公司|大学|学院|集团|银行|委员会|研究院|医院|实验室)",
    r"(腾讯|阿里巴巴|字节跳动|百度|京东|小米|华为|北京大学|清华大学)",
]
CN_LOC_PATTERN = r"(北京|上海|深圳|杭州|广州|中国|美国|洛杉矶|加州|香港|澳门|台北|南京|武汉|天津|重庆)"
CN_PERSON_CONTEXT_PATTERNS = [
    r"(?P<name>[\u4e00-\u9fff]{2,4})(?=创立了)",
    r"(?P<name>[\u4e00-\u9fff]{2,4})(?=创建了)",
    r"(?P<name>[\u4e00-\u9fff]{2,4})(?=创办了)",
    r"(?P<name>[\u4e00-\u9fff]{2,4})(?=在[\u4e00-\u9fff]{2,16}(?:工作|任职|就职))",
]


@lru_cache(maxsize=1)
def load_en_nlp():
    return spacy.load("en_core_web_sm")


def detect_language(text: str) -> str:
    zh_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    en_chars = len(re.findall(r"[A-Za-z]", text))
    return "zh" if zh_chars > en_chars else "en"


def tokenize_with_spacy(doc) -> List[Dict]:
    return [{"text": token.text, "start": token.idx, "end": token.idx + len(token.text)} for token in doc]


def tokenize_fallback(text: str, language: str) -> List[Dict]:
    if language == "zh":
        pattern = re.compile(r"[\u4e00-\u9fff]|\d+|[A-Za-z]+(?:[-'][A-Za-z]+)?|[^\w\s]", re.UNICODE)
    else:
        pattern = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)?|\d+|[^\w\s]", re.UNICODE)
    return [{"text": m.group(), "start": m.start(), "end": m.end()} for m in pattern.finditer(text)]


def dedupe_entities(entities: List[Dict]) -> List[Dict]:
    seen = set()
    unique = []
    for entity in sorted(entities, key=lambda x: (x["start"], -(x["end"] - x["start"]), x["text"])):
        key = (entity["start"], entity["end"], entity["label"], entity["text"])
        if key not in seen:
            unique.append(entity)
            seen.add(key)
    return unique


def extract_entities_en(doc) -> List[Dict]:
    entities = []
    for ent in doc.ents:
        label = LABEL_MAP.get(ent.label_)
        if not label:
            continue
        entities.append(
            {
                "text": ent.text,
                "label": label,
                "start": ent.start_char,
                "end": ent.end_char,
                "source": "spaCy",
            }
        )
    return dedupe_entities(entities)


def extract_entities_zh(text: str) -> List[Dict]:
    entities = []
    for pattern in CN_ORG_PATTERNS:
        for match in re.finditer(pattern, text):
            entities.append({"text": match.group(), "label": "ORG", "start": match.start(), "end": match.end(), "source": "rule"})
    for match in re.finditer(CN_LOC_PATTERN, text):
        entities.append({"text": match.group(), "label": "LOC", "start": match.start(), "end": match.end(), "source": "rule"})
    for pattern in CN_PERSON_CONTEXT_PATTERNS:
        for match in re.finditer(pattern, text):
            name = match.group("name")
            entities.append({"text": name, "label": "PER", "start": match.start("name"), "end": match.end("name"), "source": "rule"})
    return dedupe_entities(entities)


def build_bio(tokens: List[Dict], entities: List[Dict]) -> List[Dict]:
    tags = []
    for token in tokens:
        tag = "O"
        for entity in entities:
            if token["start"] >= entity["start"] and token["end"] <= entity["end"]:
                tag = f"B-{entity['label']}" if token["start"] == entity["start"] else f"I-{entity['label']}"
                break
        tags.append({"token": token["text"], "tag": tag})
    return tags


def entity_for_token(token, entities: List[Dict]) -> Optional[Dict]:
    for entity in entities:
        if token.idx >= entity["start"] and token.idx + len(token.text) <= entity["end"]:
            return entity
    return None


def add_relation(relations: List[Dict], seen: set, source: str, target: str, relation: str, source_kind: str):
    if not source or not target or source == target:
        return
    key = (source, target, relation)
    if key not in seen:
        relations.append({"source": source, "target": target, "relation": relation, "source_kind": source_kind})
        seen.add(key)


def extract_relations_en(doc, entities: List[Dict]) -> List[Dict]:
    relations = []
    seen = set()

    for token in doc:
        lemma = token.lemma_.lower()

        if lemma in {"found", "create"}:
            subj = next((child for child in token.children if child.dep_ in {"nsubj", "nsubjpass"}), None)
            obj = next((child for child in token.children if child.dep_ in {"dobj", "obj", "attr"}), None)
            if subj and obj:
                subj_ent = entity_for_token(subj, entities)
                obj_ent = entity_for_token(obj, entities)
                if subj_ent and obj_ent:
                    add_relation(relations, seen, subj_ent["text"], obj_ent["text"], "FOUNDER_OF", "dependency")

        if lemma in {"lead", "join", "work"}:
            subj = next((child for child in token.children if child.dep_ in {"nsubj", "nsubjpass"}), None)
            obj = next((child for child in token.children if child.dep_ in {"dobj", "obj", "attr", "pobj"}), None)
            prep_obj = None
            for child in token.children:
                if child.dep_ == "prep":
                    prep_obj = next((grand for grand in child.children if grand.dep_ == "pobj"), None)
                    if prep_obj:
                        break
            target_token = obj or prep_obj
            if subj and target_token:
                subj_ent = entity_for_token(subj, entities)
                obj_ent = entity_for_token(target_token, entities)
                if subj_ent and obj_ent:
                    add_relation(relations, seen, subj_ent["text"], obj_ent["text"], "WORKS_FOR", "dependency")

        if lemma in {"locate", "base"}:
            subj = next((child for child in token.children if child.dep_ in {"nsubj", "nsubjpass"}), None)
            prep_obj = None
            for child in token.children:
                if child.dep_ == "prep":
                    prep_obj = next((grand for grand in child.children if grand.dep_ == "pobj"), None)
                    if prep_obj:
                        break
            if subj and prep_obj:
                subj_ent = entity_for_token(subj, entities)
                obj_ent = entity_for_token(prep_obj, entities)
                if subj_ent and obj_ent:
                    add_relation(relations, seen, subj_ent["text"], obj_ent["text"], "LOCATED_IN", "dependency")

    fallback_patterns = [
        (r"(?P<source>[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+(?:founded|co-founded|created)\s+(?P<target>[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)*)", "FOUNDER_OF"),
        (r"(?P<source>[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+(?:works at|joined|leads)\s+(?P<target>[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)*)", "WORKS_FOR"),
        (r"(?P<source>[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)*)\s+(?:is located in|located in|based in)\s+(?P<target>[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)*)", "LOCATED_IN"),
    ]

    for pattern, relation in fallback_patterns:
        for match in re.finditer(pattern, doc.text):
            add_relation(relations, seen, match.group("source").strip(), match.group("target").strip(), relation, "pattern")

    return relations


def extract_relations_zh(text: str) -> List[Dict]:
    relations = []
    seen = set()
    patterns = [
        (r"(?P<source>[\u4e00-\u9fff]{2,4})(?:创立|创建|创办)了(?P<target>[\u4e00-\u9fff]{2,16})", "FOUNDER_OF"),
        (r"(?P<source>[\u4e00-\u9fff]{2,16})(?:位于|坐落于)(?P<target>北京|上海|深圳|杭州|广州|中国|美国|洛杉矶|加州)", "LOCATED_IN"),
        (r"(?P<source>[\u4e00-\u9fff]{2,4})(?:在|于)(?P<target>[\u4e00-\u9fff]{2,16})(?:工作|任职|就职)", "WORKS_FOR"),
    ]
    for pattern, relation in patterns:
        for match in re.finditer(pattern, text):
            add_relation(relations, seen, match.group("source").strip(), match.group("target").strip(), relation, "pattern")
    return relations


def build_graph(entities: List[Dict], relations: List[Dict]) -> Dict:
    nodes = []
    seen = set()

    for entity in entities:
        if entity["text"] in seen:
            continue
        nodes.append(
            {
                "id": entity["text"],
                "label": entity["text"],
                "type": entity["label"],
                "color": ENTITY_COLORS.get(entity["label"], "#64748b"),
                "size": 28 if entity["label"] == "ORG" else 22,
            }
        )
        seen.add(entity["text"])

    for relation in relations:
        for key in ("source", "target"):
            if relation[key] not in seen:
                nodes.append(
                    {
                        "id": relation[key],
                        "label": relation[key],
                        "type": "AUTO",
                        "color": "#64748b",
                        "size": 20,
                    }
                )
                seen.add(relation[key])

    edges = [{"source": item["source"], "target": item["target"], "label": item["relation"]} for item in relations]
    return {"nodes": nodes, "edges": edges}


def extract(text: str) -> Dict:
    language = detect_language(text)
    notes = {
        "nested_hint": "单层 BIO 只能给每个 token 分配一个标签，因此遇到嵌套实体时会出现边界冲突。",
    }

    if language == "en":
        nlp = load_en_nlp()
        doc = nlp(text)
        tokens = tokenize_with_spacy(doc)
        entities = extract_entities_en(doc)
        relations = extract_relations_en(doc, entities)
        engine = "spaCy en_core_web_sm + dependency parsing"
        engine_note = "英文部分使用 spaCy 预训练模型进行命名实体识别，并结合依存句法完成关系抽取。"
    else:
        tokens = tokenize_fallback(text, "zh")
        entities = extract_entities_zh(text)
        relations = extract_relations_zh(text)
        engine = "Chinese rule-based IE pipeline"
        engine_note = "中文部分当前使用规则与模板抽取，适合课程演示；后续可替换为 HanLP 或 transformers 中文模型。"

    bio = build_bio(tokens, entities)
    graph = build_graph(entities, relations)

    return {
        "text": text,
        "language": language,
        "tokens": tokens,
        "entities": entities,
        "bio": bio,
        "relations": relations,
        "graph": graph,
        "analysis": {
            "engine": engine,
            "entity_count": len(entities),
            "relation_count": len(relations),
            "token_count": len(tokens),
        },
        "notes": {
            **notes,
            "engine_note": engine_note,
        },
    }
