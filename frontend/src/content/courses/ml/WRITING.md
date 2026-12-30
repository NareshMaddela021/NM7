# Writing the Machine learning course

This guide is for everyone who writes Machine learning course content. Follow it exactly: the tests check most of it
(`src/lib/mlcourse/*.test.js`, with the GenAI engineering course's rules, `src/lib/gecourse/check.js`, and this
course's own rules in `src/lib/mlcourse/check.js`). The course is built like Data analysis
(`content/courses/da/WRITING.md`) and Statistics (`content/courses/st/WRITING.md`); where they differ, this file says
so. The finished sample is 3.3 Gradient descent: copy its shape.

## 0. Who we write for

College students in Andhra Pradesh and Telangana who know Python (nm7 Python course), pandas (Data analysis) and basic
statistics (mean, standard deviation, correlation), and nothing about machine learning yet. Telugu-first, long format.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Every new word: Telugu first, then the English term.** In the lesson text write the Telugu words first and the
  English term in brackets: "అడుగు పరిమాణం (learning rate)". Each step-through file has `words`, 1 to 6 entries
  `{ "te": "వాలు", "en": "gradient", "meaning": "..." }` (`te` in Telugu script, at most 60 characters).
- **Indian examples.** Where a method is used: UPI fraud checks, loan approval, telecom churn, food delivery times,
  crop yields, flat prices in a city. Describe the kind of work ("a lending app", "a telecom company"), never a real
  company, bank, app or brand.
- **Made-up names only.** People: Asha, Ravi, Priya, Kiran, Sneha, Arjun, Meena. Places and businesses: the six
  datasets' own (Kaveri Nagar, Lake View, Mango Garden, Station Road, Sitara Telecom, Godavari Stores).
- No emojis, no arrows, no check marks, no links out of nm7. Plain hyphens only.
- Lesson titles are fixed: they match the video files (`content/mlcourse/videos.txt`, "<number> <title>.mp4", which
  Admin's Upload many matches). Never change a title in `order.json`, `course.json` or `videos.txt`.

## 1. The lesson order and "nothing before its lesson"

A lesson may only use what was taught in it or earlier. The course order is `content/mlcourse/order.json`. Writers
check this by hand, with this table (add a row when you finish a lesson; keep it short).

| Lesson | Teaches (may be used from here on) |
| --- | --- |
| 0.1 What is machine learning | Learning rules from data, model, training, predicting, regression vs classification in words |
| 0.2 How a model learns | Features, label, cost (how wrong, as one number), training lowers the cost, test data |
| 0.3 ML around you in India | Where ML is used; no code |
| 0.4 Your tools | numpy arrays (`np.array`, `np.mean`, `+ - * /` and `** 2` on arrays), pandas, `import sklearn`, fit / predict |
| 1.1 Features and labels | Rows are examples; `X = df[[...]]` (a table) or `df.drop(columns="label")`, `y = df["..."]` (a column); `X.shape`; number features only for now; fit / predict with the same feature columns |
| 1.2 Types of learning | Supervised (label given), unsupervised (no label; groups read and named by a person), reinforcement (rewards, running average); IDs are not features; a rule learned from labels (midpoint of two class means) |
| 1.3 Regression vs classification | Number targets vs group targets (0/1 or text is classification); average miss `mean(abs(pred - y))` for regression, share right for classification; baselines: the mean and the most common class |
| 1.4 Train, validation and test split | `train_test_split(X, y, test_size=..., random_state=..., stratify=y)`; fit on train only; choose on validation (two splits, 60/20/20); test once |
| 1.5 Overfitting and underfitting | Train score vs test score; train/test MSE with `np.mean((pred - y) ** 2)`; accuracy `np.mean(pred == y)`; underfitting (both errors high) vs overfitting (big gap); baselines `y_train.mean()` / `y_train.mode()[0]`; `DecisionTreeRegressor/Classifier(max_depth=..., random_state=0)` as a complexity knob (how a tree works is Chapter 9) |
| 1.6 Bias and variance | Bias = average prediction minus truth, variance = `np.var` of predictions over samples (`df.sample(frac=..., random_state=seed)`); MSE = bias squared + variance; more rows cure variance, a more flexible model or better features cure bias; averaging scores over several splits |
| 1.7 The ML workflow | Question, load, clean (`drop_duplicates()`, `dropna()`), split, fit, evaluate against a baseline, predict new rows built as a DataFrame with X's columns; refit on all clean rows; workflow as a function |
| 2.1 First look at a dataset | `df.shape`, `head()`, `df.info()` (Dtype, Non-Null Count), `df.describe()` (rows by name, `.loc["min", col]`), `value_counts(normalize=True)`, `count()`, class balance |
| 2.2 Missing values | `isna().sum()`, `dropna()` / `dropna(subset=[target])`, `fillna()` (median for numbers, `mode()[0]` for text, group median with `groupby().transform("median")`), `SimpleImputer(strategy="mean"/"median"/"most_frequent")` with `statistics_`, fit on train and transform test |
| 2.3 Outliers | `quantile(0.25/0.75)`, IQR, fences Q1 - 1.5 IQR and Q3 + 1.5 IQR, masks with `|` and `&`, fix, drop or `clip(lower, upper)`, fences learned on train |
| 2.4 Encoding categories | `pd.get_dummies(df, columns=[...], dtype=int, drop_first=True)`, `reindex(columns=..., fill_value=0)`, `OneHotEncoder(handle_unknown="ignore", sparse_output=False, drop="first")` with `categories_` and `get_feature_names_out()`, `np.hstack` of number and encoded columns; why numbering categories 1, 2, 3 is wrong |
| 2.5 Feature scaling | `(x - mean) / std` with `np.std`, `StandardScaler` (`mean_`, `scale_`), `MinMaxScaler` (`data_min_`, `data_max_`), fit / transform / `fit_transform`, fit on train only, transform test and new rows |
| 2.6 Pipelines | `Pipeline([(name, step), ..., ("model", ...)])`, `named_steps`, `ColumnTransformer` (`remainder`, `get_feature_names_out`, `named_transformers_`), `OneHotEncoder(handle_unknown="ignore")`, a Pipeline as a ColumnTransformer step, `select_dtypes` |
| 2.7 Data leakage | Target leakage (known at prediction time?), a near-perfect correlation as a warning sign, `duplicated()` / `drop_duplicates()` before the split, fit every step on the training rows only (Pipeline), counting test rows also in train with `merge` |
| 3.1 Line of best fit | `price = w * x + b` (slope, intercept); `LinearRegression().fit(X, y)` with X a table (`df[[...]]` or `reshape(-1, 1)`); `coef_[0]`, `intercept_`; `predict` on a DataFrame with the same columns |
| 3.2 Cost function | Error = prediction - actual; MSE = `np.mean((pred - y) ** 2)` (no 1/2); `mean_squared_error(y_true, y_pred)`; the cost as a bowl over w; train vs test MSE; a mean-price baseline |
| 3.3 Gradient descent | Gradients `dw`, `db`; update with a learning rate; iterations; stopping when the cost settles; scaling first; `SGDRegressor(random_state=0)` in a Pipeline |
| 3.4 Multiple linear regression | several columns in X; `zip(cols, coef_)` (one weight per column, others held fixed); compare weights only after `StandardScaler` (`named_steps`); locality through `pd.get_dummies` or `OneHotEncoder` in a `ColumnTransformer`; choosing features by test MSE |
| 3.5 Polynomial regression | x squared as a new column (`np.column_stack([x, x ** 2])`), `PolynomialFeatures(degree=d, include_bias=False)`, `get_feature_names_out`, interaction terms, `Pipeline([PolynomialFeatures, LinearRegression])`, choosing the degree on validation/test rows, high degrees overfit and go wild outside the data |
| 3.6 Assumptions and residuals | Residual = actual - predicted (opposite sign of the 3.2 error); outliers by abs(residual) > 2 * std; the five assumptions (linearity, independent errors, constant spread, roughly normal residuals, no near-copy features); smile/funnel checks; `df[cols].corr()` for multicollinearity; grouping residuals by an unused feature |
| 3.7 Regression metrics | MAE, MSE, RMSE (`np.sqrt`), R squared (1 - ss_res / ss_tot), adjusted R squared, MAPE; `mean_absolute_error`, `mean_squared_error`, `r2_score`, `mean_absolute_percentage_error`, `model.score`; a mean-price baseline from the training rows; report on test rows |
| 4.1 Why regularise | Many weights on few rows overfit (huge weights are the sign); weight size L2 `np.sum(w ** 2)` and L1 `np.sum(np.abs(w))`, intercept not counted; penalised cost MSE + lam * sum(w ** 2); weight decay in gradient descent (dw + 2 * lam * w); vectorised descent with `X @ w` and `X.T @ error / n`; scale before penalising; choose lam on validation rows; `Ridge(alpha)` named |
| 4.2 Ridge regression | `Ridge(alpha=...)` in `Pipeline([StandardScaler(), Ridge()])`, `coef_` / `intercept_` via `named_steps`; ridge path (bigger alpha, smaller weights, never exactly 0); sklearn uses the sum of squared errors, so alpha = n * lam; tune alpha on validation rows; near-copy features shared; Ridge after a ColumnTransformer; comparing over several splits |
| 4.3 Lasso regression | `Lasso(alpha=..., tol=1e-6, max_iter=...)`; cost (1 / (2n)) * SSE + alpha * sum(abs(w)); exact zeros through the soft threshold; kept features from `coef_ != 0` and `get_feature_names_out()`; Lasso path; Lasso then refit LinearRegression on the kept columns; keeps one of two near-copies; `+ 0.0` prints -0.0 as 0.00 |
| 4.4 Elastic Net | `ElasticNet(alpha=..., l1_ratio=..., tol=1e-6)`; its penalty; l1_ratio = 1 is exactly Lasso; keeps near-copies together; tune (alpha, l1_ratio) pairs on validation rows; its alpha is on Lasso's scale, not Ridge's; choosing between plain, Ridge, Lasso and Elastic Net |
| 5.1 From line to probability | A straight line on 0/1 leaves 0 to 1; sigmoid `1 / (1 + np.exp(-z))`; `LogisticRegression().fit`, `predict_proba(X)[:, 1]` (column order = `classes_`), `predict` = label at 0.5; `coef_[0]`, `intercept_[0]`; odds `p / (1 - p)`, `np.exp(w)` as the odds ratio; StandardScaler + LogisticRegression in a Pipeline; accuracy against the most-common-class baseline |
| 5.2 Decision boundary and threshold | Boundary where z = 0 (p = 0.5): `-b / w` for one feature, a line `w1 * x1 + w2 * x2 + b = 0` for two; side = sign of z; custom threshold `predict_proba(X)[:, 1] >= t` (never `predict >= t`); caught cases and false alarms counted with `&` / `~` masks (named in 6.1); threshold picked from costs over a grid on validation rows, reported on test rows; threshold from capacity |
| 5.3 Log loss | Row loss `-(y * log(p) + (1 - y) * log(1 - p))`, mean = log loss; `sklearn.metrics.log_loss(y_true, proba)`; 0.693 = coin flip; base-rate baseline `y_train.mean()`; confident mistakes cost most; `np.clip` before `np.log`; gradient descent on log loss `dw = mean((p - y) * x)`, `db = mean(p - y)` (no 2); comparing models and feature sets by validation/test log loss |
| 5.4 Multi-class classification | 3+ classes (numbers or text; `pd.cut` price bands as classes); softmax `np.exp(z) / np.exp(z).sum()` and `decision_function`; `LogisticRegression` on many classes; `predict_proba` columns in `model.classes_` order; one-vs-rest by hand and `OneVsRestClassifier` (sklearn.multiclass); ranking with `np.argsort(...)[::-1]`; per-class right share; most-common-class baseline; `stratify=y` |
| 5.5 Imbalanced classes | Class shares; lazy baseline (accuracy paradox); caught (pred 1 & real 1) and false alarms (pred 1 & real 0) with True/False masks and `~`; stratify on rare data; `class_weight="balanced"` (weight = n / (2 * class count)), dict weights, `compute_class_weight`; lowering the threshold on `predict_proba[:, 1]`; searching thresholds for a catch goal |
| 6.1 Confusion matrix | TP, TN, FP, FN by hand; `confusion_matrix(y_true, y_pred, labels=[0, 1])` = [[TN, FP], [FN, TP]]; `tn, fp, fn, tp = cm.ravel()`; accuracy from the matrix; pricing FN and FP and picking the cheapest threshold; one matrix per threshold; k x k matrix with `labels=model.classes_` and `np.trace`; `normalize="true"` row shares |
| 6.2 Accuracy, precision, recall | Accuracy (TP + TN) / all, precision TP / (TP + FP), recall TP / (TP + FN), specificity TN / (TN + FP); `accuracy_score`, `precision_score`, `recall_score` (true values first, `average=None` gives one value per class, `zero_division=0`); the lazy-model trap on imbalanced data; a higher threshold trades recall for precision; walking thresholds down on validation rows to meet a recall target |
| 6.3 F1 and picking the metric | F1 = 2pr / (p + r) = 2TP / (2TP + FP + FN), `f1_score`, `fbeta_score(beta=...)`, `average="macro"` / `"weighted"`, `classification_report`; total cost FP * cost_fp + FN * cost_fn; best-F1 or cheapest threshold over a 0.1 to 0.9 grid on validation rows; 60/20/20 split with the result reported on test rows; choosing the metric from what each mistake costs |
| 6.4 ROC curve and AUC | TPR (recall), FPR = FP / (FP + TN); `roc_curve` (fpr, tpr, thresholds; the first threshold is inf), `roc_auc_score` on probabilities, never 0/1 labels; AUC as the share of positive-negative pairs ranked the right way; any column as a score, with 1 - AUC when it works backwards; Youden's J (`np.argmax(tpr - fpr)`); `np.trapezoid`; comparing models by AUC |
| 6.5 Precision-recall curve | `precision_recall_curve` (the last pair, precision 1 and recall 0, has no threshold), `average_precision_score` and AP by hand `-np.sum(np.diff(recall) * precision[:-1])`; the no-skill floor is the share of positives, lift = AP / floor; PR curve rather than ROC when positives are rare; best precision for a recall target, best recall above a precision floor, or best F1; `class_weight` shifts the threshold, not the ranking |
| 7.1 K-nearest neighbours | Distance by hand (`np.sqrt(np.sum((points - new) ** 2, axis=1))`, `np.abs`), `np.argsort(dist)[:k]`, majority vote and mean of the neighbours; `KNeighborsClassifier/KNeighborsRegressor(n_neighbors=k)`, `predict_proba` as the share of neighbours, `kneighbors`; scaling and one-hot before KNN; KNN as a lazy learner |
| 7.2 Choosing k and distance | k as a hyperparameter (k = 1 overfits, k = all rows is the majority baseline); choosing k / weights on validation rows (60/20/20), then test once; odd k for two classes; Euclidean vs Manhattan (`metric=`), `weights="distance"`; StandardScaler vs MinMaxScaler for KNN |
| 7.3 Naive Bayes | Prior, P(word given class) and Bayes' rule by counting (`str.lower().str.split()`); naive product and Laplace smoothing; `GaussianNB` (`class_prior_`, `theta_`, `var_`); `CountVectorizer` (fit_transform, transform, `get_feature_names_out`, `.sum(axis=0)`); `MultinomialNB(alpha=...)`; `predict_proba` columns follow `classes_` |
| 7.4 Spam filter with Naive Bayes | `Pipeline([("words", CountVectorizer()), ("nb", MultinomialNB())])` on a text column; stratified split of text; spam precision / recall / F1 with `pos_label="spam"`; your own threshold on `predict_proba` (`np.where`); `feature_log_prob_` spam minus ham; `stop_words="english"`, `binary=True`, alpha chosen on validation; reading the wrong messages; dropping duplicate and empty texts |
| 8.1 Maximum margin | Separating line w * z + b = 0 on scaled columns; margin 2 / `np.linalg.norm(w)`; support vectors (only they decide the line); `SVC(kernel="linear", C=1000)` after StandardScaler in a Pipeline as a hard margin; `support_`, `n_support_`, `coef_`, `intercept_`, `decision_function` (sign = class, abs below 1 = inside the street); the scaled line back in raw units with `mean_` / `scale_` |
| 8.2 Soft margin and C | Hinge loss max(0, 1 - s * f) with s = 2 * y - 1; cost 0.5 * sum(w ** 2) + C * total hinge; small C wide street and many support vectors, big C narrow street; C chosen on validation rows; `class_weight="balanced"` in SVC; `decision_function` as the score for `roc_auc_score` and for your own cut |
| 8.3 Kernels | Curved boundaries through new columns (PolynomialFeatures then a linear SVC) or kernels; RBF similarity by hand and `rbf_kernel`; `SVC(kernel="rbf", C, gamma)`, `SVC(kernel="poly", degree, coef0=1)`; gamma underfit/overfit; C and gamma grid with nested loops on validation rows; `support_vectors_`, `dual_coef_` and the kernel prediction by hand |
| 8.4 SVM for regression | Epsilon tube and loss max(0, abs(error) - epsilon); `SVR(kernel="linear"/"rbf", C, epsilon)` after StandardScaler; support vectors on or outside the tube; C and epsilon in target units, standardising y and undoing it; robust to a few wrong prices; (C, epsilon) tuned on validation MAE; SVR against LinearRegression and a mean baseline |
| 9.1 How a tree decides | A tree as yes/no questions `feature <= threshold` (yes goes left); root, branch, leaf, depth; candidate thresholds are midpoints between neighbouring distinct values (`np.unique`); scoring a split by majority-vote mistakes; best question over all features, then again inside each side; `DecisionTreeClassifier(max_depth=..., random_state=0)`, `export_text`, `tree_` arrays, walking a new row to its leaf; `apply`; `predict_proba` = class share in the leaf; `get_depth`, `get_n_leaves`; trees need no scaling |
| 9.2 Gini and entropy | Impurity; Gini `1 - p ** 2 - (1 - p) ** 2`; entropy with `np.log2`; size-weighted impurity of a split; information gain; `criterion="gini"/"entropy"`; `tree_.impurity`, `tree_.n_node_samples`, `node_count`; the root found by hand matches sklearn's stump |
| 9.3 Depth and pruning | An unlimited tree memorises; pre-pruning with `max_depth`, `min_samples_leaf`, `min_samples_split`, `max_leaf_nodes`; rows per leaf with `pd.Series(model.apply(X)).value_counts()`; post-pruning with `ccp_alpha` and `cost_complexity_pruning_path`; choosing knobs on validation rows (60/20/20), the simpler tree on a tie, test once |
| 9.4 Regression trees | `DecisionTreeRegressor` (a leaf predicts the mean of its rows); split score = weighted MSE of the two sides, midpoint thresholds; `tree_.threshold`, `tree_.value`, `apply`, `get_n_leaves()`, `get_depth()`; step-shaped predictions, no extrapolation beyond the training range; `min_samples_leaf` / `max_depth` / `ccp_alpha` for regression; tree vs line on the same test rows |
| 9.5 Feature importance | `feature_importances_` (share of the total impurity drop, sums to 1), by hand from `tree_`; ranking with `sorted(zip(...))`; summing one-hot dummies of a category; shuffling a column by hand; `permutation_importance(model, X_test, y_test, n_repeats, random_state)` on held-out rows, also on a whole Pipeline; noise columns earn false credit in deep trees; importance has no direction and is not cause; dropping weak features and rescoring |
| 10.1 Wisdom of the crowd | Averaging regressors' predictions (`np.mean(preds, axis=0)`), hard and soft vote by hand; independent errors cancel; majority of independent voters with `math.comb`; diversity (copies add nothing, `np.corrcoef` of errors); a crowd beats its worst member but not always its best; weights chosen on validation rows; no `VotingClassifier` yet (10.7) |
| 10.2 Bagging | Bootstrap samples (`np.random.RandomState(s).choice(n, size=n, replace=True)`, `df.sample(frac=1, replace=True, random_state=s)`); about 37 percent out-of-bag rows; bagging by hand (average, majority vote with an odd number of trees); `BaggingRegressor/BaggingClassifier(estimator=..., n_estimators=..., oob_score=True, random_state=0)`, `oob_score_`, `estimators_`; bagging cuts variance; more trees never overfit |
| 10.3 Random forest | Bagging plus random columns at each split (`max_features`); `RandomForestClassifier/Regressor(n_estimators, max_features, max_depth, min_samples_leaf, oob_score=True, class_weight, random_state=0)`; `estimators_`, predict_proba = mean of the trees' probabilities; forest `feature_importances_`; tree correlation; tuning max_features / depth on validation rows; a forest in a ColumnTransformer Pipeline; a threshold for a recall goal |
| 10.4 Boosting idea | Start at the training mean, stumps fitted on residuals, learning rate, a rounds loop; boosting for classes by up-weighting wrong rows with `sample_weight`; boosting lowers bias while bagging lowers variance; too many rounds or a big rate overfit; early stopping on validation rows with `np.argmin` |
| 10.5 AdaBoost and gradient boosting | AdaBoost by hand: sample weights 1/n, fit(..., sample_weight=w), weighted error, say = ln((1 - error) / error), reweighting, weighted vote; AdaBoostClassifier(n_estimators, learning_rate, random_state=0), estimator_weights_ / estimator_errors_; gradient boosting by hand (start at the mean, fit stumps on residuals, add lr times) equals GradientBoostingRegressor; GradientBoostingRegressor/Classifier(n_estimators, learning_rate, max_depth, random_state=0); staged_predict to choose the number of trees on validation rows |
| 10.6 XGBoost and LightGBM | Histogram binning (np.quantile edges + np.digitize); HistGradientBoostingClassifier/Regressor(max_iter, learning_rate, max_leaf_nodes, max_depth, l2_regularization, min_samples_leaf, random_state=0); NaN handled natively; categories via astype("category"); early_stopping=True, validation_fraction, n_iter_no_change, n_iter_; XGBoost / LightGBM names read only |
| 10.7 Voting and stacking | Hard and soft voting by hand; VotingClassifier(..., voting="hard"/"soft", weights=...), VotingRegressor; models must differ; stacking by hand on held-aside rows; StackingClassifier/StackingRegressor(estimators, final_estimator=simple model, cv=5), final_estimator_.coef_; never fit the final model on the base models' own training rows; compare against the best single model |
| 11.1 Cross-validation | `KFold(n_splits, shuffle=True, random_state)` and `split` row positions with `iloc`; `StratifiedKFold`; `cross_val_score(model, X, y, cv=..., scoring=...)` mean and std; `neg_` error scorers flipped; `cross_validate` (several scorers, `return_train_score`); folds by hand with `np.array_split`; choose a setting by CV mean on the training rows, then test once |
| 11.2 Grid search | `GridSearchCV(pipe, grid, cv, scoring)` with `step__setting` keys; `best_params_`, `best_score_`, `best_estimator_`, `search.predict` / `search.score`; `pd.DataFrame(cv_results_)`; candidates = product of list lengths, fits = candidates x folds; a list of grids; a step as a setting (`"passthrough"`); `ParameterGrid`; search on training rows, test once |
| 11.3 Randomised search | `RandomizedSearchCV(model, space, n_iter, cv, scoring, random_state)`; cost n_iter x folds; powers of 10 for C, alpha and gamma; wide random search then a small zoom grid; comparing with a grid at the same budget; `ParameterSampler`; SVC C and gamma searched together |
| 11.4 Learning curves | Learning curve by hand (fit on the first n training rows, train vs validation error); `learning_curve(model, X, y, train_sizes=[...], cv=5, shuffle=True, random_state=0, scoring=...)`, averaged with `mean(axis=1)`; neg_ scorers flipped with a minus sign; high bias vs high variance; do more rows help?; `validation_curve(model, X, y, param_name=..., param_range=..., cv=...)`, keep the validation peak |
| 11.5 Comparing models fairly | One cv object, one scoring and the same Pipeline prep for every model; `DummyClassifier(strategy="most_frequent")` / `DummyRegressor()` baselines; mean and std of fold scores; fold-by-fold differences and wins; a tie when `abs(d.mean()) < d.std()`, simpler model wins a tie; `RepeatedStratifiedKFold` / `RepeatedKFold`; nested CV vs the too-hopeful `best_score_`; choose by CV on the training part, test once |
| 12.1 Making new features | Ratios, 0/1 flags `(cond).astype(int)`, bands with `pd.cut(bins, labels)` then `get_dummies`, `np.log1p` for long tails, group averages (target encoding) learnt on training rows and inside each fold; a feature built from the target is leakage; testing a feature on the same folds and model; `FunctionTransformer(func)` as a Pipeline step |
| 12.2 Selecting features | `corrwith`, `VarianceThreshold()`, `SelectKBest(f_classif / f_regression, k)`, `mutual_info_classif(random_state=0)`; `RFE(model, n_features_to_select)`, `SequentialFeatureSelector`; `SelectFromModel(forest, threshold="mean")`; selection inside the Pipeline (selecting on all rows leaks); tuning `select__k`; kept names after PolynomialFeatures or a ColumnTransformer |
| 12.3 Fixing imbalance with resampling | Random oversampling with `sklearn.utils.resample` plus `pd.concat`; undersampling with `sample`; partial ratios; a SMOTE point `a + u * (b - a)` by hand; imbalanced-learn as code to read only; resample training rows only, inside each CV fold; compared with `class_weight="balanced"`; the ratio chosen on validation rows |
| 12.4 Text features | `TfidfVectorizer` (`idf_`, `vocabulary_`, `get_feature_names_out`); idf formula; `ngram_range`, `min_df`, `max_df`, `max_features`; top words of a row; counts vs tf-idf; reading `coef_[0]` word weights; text plus numbers in a ColumnTransformer with the text column as a string, not a list; tuning `words__ngram_range` and `words__min_df` |
| 13.1 K-means | Clustering without a label; assign step (`np.argmin`) and update step (group means), repeat until no label changes; inertia; `KMeans(n_clusters, n_init=10, random_state=0)`, `labels_`, `cluster_centers_`, `inertia_`, `predict`, `fit_predict`; StandardScaler first in a Pipeline, centres back with `inverse_transform`; `customer_id` is not a feature; profile with `groupby(labels).mean()` and sizes, sorted by a mean (group numbers are only names); `train_test_split(X)` with no y |
| 13.2 Choosing k | Inertia always falls; saving per extra group; elbow by a written rule; silhouette by hand; `silhouette_score`, `silhouette_samples`, mean silhouette per group; best k by silhouette; size floor; choose k on training rows and check on test rows with `predict` |
| 13.3 Hierarchical clustering | Agglomerative merging by hand; linkage single / complete / average / ward; `AgglomerativeClustering(n_clusters=k, linkage=...)`, `compute_distances=True`, `children_`, `distances_`; `distance_threshold`, `n_clusters_`; cut at the biggest jump as a ratio of neighbouring heights; no predict, so new rows go to the nearest group mean; silhouette to compare with KMeans |
| 13.4 DBSCAN | Core, border and noise points from eps and min_samples; neighbour counts by hand; `DBSCAN(eps=..., min_samples=...).fit(X)`, `labels_` (-1 = noise), `core_sample_indices_`; scale first; eps from the k-distance (`NearestNeighbors(n_neighbors=k).fit(X).kneighbors(X)`); min_samples about 2 x columns; DBSCAN by hand; silhouette on the non-noise rows against KMeans; noise customers listed for review |
| 13.5 Customer segmentation | `Pipeline([StandardScaler(), KMeans(n_clusters, n_init=10, random_state=0)])` on behaviour columns (never IDs); k by silhouette, then check the sizes; profiles in raw units; centres back with `inverse_transform`; naming segments by rules against the overall means; choosing a segment for an offer; new customers with `pipe.predict` (never refit); checking segments on held-out customers; DBSCAN noise set aside before KMeans |
| 14.1 Too many features | Curse of dimensionality (distances bunch up); noise columns hurt KNN more than LogisticRegression; rows per feature; as many features as rows gives train MSE 0; constant columns `nunique() == 1`; `VarianceThreshold` after MinMaxScaler (`variances_`, `get_support()`); near-copies with abs corr above 0.95; small vs wide vs Ridge on test MSE |
| 14.2 PCA | Standardise, then `PCA(n_components=k)`: `fit_transform` scores, `components_` weights (biggest-size weight positive), `transform` for new rows, `inverse_transform` and the rebuild error; PC1 by hand from `np.cov` + `np.linalg.eigh` with the sign flip; scores are uncorrelated; on raw columns the biggest unit takes PC1; PCA in a Pipeline before a model, k chosen by CV |
| 14.3 Explained variance | `explained_variance_` and `explained_variance_ratio_`; running total `np.cumsum`; smallest k for a target; `PCA(n_components=0.95)` and `n_components_`; eigenvalue-above-1 rule; scree and elbow; lost share = rebuild share; k by `GridSearchCV` over `pca__n_components`; kept share on test rows; KMeans on PCA scores judged by silhouette |
| 14.4 Seeing high-dimensional data | 2-D PCA map: axis ranges, group means, share shown, axes named from `components_`; cluster on the full data and only draw on the map; `NearestNeighbors(n_neighbors=2).kneighbors`; `sklearn.manifold.trustworthiness`; `TSNE(n_components=2, perplexity=..., random_state=0)` on small samples only; `plt.scatter` as code to read |
| 15.1 Anomaly detection | Anomalies found without labels; z-score with abs(z) > 3; several wild values hide each other, IQR fences stay robust; IsolationForest(contamination, random_state=0): fit_predict -1 odd / 1 normal, score_samples; LocalOutlierFactor(n_neighbors, contamination), LOF = -negative_outlier_factor_, scale first; contamination is a guess of the odd share; novelty=True in a Pipeline; checking flags with precision/recall or AUC when a few labels exist; dropping flagged training rows before fitting |
| 15.2 Market basket analysis | One-hot basket table ((pd.crosstab(bill, item) > 0).astype(int)); support, confidence (with a direction), lift; apriori by hand with itertools.combinations; rules with several items on the left; filtering by min_support, min_confidence and lift; rows turned into items by conditions; words as baskets with CountVectorizer(binary=True, stop_words="english"); mlxtend named as code to read only |
| 16.1 Trend and seasonality | Time series in time order; `diff()`, `shift(12)`, `rolling(12).mean()` trend; straight-line trend with LinearRegression on t; seasonal effect per calendar month (`pd.to_datetime(...).dt.month`); residual = value - trend - seasonal; seasonally adjusted values; `autocorr(lag=12)`; additive vs multiplicative (named) |
| 16.2 Splitting by time | Never shuffle: `iloc[:-k]` / `train_test_split(..., shuffle=False)`; naive and seasonal naive baselines; `TimeSeriesSplit(n_splits, test_size, gap, max_train_size)`, also as cv in `cross_val_score`; walk-forward; shuffled splits too hopeful; target-based features must be shifted; choose on time folds, test once |
| 16.3 ARIMA basics | Stationarity; `diff()` and `diff(12)`; AR(p) by hand from `shift` lags and LinearRegression; `np.linalg.lstsq`; recursive forecasts; undoing differences; choosing p on the newest rows; ARIMA(p, d, q), MA, SARIMA, statsmodels read only |
| 16.4 Forecasting with ML | A series as a supervised table: lag features, shifted rolling means, features known in advance (festival, month); time split; feature sets compared on the same rows; `GridSearchCV` / `cross_val_score` with `TimeSeriesSplit`; tree models predict the change y - lag12; recursive vs one-step forecasts (`pd.DateOffset`); direct forecasting and LightGBM/XGBoost named |
| 17.1 Content-based recommendations | Items as scaled vectors (StandardScaler, OneHotEncoder in a ColumnTransformer, TfidfVectorizer for text); cosine similarity by hand and `cosine_similarity`; leave the item itself out (`np.fill_diagonal`); top k with `np.argsort(-row)`; user profile = mean of liked vectors, seen items removed; feature weights after scaling; cosine vs `euclidean_distances`; offline check on a held-back column |
| 17.2 Collaborative filtering | User-item ratings table (0 = not rated, `replace(0, np.nan)`); user-based and item-based similarity-weighted averages; mean-centring and adjusted cosine; item-average baseline; leave-one-out check with MAE; matrix factorisation by gradient descent on known cells; cold start with a popularity fallback; Surprise and implicit named only |
| 18.1 Explaining predictions | Local vs global; linear contributions `coef * (x - mean)`; what-if on a copied row; counterfactual search on one feature; `permutation_importance` on test rows; `partial_dependence(..., custom_values=..., method="brute")` and by hand; ICE curves; exact Shapley values by hand; mean absolute contribution as a global view; never rank by raw coefficients; SHAP code to read only |
| 18.2 Fairness and bias | Groups from course columns (age band with np.where / pd.cut, churn plan), kept out of X; selection rate per group, approval gap, four-fifths ratio; base rates and rows per group; equal opportunity (recall per group) on test rows via `.loc[X_test.index, ...]`; proxies found by correlation; dropping the group column does not remove bias; one threshold per group chosen on validation rows; fairlearn named as code to read only |
| 18.3 Model cards | Card sections (version, intended use / not for, data, evaluation, per group, limits, change log); data numbers; test metrics next to `DummyClassifier`; metrics per group and the weakest group; `cross_val_score` mean, std, min, max; training ranges and test rows outside them; the card as a dict; v1 vs v2 change log |
| 19.1 Saving a model | `pickle` and `joblib` (read in the step-through), `pd.to_pickle` / `pd.read_pickle` to a file or `io.BytesIO` in practice; check loaded predictions equal the original's; save the whole Pipeline; a bundle dict (model, features, version, test score, `sklearn.__version__`); reorder new rows with the saved feature list; save `best_estimator_`; one file per version; load pickles only from trusted sources |
| 19.2 A prediction API | JSON request and response (`json.loads`, `json.dumps`); a predict function with `pd.DataFrame([request])[cols]`; validation answered with 200 or 422 and error lists; batch requests; optional fields filled by the Pipeline's `SimpleImputer`; warnings for values outside the training range; a drift check over a request log; load the model once; FastAPI, pydantic, uvicorn and a `/health` endpoint as code to read |
| 19.3 A demo app | Widgets from the training data (slider ranges, dropdown options); clipping typed inputs; one predict function; a likely range of plus or minus the test MAE; what-if views; the same input in every category; one-at-a-time explanation; searching for the input change that flips a decision; uploaded CSV via `io.StringIO`; Streamlit and Gradio as code to read |
| 20.1 Project - flat price predictor | The project order: first look, drop duplicates and missing labels before the split, typos by rupees per sqft, mean baseline, one ColumnTransformer, comparison with one KFold and a `DummyRegressor`, `GridSearchCV` on the forest, test once, `permutation_importance`, errors by group and the worst row, refit on all clean rows |
| 20.2 Project - loan default model | End-to-end loan classifier: drop duplicates before the split, stratified split, dummy baseline, loan_to_income feature, imputer + scaler + logistic Pipeline, model choice by CV AUC, threshold from a recall goal and from the cost of mistakes, permutation importance, GridSearchCV over C and class_weight, one test, decisions for new applicants |
| 20.3 Project - telecom churn | End-to-end churn model: churn rate by plan and complaints, ColumnTransformer, beating the dummy, class_weight="balanced", logistic vs forest vs boosting by CV AUC, a top-K call list, engineered features judged by CV, threshold from the profit of an offer, a tuned forest vs the line |
| 20.4 Project - customer segments | End-to-end segmentation: cleaning, scaling, KMeans in a Pipeline, PCA 2D map, centres in real units, k by silhouette, naming segments, DBSCAN to set odd customers aside, checking segments on new customers, agreement with Ward clustering, placing new customers |
| 20.5 ML interview questions | Short model answers to the most asked ML interview questions; coding-round tasks from scratch with numpy: MSE/MAE, confusion matrix, accuracy/precision/recall, split, gradient descent, k-NN, one k-means step, AUC by counting pairs, K-fold, logistic regression, a Gini stump |

Conventions every lesson keeps (3.3 depends on them):

- **Cost** is the mean squared error with no 1/2: `np.mean((w * x + b - y) ** 2)`. So the gradients are
  `dw = 2 * np.mean(error * x)` and `db = 2 * np.mean(error)` with `error = w * x + b - y`. 3.2 must define the cost
  this way.
- In hand-written examples the area is in thousands of square feet (`x = area_sqft / 1000`) so the numbers stay small.
- pandas 3 (also in the browser) gives text columns the dtype `str`, not `object`: never test `dtype == object`; use
  `pd.api.types.is_numeric_dtype`.
- In a generated `sms.csv`, quote any text that contains a comma, or `pd.read_csv` fails.
- `Lasso` and `ElasticNet` always get `tol=1e-6` (with the default the solver stops early and printed numbers drift).
- Never glue a comma or `%` to a printed number (`12.3,` or `45%`): the tolerance check splits the output on spaces.
  Write the word percent, and put no comma after a number. One exception: JSON printed with `json.dumps` (19.2, a
  prediction API's requests and responses) keeps its commas, because that is what JSON looks like. Such a number is
  compared exactly (the tolerance cannot read `73.6,`), so the program rounds it, and the generator checks that every
  rounded value sits well away from a rounding edge.
- A model or split that shuffles always gets `random_state` (0 in examples, 42 for `train_test_split` in assignments,
  or what the task says).
- Clustering results (group sizes, group means, profiles) are printed sorted by a mean or by size, never by group
  number: the numbers KMeans, AgglomerativeClustering or DBSCAN give the groups are only names and change with the
  data or the version.
- A vectorizer (`CountVectorizer`, `TfidfVectorizer`) in a `ColumnTransformer` takes the text column as a string,
  `("words", TfidfVectorizer(), "text")`, never as a list `["text"]` (a list hands it a table, not one text per row).
- The step-through's `goal` is one line of at most 240 characters (checked).
- Rules and links between items are written in words ("if tea then sugar"), never with an arrow, also in code
  comments and printed output.

## 2. The course datasets (`content/mlcourse/datasets.json`)

Six small made-up datasets, used across the whole course so students meet the same columns again and again. Each has
a file name, the meaning of every column, its target and a 20-row sample. Practice problems make their own rows with
the **same file name and the same columns** (a subset is fine; checked), so a student who learnt `flats.csv` once
can read any flats problem.

| File | Rows are | Columns | Target |
| --- | --- | --- | --- |
| `flats.csv` | Flats for sale in one city | `area_sqft, bedrooms, age_years, locality, price_lakh` | `price_lakh` (regression) |
| `loans.csv` | Personal loan applicants | `age, income_lakh, loan_lakh, credit_score, years_employed, defaulted` | `defaulted` 0/1 |
| `churn.csv` | Sitara Telecom customers | `tenure_months, monthly_bill, data_gb, complaints, plan, churned` | `churned` 0/1 |
| `customers.csv` | Godavari Stores customers | `customer_id, age, annual_income_lakh, spend_score, visits_per_month` | none (clustering) |
| `sms.csv` | SMS messages | `label, text` | `label` spam / ham |
| `sales.csv` | Godavari Stores sales, one row per month in time order (2021-01 to 2024-12) | `month, sales_lakh, festival` | `sales_lakh` (time series, Chapter 16) |

Data note: every value is made up, generated with a fixed seed so it looks real (bigger flats cost more, Station Road
is cheaper than Lake View, low credit scores default more, customers with more complaints churn more, spam talks about
prizes and links, shop sales grow each year and rise in the festival month). Localities are Kaveri Nagar, Lake View, Mango Garden and Station Road. Prices, incomes, loans and sales are in lakh rupees,
bills in rupees. A problem may add a missing value or an outlier on purpose
when its lesson is about them (2.2, 2.3); say so in the prompt.

## 3. Where things live

| What | File |
| --- | --- |
| Course order (Start here, chapters, lessons, numbers, exam rules) | `content/mlcourse/order.json` |
| The 96 video file names | `content/mlcourse/videos.txt` |
| The six datasets | `content/mlcourse/datasets.json` |
| Step-through (Understand) and new words | `content/courses/ml/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/ml/extras/<id>.json` |
| Intro card, 10 practice problems, the assignment | `content/mlcourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/ml/quizzes/ml-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here (0.1 to 0.4, four videos with read-along pages) | `content/mlcourse/start/*.json` |

Chapter 0 of the syllabus is Start here: 0.1 to 0.4 are videos with a read-along page, no practice and no quiz. Then
Chapters 1 to 20, 92 lessons (96 video slots in all). Lesson ids are `ml-<chapter>-<n>` (`ml-3-3` is 3.3 Gradient
descent). There is no quick check and there are no grand assignments. A lesson is finished when its course file has
`"finished": true`; then all three of its files are checked. When a chapter is finished, add its quiz id
(`"quiz": "ml-q<n>"`) to that chapter in `content/courses/ml/course.json`, and run
`cd backend && uv run python scripts/dsacourse_keys.py --course ml` so the server knows the new lessons.

## 4. Lesson anatomy (every lesson, in this order)

1. **Intro card** (course file `intro`): a picture (`caption`), a one-line `example`, the `name` and a one-line
   `definition`, and `usedIn` with Indian uses.
2. **Watch**: the video (until it is uploaded, the step-through stands in).
3. **Understand** (step-through, 4 to 7 steps). Together the steps cover: what it is (picture), why it is needed,
   where it is used (Indian examples in the text), how it works step by step (code steps), 2 to 3 worked examples
   with numpy or scikit-learn code that the frames explain line by line, one `guess` step (the check question), one
   `mistake` step (the common mistake and its fix), and the last step names the idea. Then `keyPoints` and `recap`.
4. **Cheat sheet** and **5-question quiz** (extras).
5. **Practise**: 10 problems, 4 Easy, 4 Medium, 2 Hard.
6. **Assignment**: 1 bigger problem (Medium or Hard) that joins this lesson with earlier ones, usually a small
   end-to-end task on a course dataset (read, clean, split, fit, score).

Difficulty mix inside the 10: Easy = one idea, a few lines, a formula or one scikit-learn call. Medium = a loop, two
ideas together, or a decision from numbers. Hard = a small workflow (split, pipeline, compare) with careful output.

## 5. Practice: Python programs with numpy, pandas and scikit-learn, on CSV files

Every practice problem and assignment is a Python program with `"packages": ["numpy", "pandas", "scikit-learn"]`
(pandas always; the other two as needed). The browser's Python (Pyodide: numpy 2.4, pandas 3.0, scikit-learn 1.8)
loads them before the program runs (`lib/coding/engine-coding.js`, `PACKAGE_SETUP` in `lib/coding/harnessStdio.js`).
The practice screen is the same unified coding layout as every course: Description (with 3 worked examples),
Tutorial, Hints, Discuss, My submissions, Run and Submit.

- The data is a course CSV in the test's `files` (`{ "flats.csv": "area_sqft,...\n..." }`), written into the
  program's folder before it runs. The program reads it with `pd.read_csv("flats.csv")` and prints its answer.
  **Every test has its own file** with other rows (other sizes, ranges, edge cases), so a program that prints a fixed
  answer fails the hidden tests (checked: printing the first example's answer must fail). The problem's `files` are
  the first test's.
- **Numbers with decimals need a `tolerance`** (absolute, for example `0.01` when the task prints 2 decimals, `0.1`
  for 1 decimal): a printed number within it of the expected one still passes, so the last digit may differ between
  numpy versions or the order of a sum. Words, labels and line counts must still match exactly. The checker refuses a
  problem whose output has decimals and no tolerance. Say the rounding in the prompt ("2 decimals, f\"{x:.2f}\"").
- **Random models get `random_state`.** Any split or model that shuffles (`train_test_split`, `SGDRegressor`, forests,
  `KMeans`, ...) must be given `random_state` in the solution and in the prompt (checked), so every run prints the
  same thing. Choose test data where the answer does not sit on a knife edge (a decision far from its threshold).
- Print plain values: `round(x, 2)`, f-strings, `int(n)`. Never print a dtype, a Series' `Name: ..., dtype` line, a
  numpy repr (`np.float64(3.0)`), `nan` or `inf` (all checked).
- Imports: numpy, pandas, scikit-learn and the Python standard library only (checked). The solution starts
  `import pandas as pd`.
- Problem fields are the Data analysis course's (see `content/courses/da/WRITING.md` section 2), plus `tolerance`.
  Ids `<lesson>-q1` to `-q10`, the assignment `<lesson>-q11`; display `3.3.1` ... `3.3.10`, the assignment
  `Assignment 3.3`. At least 5 tests (we write 6), the first 3 are the examples, each with a `why` that walks through
  the numbers. Hints: idea, approach, outline. Tutorial: 2 to 6 steps and a why. A `mistake` (text, why).
- **Every number is computed by running code**, never typed: write a generator script that builds the rows, runs
  the solution on each test and fills `out` and the example `why` texts.
- `lib/mlcourse/solutions.test.js` runs every solution, starter and "printed answer" in python3 with numpy, pandas 3
  and scikit-learn and the same harness as the browser (skipped where python3 lacks them; install scikit-learn 1.8 to
  run it). The solution must pass every test; the starter and a printed first answer must fail.

## 6. The step-through (`content/courses/ml/lessons/<id>.json`)

4 to 7 steps with stages in order `picture`, `code`, `name` (the last step is `name`), exactly one `guess` and one
`mistake` step, 1 to 6 new words (Telugu first), 3 to 6 key points and 2 to 4 recap lines. Every step is
`"program": true`: `prompt` is the code (the data built inline with `np.array` or `pd.DataFrame({...})` so it is on
screen; at most 40 lines) and `answer` what it really prints (the generator runs it). `frames` and `revealFrames` are
written by `node scripts/ml-steps.mjs <id>`; never by hand. Step text at most 700 characters: explain the code line by
line there.

## 7. Cheat sheet and quiz (`content/courses/ml/extras/<id>.json`)

3 to 6 key points, 1 to 5 Python examples (`{ code, note }`), 1 to 3 mistakes, and exactly 5 MCQs with 3 or 4
options, one right answer (vary its position) and an `explain`. **A cheat sheet example never solves a practice
problem of the same lesson**: use other variable names and other data (for example rent instead of price), and keep
examples short pieces, not whole programs. This is checked twice: `lib/lessons/cheatSheetLeak.test.js` (no example
shares most of its code with a solution) and `lib/mlcourse/solutions.test.js` (each example is run against every
problem and must fail).

## 8. Chapter quizzes and the exam

- Chapter quiz: `{ "id": "ml-q3", "course": "ml", "chapter": 3, "title": "Chapter 3 quiz: Linear regression",
  "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions spread over the chapter's lessons, no
  answers in the file. The answers go in `backend/app/lessons/quiz_keys.json` under `quizzes.ml-q3`. Until a
  chapter's quiz is written, the chapter lists no quiz and the course page shows it as coming soon.
- The final exam (`content/courses/ml/exam.json`): it opens only when every chapter is done, 85 percent to pass, 3
  tries, 24 hours between. Passing it earns the course certificate. The bank has 60 multiple-choice questions, 3 per
  chapter (ids `ml-ch<n>-m1` to `-m3`); a try takes 30 of them in 75 minutes, 6 from each block of four chapters
  (`settings.mix`). The answers are in the file but no browser code imports it: `scripts/lesson_extras.py` copies it
  to `backend/app/lessons/course_tests.json` and the server marks the paper. Every number in a question is computed
  and checked by a script, like the chapter quizzes.

## 9. Checks

```
node scripts/ml-steps.mjs
npx vitest run src/lib/mlcourse src/lib/lessons/cheatSheetLeak.test.js src/pages/me/courses/mode/MlCourseMode.test.jsx
cd ../backend && uv run python scripts/dsacourse_keys.py --course ml && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_mlcourse.py
```
