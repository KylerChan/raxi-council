import json
import math

def buildSemanticEntropyPrompt(user_prompt, responses, response_ids):
    parts = []
    for response_id in response_ids:
        parts.append(f"{response_id}:\n{responses[response_id]}")
    formatted = "\n\n".join(parts)

    return f"Original question: {user_prompt}\n\nCluster the following responses by semantic equivalence.\n\n{formatted}"

def parseClusters(raw, valid_ids):
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]

    parsed = json.loads(text)
    clusters = parsed.get("clusters")
    if not isinstance(clusters, list) or not clusters:
        raise ValueError("missing clusters")

    valid_id_set = set(valid_ids)
    seen = set()
    cleaned_clusters = []

    for cluster in clusters:
        cleaned_cluster = []
        for response_id in cluster:
            if response_id not in valid_id_set or response_id in seen:
                continue
            seen.add(response_id)
            cleaned_cluster.append(response_id)
        if cleaned_cluster:
            cleaned_clusters.append(cleaned_cluster)

    for response_id in valid_ids: # anything the model missed gets its own cluster
        if response_id not in seen:
            cleaned_clusters.append([response_id])

    return cleaned_clusters

def singletonClusters(valid_ids):
    clusters = []
    for response_id in valid_ids:
        clusters.append([response_id])
    return clusters

def computeMetrics(clusters, method):
    sizes = []
    for cluster in clusters:
        sizes.append(len(cluster))

    total = sum(sizes)
    probabilities = []
    for size in sizes:
        probabilities.append(size / total)

    raw_entropy = 0.0
    for probability in probabilities:
        if probability > 0:
            raw_entropy -= probability * math.log(probability)

    max_entropy = math.log(len(clusters)) if len(clusters) > 1 else 0.0
    normalized_entropy = raw_entropy / max_entropy if max_entropy > 0 else 0.0
    agreement_score = 1.0 - normalized_entropy if len(clusters) > 1 else 1.0

    return {
        "method": method,
        "cluster_count": len(clusters),
        "clusters": clusters,
        "raw_entropy": round(raw_entropy, 4),
        "normalized_entropy": round(normalized_entropy, 4),
        "agreement_score": round(agreement_score, 4),
    }

def analyseSemanticEntropy(raw, valid_ids):
    if raw == None:
        return computeMetrics(singletonClusters(valid_ids), "singleton_fallback")

    try:
        clusters = parseClusters(raw, valid_ids)
        return computeMetrics(clusters, "llm_semantic_clustering")
    except (json.JSONDecodeError, ValueError):
        return computeMetrics(singletonClusters(valid_ids), "singleton_fallback")
