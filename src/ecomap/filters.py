"""Pure filtering functions, reusable by future storage or prediction layers."""


def filter_observations(df, *, categories, month=None, year_range=None,
                        quality_grades, precise_only=True):
    """AND across controls; empty selections match nothing.

    Undated rows survive year filtering in all-months mode. Coordinate validity
    remains separate so the caller can report exclusions before plotting.
    """
    if month is not None and (type(month) is not int or not 1 <= month <= 12):
        raise ValueError("month must be None or an integer from 1 to 12")
    mask = df["category"].isin(categories) & df["quality"].isin(quality_grades)
    if year_range is not None:
        start, end = year_range
        if start > end:
            raise ValueError("year_range must be ordered")
        mask &= df["year"].isna() | df["year"].between(start, end)
    if month is not None:
        mask &= df["month"].eq(month).fillna(False)
    if precise_only:
        mask &= ~df["is_sensitive"]
    return df.loc[mask].copy()
