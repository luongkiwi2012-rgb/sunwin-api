import pickle, os

def exportConfig():
    if not os.path.exists("config.pkl"):
        with open("config.pkl", "wb") as f:
            pickle.dump({"kernel": "poly", "input_length": 8, "trees_in_the_forest": 100}, f)
    with open("config.pkl", "rb") as f:
        return pickle.load(f)

def editConfig(name, value):
    config = exportConfig()
    config[name] = value
    with open("config.pkl", "wb") as f:
        pickle.dump(config, f)
