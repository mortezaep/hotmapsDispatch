from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Sequence

import numpy as np
import pandas as pd


class ColumnNotFoundError(ValueError):
    """Raised when the requested input column does not exist in the data."""


class OutOfRangeError(ValueError):
    """Raised when interpolation is requested outside of the known input range."""


@dataclass(frozen=True)
class InterpolationResult:
    """Container for interpolated values keyed by column name."""

    values: Mapping[str, float]

    def as_dict(self) -> Dict[str, float]:
        return dict(self.values)


class CSVInterpolator:
    """Generic interpolator for CSV tables with numeric columns.

    Parameters
    ----------
    csv_path:
        Path to the CSV file to load.
    input_column:
        Name of the column to use as the independent variable (X axis).

    Notes
    -----
    - The CSV is expected to contain numeric data. Non-numeric columns are ignored.
    - Rows with missing values in the selected numeric columns are dropped.
    """

    def __init__(self, csv_path: str | Path, input_column: str) -> None:
        self._path = Path(csv_path)
        if not self._path.is_file():
            raise FileNotFoundError(f"CSV file not found: {self._path}")

        df = pd.read_csv(self._path)
        if input_column not in df.columns:
            raise ColumnNotFoundError(
                f"Input column '{input_column}' not found in CSV. "
                f"Available columns: {list(df.columns)}"
            )

        numeric_df = df.select_dtypes(include=[np.number]).dropna()
        if numeric_df.empty:
            raise ValueError("CSV does not contain any fully numeric rows to interpolate.")
        if input_column not in numeric_df.columns:
            raise ValueError(
                f"Input column '{input_column}' is not numeric after cleansing."
            )

        sorted_df = numeric_df.sort_values(by=input_column, kind="mergesort")
        self._x = sorted_df[input_column].to_numpy(dtype=float)
        self._output_columns: Dict[str, np.ndarray] = {
            col: sorted_df[col].to_numpy(dtype=float)
            for col in sorted_df.columns
            if col != input_column
        }

        if len(np.unique(self._x)) < 2:
            raise ValueError(
                "Need at least two distinct input values to perform interpolation."
            )

        self._input_column = input_column

    @property
    def input_column(self) -> str:
        return self._input_column

    @property
    def available_output_columns(self) -> List[str]:
        return list(self._output_columns.keys())

    def interpolate(
        self,
        input_value: float,
        *,
        allow_extrapolation: bool = False,
    ) -> InterpolationResult:
        """Interpolate all other columns at the given input value.

        Parameters
        ----------
        input_value:
            The target value along the input column.
        allow_extrapolation:
            If False (default), requesting a value outside the input range raises
            ``OutOfRangeError``. If True, the result uses linear extrapolation based on
            the two nearest points.
        """

        x_val = float(input_value)
        x_min, x_max = float(self._x[0]), float(self._x[-1])
        if not allow_extrapolation and not (x_min <= x_val <= x_max):
            raise OutOfRangeError(
                f"Value {x_val} outside interpolation range "
                f"[{x_min}, {x_max}] for column '{self._input_column}'."
            )

        results: Dict[str, float] = {}
        for col, y_values in self._output_columns.items():
            results[col] = float(
                _linear_interpolate(self._x, y_values, x_val, allow_extrapolation)
            )
        return InterpolationResult(results)

    def interpolate_many(
        self,
        input_values: Sequence[float],
        *,
        allow_extrapolation: bool = False,
    ) -> pd.DataFrame:
        """Vectorised interpolation for multiple input values."""

        rows = []
        for value in input_values:
            rows.append(
                {
                    self._input_column: float(value),
                    **self.interpolate(
                        value, allow_extrapolation=allow_extrapolation
                    ).values,
                }
            )
        return pd.DataFrame(rows)


def _linear_interpolate(
    x: np.ndarray,
    y: np.ndarray,
    target: float,
    allow_extrapolation: bool,
) -> float:
    """Perform 1D linear interpolation (or extrapolation) for a single target."""

    if target < x[0]:
        if not allow_extrapolation:
            return float(y[0])
        x0, x1 = x[0], x[1]
        y0, y1 = y[0], y[1]
        return float(y0 + (y1 - y0) * (target - x0) / (x1 - x0))

    if target > x[-1]:
        if not allow_extrapolation:
            return float(y[-1])
        x0, x1 = x[-2], x[-1]
        y0, y1 = y[-2], y[-1]
        return float(y0 + (y1 - y0) * (target - x0) / (x1 - x0))

    insert_index = int(np.searchsorted(x, target, side="left"))
    if insert_index < len(x) and np.isclose(x[insert_index], target):
        return float(y[insert_index])
    if insert_index == 0:
        insert_index = 1

    x0, x1 = x[insert_index - 1], x[insert_index]
    y0, y1 = y[insert_index - 1], y[insert_index]
    return float(y0 + (y1 - y0) * (target - x0) / (x1 - x0))


def preview_columns(csv_path: str | Path) -> List[str]:
    """Return the list of columns detected in the CSV."""

    df = pd.read_csv(csv_path, nrows=1)
    return list(df.columns)


def load_interpolator(
    csv_path: str | Path, input_column: str
) -> CSVInterpolator:
    """Helper to instantiate a CSVInterpolator with basic validation."""

    return CSVInterpolator(csv_path, input_column)

