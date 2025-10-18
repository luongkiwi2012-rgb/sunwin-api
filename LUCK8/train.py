from sklearn.ensemble import RandomForestRegressor
from sklearn.svm import SVR
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import r2_score
from fileInteractions import exportConfig
import pickle, os

def train(fileLocation):
    config = exportConfig()
    input_length = config["input_length"]
    train = {"x": [], "y": []}

    with open(fileLocation, "r", encoding="utf-8") as file:
        datasets = file.read().splitlines()
        for set in datasets:
            set = [int(e) for e in set.split(",")]
            for i in range(len(set) - input_length - 1):
                train["x"].append(set[i:i+input_length])
                train["y"].append(set[i+input_length])

    os.makedirs("models", exist_ok=True)

    rf = RandomForestRegressor(n_estimators=config["trees_in_the_forest"])
    rf.fit(train["x"], train["y"])
    with open("models/rf.pkl", "wb") as f:
        pickle.dump(rf, f)
    print("🌲 Đã lưu model Random Forest!")

    svr = SVR(kernel=config["kernel"])
    svr.fit(train["x"], train["y"])
    with open("models/svr.pkl", "wb") as f:
        pickle.dump(svr, f)
    print("⚙️  Đã lưu model SVR!")

    nn = MLPRegressor(hidden_layer_sizes=(100, 100), activation='relu', solver='adam', max_iter=1000)
    nn.fit(train["x"], train["y"])
    with open("models/nn.pkl", "wb") as f:
        pickle.dump(nn, f)
    print("🧠 Đã lưu model Neural Network!")


def s_predict(inp, model):
    with open(f"models/{model}.pkl", "rb") as f:
        model = pickle.load(f)
        return model.predict(inp)
