def recommend_items(user_text, item_texts):
    if not user_text or not item_texts:
        return [{"score": 0} for _ in item_texts]
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
    except Exception:
        return [{"score": 0} for _ in item_texts]

    corpus = [user_text, *item_texts]
    matrix = TfidfVectorizer(stop_words="english").fit_transform(corpus)
    similarities = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
    return [{"score": int(round(score * 100))} for score in similarities]
