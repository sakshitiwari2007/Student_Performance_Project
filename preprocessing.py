
import pandas as pd

# Load student dataset
def load_data():
    data = pd.read_csv(
        "dataset/student-mat.csv",
        sep=";"
    )
    return data


# Prepare student data
def preprocess_data():
    data = load_data()

    # Remove missing values
    data = data.dropna()

    # Create academic risk category
    data["Risk"] = data["G3"].apply(
        lambda marks: 1 if marks < 10 else 0
    )

    print("Dataset loaded successfully!")
    print("Total Students:", len(data))
    print("\nRisk Distribution:")
    print(data["Risk"].value_counts())

    return data


if __name__ == "__main__":
    preprocess_data()
