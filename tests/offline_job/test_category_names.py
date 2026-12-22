import polars as pl

from demo_realbased.offline_job.build_behavior_tables import CATEGORY_NAMES_FILE, build_categories


def test_every_category_has_one_unique_name() -> None:
    names = pl.read_csv(CATEGORY_NAMES_FILE)

    assert names["category_id"].is_unique().all()
    assert names["name"].is_unique().all()
    assert (names["name"].str.strip_chars() == names["name"]).all()
    assert names["name"].str.len_chars().min() != 0


def test_categories_without_a_name_are_kept() -> None:
    tree = pl.DataFrame({"category_id": [140, 999999], "parent_id": [None, 140]})

    categories = build_categories(tree)

    assert categories.rows() == [(140, None, "Điện tử"), (999999, 140, None)]
