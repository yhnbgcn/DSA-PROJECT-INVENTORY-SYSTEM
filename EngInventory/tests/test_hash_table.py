import pytest

from src.dsa.hash_table import HashTable


def test_insert_and_get():
    t = HashTable()
    assert t.insert("SN-1", "multimeter") is True
    assert t.insert(42, "oscilloscope") is True
    assert t.insert("SN-3", "soldering iron") is True
    assert t.get("SN-1") == "multimeter"
    assert t.get(42) == "oscilloscope"
    assert t.get("SN-3") == "soldering iron"
    assert len(t) == 3


def test_insert_existing_key_replaces_value():
    t = HashTable()
    t.insert("a", 1)
    assert t.insert("a", 2) is False
    assert t.get("a") == 2
    assert len(t) == 1


def test_get_missing_key():
    t = HashTable()
    assert t.get("nope") is None
    assert t.get("nope", "fallback") == "fallback"
    t.insert("x", 1)
    assert t.get("y") is None


def test_contains_and_in_operator():
    t = HashTable()
    t.insert("a", 1)
    assert t.contains("a") is True
    assert t.contains("b") is False
    assert "a" in t
    assert "b" not in t


def test_delete_existing_and_missing():
    t = HashTable()
    t.insert("a", 1)
    assert t.delete("a") is True
    assert t.delete("a") is False
    assert "a" not in t
    assert len(t) == 0


def test_collisions_head_middle_tail_delete():
    """limit 1 + huge load factor =>
    every key collides in one chain, no resize"""
    t = HashTable(limit=1, upper_limit=1000)
    for k in ["a", "b", "c", "d", "e"]:
        t.insert(k, k.upper())
    assert t.limit == 1
    assert t.delete("e") is True
    assert t.delete("c") is True
    assert t.delete("a") is True
    assert sorted(t.keys()) == ["b", "d"]
    assert t.get("b") == "B" and t.get("d") == "D"
    assert t.delete("c") is False


def test_resize_keeps_every_key():
    t = HashTable(limit=4)
    for i in range(2000):
        t.insert(i, i * 2)
    assert t.limit > 4
    assert len(t) == 2000
    assert all(t.get(i) == i * 2 for i in range(2000))
    assert t.get(2000) is None


def test_integer_and_string_keys_do_not_clash():
    t = HashTable()
    t.insert(1, "int")
    t.insert("1", "str")
    assert t.get(1) == "int"
    assert t.get("1") == "str"
    assert len(t) == 2


def test_negative_and_large_ints():
    t = HashTable()
    t.insert(-5, "neg")
    t.insert(10 ** 20, "big")
    assert t.get(-5) == "neg"
    assert t.get(10 ** 20) == "big"


def test_items_and_keys_iteration():
    t = HashTable()
    for i in range(50):
        t.insert(f"k{i}", i)
    assert len(list(t.keys())) == 50
    assert sorted(v for _, v in t.items()) == list(range(50))


def test_invalid_inputs_raise():
    with pytest.raises(ValueError):
        HashTable(limit=0)
    with pytest.raises(ValueError):
        HashTable(upper_limit=0)
    t = HashTable()
    with pytest.raises(TypeError):
        t.insert(None, 1)
    with pytest.raises(TypeError):
        t.insert([1, 2], 1)
    with pytest.raises(TypeError):
        t.get(3.5)
