from csv_interpolator import CSVInterpolator

interp = CSVInterpolator(
    "/Users/morteza/Documents/projects/interpolator/batch_simulation.csv",
    "h_generation",
)

result = interp.interpolate(8000.0)  # raises if 50 outside the known range
print(result.as_dict())

# Allow extrapolation beyond the measured range:
result = interp.interpolate(105.0, allow_extrapolation=True)