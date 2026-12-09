"""Turning text into a set of content words, for the advisor's checks.

Two checks compare words: the topic gate in modules/retrieval.py ("does
the question share an electricity word with this tip?") and the wording
check in modules/advisor.py ("are this sentence's words in the tips?").
Both use the functions here, so they agree on what counts as a word.

This is deliberately simple. It is not a dictionary or a real stemmer:
it only makes "bulbs" match "bulb" and "washing" match "wash".
"""

import re

# Words that carry no meaning of their own, so they are not counted.
# A short hand-written list rather than scikit-learn's: that list treats
# "bill" as a stop word, and "bill" matters in this app.
STOP_WORDS = {
    "a", "about", "above", "after", "again", "all", "also", "am", "an",
    "and", "any", "are", "as", "at", "be", "because", "been", "before",
    "being", "below", "between", "both", "but", "by", "can", "could",
    "did", "do", "does", "doing", "done", "down", "each", "even", "every",
    "for", "from", "get", "gets", "getting", "got", "had", "has", "have",
    "having", "he", "her", "here", "him", "his", "how", "i", "if", "in",
    "into", "is", "it", "its", "just", "let", "like", "make", "makes",
    "many", "may", "me", "might", "more", "most", "much", "must", "my",
    "no", "not", "now", "of", "off", "on", "once", "one", "only", "or",
    "other", "our", "out", "over", "own", "same", "she", "should", "so",
    "some", "such", "than", "that", "the", "their", "them", "then",
    "there", "these", "they", "this", "those", "through", "to", "too",
    "under", "up", "us", "very", "was", "we", "well", "were", "what",
    "when", "where", "which", "while", "who", "why", "will", "with",
    "would", "you", "your", "yours",
    # Forms of "use": the light stemming below cannot join them up, and
    # almost every sentence about electricity contains one.
    "use", "used", "uses", "using",
    # What is left of "don't", "isn't", "you'll", "we've" once the
    # apostrophe splits them.
    "aren", "didn", "doesn", "don", "isn", "ll", "re", "ve", "wasn", "won",
}


def normalise_word(word):
    """Light stemming, so simple plural and verb forms match.

    Both sides of every comparison go through this function, so it only
    has to be consistent, not correct English: "machine" becomes "machin",
    and so does "machines".
    """
    word = word.lower()
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"           # batteries -> battery
    # The plural comes off first, so "savings" ends up where "saving" does.
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]                 # bulbs -> bulb (but glass stays)
    if len(word) > 5 and word.endswith("ing"):
        word = word[:-3]                 # washing -> wash
    elif len(word) > 3 and word.endswith("ed") and not word.endswith("eed"):
        word = word[:-2]                 # cleaned -> clean (but need stays)
    if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "lsz":
        word = word[:-1]                 # plugg -> plug, runn -> run
    if len(word) > 3 and word.endswith("e"):
        word = word[:-1]                 # save, saves, saving -> sav
    return word


def content_words(text):
    """The set of normalised content words in a piece of text.

    Numbers are left out: they have their own check in modules/advisor.py.
    """
    found = set()
    for word in re.findall(r"[a-z]+", text.lower()):
        if len(word) < 2 or word in STOP_WORDS:
            continue
        found.add(normalise_word(word))
    return found
