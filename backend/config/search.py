"""목록 화면의 키워드 검색. 검색어의 모든 단어가 어느 항목에든 있어야 하고, 중요한 항목에 있을수록 앞에 나온다."""

import operator
import unicodedata
from functools import reduce

from django.db.models import Case, IntegerField, Q, Value, When

TEXT_LENGTH = 100
MAX_WORDS = 10  # 단어마다 조건이 늘어나므로 제한한다


def split_words(text):
    """공백으로 나눈 단어. 순서를 지키고 중복은 뺀다. 풀어 쓴 한글(NFD)은 저장된 글과 같은 모양으로 합친다."""
    text = unicodedata.normalize('NFC', text)[:TEXT_LENGTH]
    return list(dict.fromkeys(text.lower().split()))[:MAX_WORDS]


def filter_by_words(queryset, words, conditions):
    """모든 단어에 맞는 행만 남기고 관련도 점수 `relevance`를 붙인다.

    conditions(word)는 (조건, 점수) 목록을 점수가 높은 순서로 돌려준다. 단어마다 가장 높은 점수 하나만 더한다.
    """
    score = Value(0)
    for word in words:
        rules = conditions(word)
        queryset = queryset.filter(reduce(operator.or_, (condition for condition, _ in rules), Q()))
        score = score + Case(
            *(When(condition, then=Value(points)) for condition, points in rules),
            default=Value(0), output_field=IntegerField())
    return queryset.annotate(relevance=score)
