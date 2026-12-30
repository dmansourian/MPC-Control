"""A teaching example: estimate indoor illuminance at unseen blind angles."""
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def synthetic_daylight():
    # A smooth toy response, not a calibrated building or weather model.
    hours = np.arange(7, 18, 0.5)
    angles = np.arange(0, 91, 5)
    sunlight = np.sin(np.pi * (hours - 6) / 12)
    transmission = 0.1 + 0.7 * np.cos(np.radians(angles)) ** 2
    lux = 600 * sunlight[:, None] * transmission[None, :]
    return sunlight, angles, lux


def report(name, actual, predicted):
    mae = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))
    print(f"{name:22s} {mae:10.2f} {rmse:11.2f}")


def main():
    light, angles, lux = synthetic_daylight()
    # Keep 0, 10, ..., 90 degrees. Hide 5, 15, ..., 85 at every time.
    known = angles % 10 == 0
    actual = lux[:, ~known].ravel()
    baseline = np.array([
        np.interp(angles[~known], angles[known], row[known]) for row in lux
    ])
    print("Synthetic example only | held-out angles at known times")
    print("Model                   MAE (lux)  RMSE (lux)")
    report("Linear interpolation", actual, baseline.ravel())

    # Each sample has two inputs: available light and blind angle.
    brightness, tilt = np.meshgrid(light, angles, indexing="ij")
    inputs = np.column_stack((brightness.ravel(), tilt.ravel()))
    train = np.tile(known, len(light))
    models = {
        "Random forest": RandomForestRegressor(n_estimators=50, random_state=7),
        "Neural network": make_pipeline(
            StandardScaler(),
            MLPRegressor(hidden_layer_sizes=(20, 10), activation="tanh",
                         solver="lbfgs", max_iter=2000, random_state=7)),
    }
    for name, model in models.items():
        # Fit in kilolux, then convert predictions back to lux.
        model.fit(inputs[train], lux.ravel()[train] / 1000)
        predicted = 1000 * model.predict(inputs[~train])
        report(name, actual, predicted)


if __name__ == "__main__":
    main()
