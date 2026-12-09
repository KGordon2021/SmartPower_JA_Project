"""Finding the tips that are relevant to a typed question (TF-IDF).

This is the retrieval half of RAG. It does not write any text: it only
decides which tips are relevant enough to be worth showing or passing to
the model. If nothing clears the threshold, the advisor declines rather
than guessing.

A tip has to pass two tests to count as a match:

1. Its TF-IDF score is at least the threshold (shared words, weighted).
2. The topic gate: the words it shares with the question include at
   least one electricity word. Without this, "How much income tax do I
   have to pay this year?" matched a tip that once said "every year".
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import config
from modules.words import content_words


def _tip_document(tip):
    """Everything about a tip that is worth matching a question against."""
    parts = [tip["text"], tip.get("category", "")]
    parts.extend(tip.get("appliance_keywords") or [])
    # Only the Inside your bill entries (modules/bill_lines.py) have these.
    parts.extend(tip.get("strong_words") or [])
    parts.extend(tip.get("weak_words") or [])
    return " ".join(parts)


def topic_vocabulary(tips, general_words):
    """The on-topic words: built from the tips library plus a fixed list.

    From the library: every word of every appliance keyword ("water
    heater" gives "water" and "heater") and every category name. The
    category "General" is left out: it is a catch-all label, not a topic.
    general_words is the short list in config.TOPIC_WORDS.
    """
    vocabulary = set()
    for tip in tips:
        for keyword in tip.get("appliance_keywords") or []:
            vocabulary.update(content_words(keyword))
        category = tip.get("category", "")
        if category.lower() != "general":
            vocabulary.update(content_words(category))
    for term in general_words:
        vocabulary.update(content_words(term))
    return vocabulary


class TipIndex:
    def __init__(self, tips):
        if not tips:
            raise ValueError("Cannot build an index with no tips.")
        self.tips = tips
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.matrix = self.vectorizer.fit_transform(
            [_tip_document(tip) for tip in tips]
        )
        self.topic_words = topic_vocabulary(tips, config.TOPIC_WORDS)

    def shared_words(self, question, tip):
        """Content words the question and the tip have in common."""
        return content_words(question) & content_words(_tip_document(tip))

    def shared_topic_words(self, question, tip):
        """The shared words that are on topic. Empty means the gate says no."""
        return self.shared_words(question, tip) & self.topic_words

    def search(self, question, threshold, limit=3, topic_gate=True):
        """Return [(score, tip)] above the threshold, best first.

        An empty list means "no relevant tip" and the caller must decline.
        topic_gate=False turns the gate off. Only the evaluation does that,
        to show what the threshold alone would have let through.
        """
        if not question.strip():
            return []

        question_vector = self.vectorizer.transform([question])
        scores = cosine_similarity(question_vector, self.matrix)[0]

        ranked = sorted(
            zip(scores, self.tips),
            key=lambda pair: pair[0],
            reverse=True
        )

        results = []
        for score, tip in ranked:
            if score < threshold:
                break  # best first, so no later tip can clear it either
            if topic_gate and not self.shared_topic_words(question, tip):
                continue  # the match rests only on words like "year"
            results.append((float(score), tip))
            if len(results) >= limit:
                break
        return results


class BillIndex(TipIndex):
    """The same search over the Inside your bill entries.

    The entries come from modules/bill_lines.py: one per bill line and one
    per fixed tariff value. They are kept in an index of their own, so
    adding them changes no score in the tips library.

    The topic gate is stricter here, because bill lines are named with
    everyday words. A question counts as being about an entry when the
    words they share include:
      - one of the entry's strong words ("gct", "ipp", "rebate"), or
      - two of its weak words ("late" and "fee"), or
      - one weak word, when the question also has a different, general
        electricity word from config.TOPIC_WORDS ("fuel" with "bill").
    So "How much fuel does my car use?" finds nothing.
    """

    def __init__(self, entries):
        super().__init__(entries)
        self.general_words = set()
        for term in config.TOPIC_WORDS:
            self.general_words.update(content_words(term))

    def shared_topic_words(self, question, entry):
        asked = content_words(question)
        shared = asked & content_words(_tip_document(entry))
        strong = shared & content_words(" ".join(entry["strong_words"]))
        weak = shared & content_words(" ".join(entry["weak_words"]))
        if strong:
            return strong | weak
        # The electricity word must be a different word from the weak one:
        # "current" is both, and "Who is the current prime minister?" is
        # not about the current charges.
        if len(weak) >= 2 or (weak and (asked & self.general_words) - weak):
            return weak
        return set()


def merge(tip_results, bill_results, limit=3):
    """The best matches from the two indexes together, best first."""
    ranked = sorted(
        list(tip_results) + list(bill_results),
        key=lambda pair: pair[0],
        reverse=True
    )
    return ranked[:limit]
