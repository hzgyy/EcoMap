from ecomap.filters import filter_observations


def select(clean, **overrides):
    params = dict(categories=list(clean["category"].unique()), quality_grades=["research", "needs_id"], month=None, year_range=None)
    params.update(overrides)
    return filter_observations(clean, **params)


def test_same_month_across_years_and_local_calendar_date(clean):
    result = select(clean, month=10)
    assert {"1", "2"} <= set(result.observation_id)
    assert "3" not in set(result.observation_id)
    assert clean.loc[0, "month"] == 10  # UTC timestamp is November, local date is October.


def test_categories_and_month_and_year(clean):
    result = select(clean, categories=["Fungi"], month=10, year_range=(2024, 2024))
    assert result.observation_id.tolist() == ["2"]
    assert select(clean, categories=["Fungi"], month=10, year_range=(2023, 2023)).empty


def test_empty_selections_match_nothing(clean):
    assert select(clean, categories=[]).empty
    assert select(clean, quality_grades=[]).empty


def test_unknown_dates_survive_year_filter_but_not_month(clean):
    result = select(clean, year_range=(2023, 2023))
    assert {"1", "4", "9"} == set(result.observation_id)
    assert set(select(clean, year_range=(2023, 2023), month=10).observation_id) == {"1"}


def test_quality_defaults_and_explicit_casual(clean):
    assert "7" not in set(select(clean).observation_id)
    assert select(clean, quality_grades=["casual"]).observation_id.tolist() == ["7"]
    assert select(clean, quality_grades=["needs_id"]).observation_id.tolist() == ["3"]


def test_privacy_normalization_and_exclusion(clean):
    assert not {"5", "6"} & set(select(clean).observation_id)
    assert {"5", "6"} <= set(select(clean, precise_only=False).observation_id)
    assert clean.loc[0, "is_sensitive"] == False
