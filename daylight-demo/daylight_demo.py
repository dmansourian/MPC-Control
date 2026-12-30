"""A teaching example: estimate indoor illuminance at unseen blind angles."""

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler


def synthetic_daylight():
    # A smooth toy response, not a calibrated building or weather model.
    hours = np.arange(7, 18, 0.5)
    angles = np.arange(0, 91, 5)
    sunlight = np.sin(np.pi * (hours - 6) / 12)
    transmission = 0.1 + 0.7 * np.cos(np.radians(angles)) ** 2
    lux = []
    for light in sunlight:
        lux.append(600 * light * transmission)
    return sunlight, angles, lux


def report(name, actual, predicted):
    mae = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))
    print(f"{name:22s} {mae:10.2f} {rmse:11.2f}")


def main():
    light, angles, lux = synthetic_daylight()
    train_x = []
    train_y = []
    test_x = []
    test_y = []
    baseline = []
    for i in range(len(light)):
        known_angles = []
        known_lux = []
        hidden_angles = []
        for j in range(len(angles)):
            angle = angles[j]
            value = lux[i][j]
            if angle % 10 == 0:
                train_x.append([light[i], angle])
                train_y.append(value / 1000)
                known_angles.append(angle)
                known_lux.append(value)
            else:
                test_x.append([light[i], angle])
                test_y.append(value)
                hidden_angles.append(angle)
        estimate = np.interp(hidden_angles, known_angles, known_lux)
        baseline.extend(estimate)

    forest = RandomForestRegressor(n_estimators=50, random_state=7)
    forest.fit(train_x, train_y)
    forest_lux = 1000 * forest.predict(test_x)

    scaler = StandardScaler()
    train_scaled = scaler.fit_transform(train_x)
    test_scaled = scaler.transform(test_x)
    network = MLPRegressor(
        hidden_layer_sizes=(20, 10),
        activation="tanh",
        solver="lbfgs",
        max_iter=2000,
        random_state=7,
    )
    network.fit(train_scaled, train_y)
    network_lux = 1000 * network.predict(test_scaled)

    print("Synthetic example only | held-out angles at known times")
    print("Model                   MAE (lux)  RMSE (lux)")
    report("Linear interpolation", test_y, baseline)
    report("Random forest", test_y, forest_lux)
    report("Neural network", test_y, network_lux)


if __name__ == "__main__":
    main()
