import pytest
from src.dsa.trie import Trie


def test_insert_contains():
    t = Trie()
    assert t.insert("Caliper") is True and t.insert("caliper") is False
    assert t.contains("CALIPER") and not t.contains("cal")
    assert len(t) == 1


def test_prefix_search_sorted_and_limit():
    t = Trie()
    for w in ["solder", "soldering iron", "socket", "drill"]:
        t.insert(w)
    assert t.search_prefix("so") == ["socket", "solder", "soldering iron"]
    assert t.search_prefix("so", limit=2) == ["socket", "solder"]
    assert t.search_prefix("zzz") == [] and len(t.search_prefix("")) == 4


def test_remove_prunes():
    t = Trie()
    t.insert("abc")
    t.insert("abd")
    before = t.node_count()
    assert t.remove("abc") and not t.contains("abc") and t.contains("abd")
    assert t.node_count() == before - 1
    assert t.remove("abd") and t.node_count() == 1
    assert t.remove("abd") is False


def test_errors():
    t = Trie()
    with pytest.raises(ValueError):
        t.insert("   ")
    with pytest.raises(ValueError):
        t.insert("caf\u00e9")
    with pytest.raises(TypeError):
        t.insert(5)
    with pytest.raises(TypeError):
        t.search_prefix(None)
