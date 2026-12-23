
import os
import joblib

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, classification_report

from preprocessing import preprocess_data


# Load dataset
data = preprocess_data()

# Select exactly the 9 features used in the HTML form
features = [
    'school',
    'sex',
    'age',
    'address',
    'studytime',
    'failures',
    'absences',
    'G1',
    'G2'
]

X = data[features]
y = data['Risk']

# Identify columns
numeric_columns = [
    'age', 'studytime', 'failures',
    'absences', 'G1', 'G2'
]

categorical_columns = [
    'school', 'sex', 'address'
]

# Preprocessing
preprocessor = ColumnTransformer([
    ('numeric', StandardScaler(), numeric_columns),
    ('categorical',
     OneHotEncoder(handle_unknown='ignore'),
     categorical_columns)
])

# Split dataset
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# Models
models = {
    'Logistic Regression': LogisticRegression(max_iter=1000),
    'Decision Tree': DecisionTreeClassifier(random_state=42),
    'Random Forest': RandomForestClassifier(
        n_estimators=100,
        random_state=42
    )
}

best_model = None
best_score = -1

print("\nMODEL PERFORMANCE")

for name, algorithm in models.items():

    model = Pipeline([
        ('preprocessing', preprocessor),
        ('classifier', algorithm)
    ])

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)
    f1 = f1_score(y_test, predictions, average='weighted')

    print("\nModel:", name)
    print("Accuracy:", round(accuracy * 100, 2), "%")
    print("F1 Score:", round(f1, 3))

    if f1 > best_score:
        best_score = f1
        best_model = model

# Save trained model
os.makedirs('models', exist_ok=True)

joblib.dump(best_model, 'models/best_model.pkl')

print("\nBest model saved successfully!")
print("Best F1 Score:", round(best_score, 3))

print("\nClassification Report:")
print(classification_report(
    y_test,
    best_model.predict(X_test)
))
