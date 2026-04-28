1) Data Input Sources

Primary training data: Doshas for Vata Pitta and Kapha.csv
Runtime doctor input: 20-question MCQ questionnaire defined in questionnaire.py
Optional preprocessing utility for questionnaire-aligned tabular encoding: csvPreprocessor.py
2) Relevant ML Files and Their Roles

Data schema + preprocessing: preprocessing.py
Training pipeline (XGBoost + metrics/artifacts): train.py
Inference runtime (load model, predict probabilities): inference.py
Questionnaire mapping + rule scores: questionnaire.py
Model facade + fallback behavior: prakriti_model.py
Service-level ensemble logic (rule vs ML + warning): prakriti_service.py
3) Features Actually Used for Model Training (25 categorical)

body_frame, type_of_hair, color_of_hair, skin, complexion, body_weight, nails, size_and_color_of_the_teeth, pace_of_performing_work, mental_activity, memory, sleep_pattern, weather_conditions, reaction_under_adverse_situations, mood, eating_habit, hunger, body_temperature, joints, nature, body_energy, quality_of_voice, dreams, social_relations, body_odor
Target label: dosha ∈ {Vata, Pitta, Kapha}
4) Preprocessing Techniques Used

Column normalization and mapping from raw CSV headers to canonical feature names
Required-column validation
Target label normalization (strictly Vata/Pitta/Kapha)
Missing categorical handling: most-frequent imputation
Encoding: one-hot encoding with unknown-category safety (handle_unknown=ignore)
Target encoding for training only: LabelEncoder on dosha labels
Stratified split and stratified cross-validation for class-balance preservation
5) Training Flow (what to show in flowchart)

Load CSV → normalize/rename columns → validate required features/target
Split into X (25 features) and y (dosha)
y label-encoding
Build sklearn Pipeline: ColumnTransformer(imputer+onehot) + XGBClassifier(multi:softprob)
Train on stratified train split
Evaluate on validation split + 5-fold stratified CV
Persist artifacts:
model: prakriti_xgb.pkl
metrics: prakriti_metrics.json
feature importance plot: prakriti_feature_importance.png
6) Prediction/Serving Flow

Doctor answers 20 MCQs
Questionnaire engine computes:
Rule-based dosha scores (Vata/Pitta/Kapha)
Mapped 25-feature profile for ML inference
Inference module loads model artifact and runs predict_proba
Returns predicted class + confidence + class probabilities
Service compares rule profile vs ML prediction:
if mismatch, ML is prioritized and warning is returned
If model file is missing, fallback heuristic in prakriti_model.py is used
7) What to mention explicitly in viva/report

This is a deterministic + probabilistic hybrid:
deterministic: questionnaire dosha scoring
probabilistic: XGBoost multiclass classifier
Transparent conflict handling via ensemble warning
End-to-end mapping from clinical questionnaire to structured ML feature vector
