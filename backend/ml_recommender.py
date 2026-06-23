import math
import re
from collections import Counter


TOKEN_PATTERN = re.compile(r"[a-z0-9+#]+")


def _tokens(text):
    return TOKEN_PATTERN.findall((text or "").lower())


def recommend_items(user_text, item_texts):
    """Rank text items with a small, dependency-free TF-IDF cosine scorer."""
    if not user_text or not item_texts:
        return [{"score": 0} for _ in item_texts]

    documents = [_tokens(user_text), *(_tokens(text) for text in item_texts)]
    document_count = len(documents)
    document_frequency = Counter(
        token for document in documents for token in set(document)
    )

    def vector(document):
        counts = Counter(document)
        return {
            token: frequency * (math.log((1 + document_count) / (1 + document_frequency[token])) + 1)
            for token, frequency in counts.items()
        }

    vectors = [vector(document) for document in documents]
    user_vector = vectors[0]
    user_norm = math.sqrt(sum(value * value for value in user_vector.values()))
    results = []
    for item_vector in vectors[1:]:
        item_norm = math.sqrt(sum(value * value for value in item_vector.values()))
        if not user_norm or not item_norm:
            similarity = 0
        else:
            dot_product = sum(
                value * item_vector.get(token, 0) for token, value in user_vector.items()
            )
            similarity = dot_product / (user_norm * item_norm)
        results.append({"score": int(round(similarity * 100))})
    return results
