# Writing the Deep learning course

This guide is for everyone who writes Deep learning course content. Follow it exactly: the tests check most of it
(`src/lib/dlcourse/*.test.js`, with the GenAI engineering course's rules, `src/lib/gecourse/check.js`, and this
course's own rules in `src/lib/dlcourse/check.js`). The course is built like Machine learning
(`content/courses/ml/WRITING.md`); where they differ, this file says so. The finished sample is 13.2 Self-attention
step by step: copy its shape.

## 0. Who we write for

College students in Andhra Pradesh and Telangana who know Python (nm7 Python course), numpy and pandas (Data
analysis) and the machine learning basics (nm7 Machine learning course: features and labels, train and test, cost,
gradient descent, overfitting), and nothing about neural networks yet. Telugu-first, long format.

- Short sentences, one idea per sentence, no word used before it is explained.
- **Telugu leads every sentence.** Every sentence starts in Telugu; English appears only for technical words. Never
  write an English sentence followed by its Telugu in brackets. A step's text opens with a Telugu sentence.
- **Every new word: Telugu first, then the English term.** In the lesson text write the Telugu words first and the
  English term in brackets: "శ్రద్ధ భారాలు (attention weights)". Each step-through file has `words`, 1 to 6 entries
  `{ "te": "స్వీయ శ్రద్ధ", "en": "self-attention", "meaning": "..." }` (`te` in Telugu script, at most 60 characters).
- **Indian examples.** Where a method is used: UPI fraud checks, crop disease photos from a farmer's phone, Telugu
  voice assistants, product review sorting on a shopping app, electricity demand for a city's power company, reading
  handwritten forms and PIN codes, Aadhaar-style face match at a counter. Describe the kind of work ("a shopping app",
  "a power distribution company"), never a real company, bank, app or brand.
- **Made-up names only.** People: Asha, Ravi, Priya, Kiran, Sneha, Arjun, Meena. Places and businesses: the
  datasets' own (Kaveri Nagar, Lake View, Mango Garden, Station Road for flats; "a made-up shopping site"; "a
  made-up town" for power; "made-up farms" for leaves).
- No emojis, no arrows (`->`, `=>` or the arrow sign), no check marks, no links out of nm7. Plain hyphens only. Write
  "A then B" or "A gives B", also in code comments and printed output.
- Lesson titles are fixed: they match the video files (`content/dlcourse/videos.txt`, "<number> <title>.mp4", which
  Admin's Upload many matches). Never change a title in `order.json`, `course.json` or `videos.txt` (checked against
  the syllabus).

## 1. Numbers must match the videos

The videos are recorded separately with real PyTorch runs. Where a lesson's text reports a result, it reports the
video's number, as the video's result ("వీడియోలో PyTorch run లో ..."), never a new number. Anything not measured in a
video is labelled as an example ("ఉదాహరణకు", "an example"). Practice problems compute their own numbers with numpy on
the course data, and those numbers are whatever the generator prints.

| Lesson | The video's result (use exactly) |
| --- | --- |
| 8.2 Dropout | test accuracy 88.4 percent without dropout, 89.2 percent with |
| 8.3 Weight decay | test loss 0.403 without, 0.350 with |
| 8.5 Data augmentation | shifted digits: 45 percent without augmentation, 90 percent with |
| 9.1 Why images need CNNs | CNN 5,130 weights, 98 percent centred / 61 percent shifted; dense 8,970 weights, 97 percent / 45 percent. The CNN is `Conv2d(1, 16, 3, padding=1)`, ReLU, `MaxPool2d(2)`, `Conv2d(16, 32, 3, padding=1)`, ReLU, `AdaptiveMaxPool2d(1)` (global MAX pooling, not average), Flatten, `Linear(32, 10)`, trained with Adam, lr 0.003, 20 epochs; the dense net is 64-64-64-10 |
| 11.3 LSTM and GRU | with 32 units: RNN 1,120, GRU 3,360, LSTM 4,480 weights |
| 11.4 Electricity demand forecast | error: last hour 4.23, linear 1.84, RNN 1.97, LSTM 1.82. Nearly a tie with linear: say so honestly, the LSTM is not clearly better |
| 13.2 Self-attention step by step | words A [1, 0], B [0, 1], C [1, 1]: A's weights about 0.4, 0.2, 0.4 and new A about [0.8, 0.6] (exactly 0.4011, 0.1978, 0.4011 and [0.8022, 0.5989] with Q = K = V = X and scores divided by the square root of 2) |
| 13.4 The transformer block | one block has 3,152,384 weights (d_model 512, 8 heads, feed-forward 2048) |
| 14.1 BERT and GPT families | fill-mask with `distilbert-base-uncased` on "I drink a cup of [MASK] every morning.": coffee 54 percent, tea 18 percent, water 7 percent, wine 4 percent. `distilgpt2` wrote "Hyderabad is famous for its high-speed rail network": fluent but false (teach that a decoder learns the next word, not facts) |
| 14.2 Hugging Face pipelines | `distilbert-base-uncased-finetuned-sst-2-english` called "Wow, it broke in one day" POSITIVE 99.9 percent: sarcasm fails |
| 14.3 Fine-tuning for Telugu reviews | `distilbert-base-multilingual-cased`, AdamW lr 3e-5, batch 8, 8 epochs, 40 training reviews, 12 test reviews right: 6 before, 11 after epoch 1, 6 after epoch 2, 12 after epoch 4, 12 after epoch 8 (the dip shows how noisy 12 test reviews are); simple letter-piece counting also gets 12 of 12, so never claim 100 percent accuracy or that fine-tuning beat the simple method |
| 15.1 Autoencoders | rebuild error 0.018 (autoencoder) vs 0.025 (PCA), both with 8 numbers |
| 16.3 Making models smaller | file 2.68 MB to 0.68 MB in 8-bit; accuracy 91.4 percent to 91.2 percent |
| 17.3 Project - demand forecast | day-ahead error: yesterday 5.5, linear + weather 3.4, LSTM + weather 1.4. Say that the demand and the weather are both made up (simulated), and that the model was given tomorrow's actual (simulated) temperature instead of a forecast, so in real life the error would be higher. Never call the weather real |

Checked with the torch interpreter (section 8), may be used: `nn.TransformerEncoderLayer(512, 8, 2048)` has
3,152,384 weights = 4 x (512 x 512 + 512) = 1,050,624 for attention (`nn.MultiheadAttention(512, 8)`) + 512 x 2048 +
2048 + 2048 x 512 + 512 = 2,099,712 for the feed-forward part + 2 x 2 x 512 = 2,048 for two layer norms. 11.3's counts
are `nn.RNN(1, 32)`, `nn.GRU(1, 32)` and `nn.LSTM(1, 32)`: 32 x (1 + 32 + 2) x k with k = 1, 3, 4 (1 input feature;
PyTorch keeps two bias vectors per gate).

## 2. Crop disease lessons (9.5, 17.1) and the leaves data

The model only sorts photos into healthy, leaf spot and blight, for learning. Never name a spray, a chemical, a
medicine or a dose, not even as an example. Always end with: for a real diagnosis and treatment, the farmer takes the
leaf to the local agriculture office ("స్థానిక వ్యవసాయ కార్యాలయం"). An app's output says the same.

## 3. The lesson order and "nothing before its lesson"

A lesson may only use what was taught in it or earlier. The course order is `content/dlcourse/order.json`. This table
says what each lesson teaches (may be used from there on). When you write a lesson, keep to it; if a lesson teaches
more or less, change its row in the same pull request.

| Lesson | Teaches (may be used from here on) |
| --- | --- |
| 0.1 What is deep learning | A network of many small units in layers learns features from raw data (pixels, words, sound); no code |
| 0.2 Deep learning vs machine learning | Hand-made features vs learned features; DL needs more data and compute; when ML is enough (small tables) |
| 0.3 Deep learning around you in India | Where DL is used (crop photos, voice in Telugu, reviews, forms, demand); no code |
| 0.4 Your tools - Colab and PyTorch | Google Colab (GPU runtime), `import torch`, practice here is numpy in the browser; the six steps of a lesson |
| 1.1 Vectors and matrices | `np.array`, `shape`, `ndim`, `reshape`, rows as examples, matrix `@` vector, `T`, element-wise `+ - * /` |
| 1.2 Dot product | `np.dot` / `@` for two vectors, sum of products, similarity, length `np.linalg.norm`, cosine similarity |
| 1.3 Derivatives as slope | Slope of a curve by a tiny step `(f(x + h) - f(x)) / h`, derivative rules for x squared and w * x + b; autograd shown read only (taught in 5.2) |
| 1.4 The chain rule | Derivative of a function of a function, multiplying local slopes, checking by a tiny step; autograd shown read only (taught in 5.2) |
| 2.1 One neuron | Inputs, weights, a sum and an output: `z = w @ x + b`; a neuron as a tiny linear model |
| 2.2 Weights and bias | What a weight and a bias do (tilt and shift), many inputs, each input's contribution `w * x`, a batch with `X @ w + b`; `nn.Linear(3, 1)` read only (taught in 5.3) |
| 2.3 Activation functions | step, sigmoid, tanh (`tanh(z) = 2 * sigmoid(2z) - 1`), ReLU (`np.maximum(0, z)`), why a non-linear function is needed; an activation's slope by a tiny step |
| 2.4 Perceptron and its limit | Perceptron rule `w += lr * (y - pred) * x`, epochs, the decision line; AND/OR learned, XOR not (one straight line: a grid search finds at best 3 of 4) |
| 3.1 Layers | A layer = many neurons: weight matrix (in x out), `X @ W + b`, layer sizes, counting weights; `np.column_stack`; `nn.Linear` keeps its weight as (out, in), read only |
| 3.2 Forward pass | Layer after layer with activations; hidden layer; shapes through the network; XOR solved by hand weights; a sigmoid output; `nn.Sequential` read only |
| 3.3 Loss functions | MSE for numbers, softmax `np.exp(z) / np.exp(z).sum(axis=1, keepdims=True)` (with the row max subtracted), cross-entropy `-np.log(p[y])`, binary cross-entropy; `np.clip` before `np.log`; `F.cross_entropy` takes logits, read only |
| 3.4 Why depth helps | Wide vs deep, features built on features, counting weights of deep vs wide networks; `np.diff`, `np.linspace`, `np.outer`; `p.numel()` read only |
| 4.1 Gradient descent recap | Gradient, learning rate, update `w -= lr * dw`, loss curve (from the ML course, in numpy); the vector gradient `2 * X.T @ err / n` |
| 4.2 Backpropagation | The chain rule backwards through layers; local gradients; `dW = np.outer(x, dz)`, `db = dz`, `dx = W @ dz`; `p - y` for sigmoid plus binary cross-entropy; `dZ = P - Y` for softmax plus cross-entropy |
| 4.3 Backprop by hand | A 2-layer network's gradients in numpy (`dW2 = H.T @ dZ / n`, ReLU mask), a full training step, gradient check by a tiny step; standardising inputs as in the ML course (4.3.10) |
| 4.4 Vanishing and exploding gradients | Products of small or big slopes through depth; sigmoid's 0.25 limit; ReLU; gradient clipping `np.clip` / by norm; ReLU weights scaled by `np.sqrt(2)` as a preview, the reason taught in 7.4 |
| 5.1 Tensors | `torch.tensor`, `dtype`, `shape`, `.numpy()`, `torch.from_numpy`, device (read in Colab); numpy equivalents in practice |
| 5.2 Autograd | `requires_grad=True`, `loss.backward()`, `.grad`, `torch.no_grad()`, zeroing grads; numpy practice checks gradients by hand with the two-sided tiny step `(f(w + h) - f(w - h)) / 2h` |
| 5.3 Building a model with nn.Module | `nn.Module`, `__init__` / `forward`, `nn.Linear`, `nn.ReLU`, `nn.Sequential`, `parameters()` and counting them |
| 5.4 The training loop | forward, loss, `zero_grad`, `backward`, `step`, epochs; `nn.CrossEntropyLoss` takes logits; `torch.optim.SGD` and `nn.MSELoss` read only; numpy loop in practice with `P[np.arange(n), y]` and `dZ = (P - Y) / n` |
| 5.5 Datasets and DataLoaders | `Dataset` (`__len__`, `__getitem__`), `DataLoader(batch_size, shuffle)`, `drop_last`; `TensorDataset` read only; mini-batches with numpy index slices and a seeded `rng.permutation(n)` every epoch in practice |
| 6.1 Digits with a neural network | 64 pixels to 10 classes: scale by 16, one-hot, train, accuracy, a confusion count; the digits data |
| 6.2 Flat prices with a neural network | Regression network: scale inputs and target, MSE, undo the scaling, compare with linear regression |
| 6.3 Saving and loading a model | `state_dict`, `torch.save` / `torch.load`, `load_state_dict`, `model.eval()`; numpy `np.savez` / `np.load` with `io.BytesIO`, weights as JSON with `tolist()`, shape checks before loading, saving the scaling numbers with the weights, a checkpoint with its epoch |
| 7.1 Optimisers - SGD, momentum, Adam | SGD, momentum (velocity), Adam (m, v, bias correction) update rules by hand; `torch.optim.SGD/Adam` |
| 7.2 Learning rate and schedules | Too big / too small learning rates, a learning-rate range test, step decay, cosine schedule, warm-up (and warm-up then cosine); `lr_scheduler` read only |
| 7.3 Batch size and epochs | Steps per epoch `ceil(n / batch)`, full-batch vs mini-batch vs one row, noise in the loss curve (a batch gradient's noise falls like 1 / sqrt(batch)), `drop_last` with 5.5's shuffle every epoch (taught in 5.5, used here) |
| 7.4 Weight initialisation | All-zero weights fail (symmetry, counted with `np.unique(..., axis=1)`), Xavier `sqrt(1 / n_in)` and He `sqrt(2 / n_in)` scales with a seeded rng; `nn.init` read only (`xavier_normal_` uses `sqrt(2 / (n_in + n_out))`) |
| 7.5 Batch normalisation | Normalise per feature over the batch, gamma and beta, running mean and variance in eval (PyTorch's running variance uses n - 1, `ddof=1`), a bias before batch norm cancels out; `nn.BatchNorm1d` read only |
| 8.1 Spotting overfitting in curves | Train vs validation loss per epoch, the gap, the best epoch by `np.argmin`; a verdict (underfit, good fit, overfit); smoothing a noisy curve |
| 8.2 Dropout | Dropout mask with keep probability and scaling by 1 / keep (inverted dropout), the average over many masks, backward through the mask, off in eval; `nn.Dropout` |
| 8.3 Weight decay | Loss + lam * sum of squared weights, `dw + 2 * lam * w`, the bias not decayed, lam chosen by validation; `weight_decay=` in the optimiser (it plays the part of 2 * lam; `AdamW` named once) |
| 8.4 Early stopping | Patience, `min_delta`, keep the best weights (`w.copy()`; `copy.deepcopy(model.state_dict())` read only), stop after k epochs without improvement, stopping on accuracy |
| 8.5 Data augmentation | Shifting, flipping and noise on 8 x 8 digits with `np.roll` and a seeded rng; split first, then augment training rows only |
| 9.1 Why images need CNNs | Dense layers do not know neighbours (flat position `r * w + c`, the pixel below is w places on); shuffling pixels and weight rows together changes nothing; a shifted digit breaks a dense net; weight sharing; weight counts (dense `i x o + o`, conv `cout x (cin x k x k + 1)`); a nearest-template classifier; the video's CNN read only (it ends in global max pooling, `nn.AdaptiveMaxPool2d(1)`, taught in 9.3) |
| 9.2 Convolution and filters | 2-D convolution by hand (slide, multiply, sum), edge filters (`v` and `v.T`), output size `(n - k + 2p) // s + 1` (rounded down), padding with `np.pad`, stride, `range(n - k + 1)`; several channels summed with one bias; the strongest place with `np.unravel_index`; `F.conv2d` read only |
| 9.3 Pooling | Max and average pooling by hand (loops and the reshape trick, `axis=(1, 3)`), output size `(n - k) // s + 1`, what pooling keeps when a stroke moves; global average pooling `maps.mean(axis=(1, 2))` and global max pooling `maps.max(axis=(1, 2))` (the video's CNN); `nn.MaxPool2d`, `nn.AvgPool2d`, `nn.AdaptiveAvgPool2d(1)`, `nn.AdaptiveMaxPool2d(1)` read only |
| 9.4 Building a CNN | Conv, ReLU, pool, global pooling or flatten, dense; shapes and weight counts layer by layer; a conv layer with many channels and filters (`np.pad(x, ((0, 0), (p, p), (p, p)))`); a whole forward pass in numpy; `nn.Conv2d`, `nn.MaxPool2d`; features divided by fixed numbers |
| 9.5 Crop disease classifier | Leaves data end to end, class balance and the majority baseline, scaling by fixed divisors, a softmax model, per-class accuracy and the confusion count, nearest class mean, a spot filter, the app message with the agriculture office rule (section 2) |
| 10.1 LeNet to ResNet | LeNet, AlexNet, VGG (two 3 x 3 layers see a 5 x 5 patch, the receptive field), ResNet ideas; the skip connection `out = ReLU(F(x) + x)` and its gradient `1 + F'`; a projection skip `x @ Ws` (a 1 x 1 conv) when sizes change; counting weights; `torchvision.models` counted with `weights=None`, read only |
| 10.2 Transfer learning | Pretrained features, freezing layers (`requires_grad = False`, read only), a new head; numpy: a fixed feature matrix computed once plus a trained softmax head; frozen and trained weight counts; inputs prepared exactly as in pretraining |
| 10.3 Fine-tuning a pretrained model | Unfreezing the last layers, a small learning rate, a bigger one for the head (layer-wise learning rates, optimiser param groups read only), two-stage training (head first, then unfreeze), forgetting the old task; `torchvision.models` read only |
| 11.1 Why order matters | Sequences, windows of past values, building (X, y) with slices, a time split; baselines: last hour (lag 1), same hour yesterday (lag 24), the window average; the mean absolute error (MAE) `np.abs(pred - y).mean()`; error by horizon; the power data; `tensor.unfold` read only |
| 11.2 Recurrent networks | Hidden state `h = tanh(x @ Wx + h @ Wh + b)` step by step, unrolling, an output at every step (many-to-many), a batch of sequences (`h` is (n, H)), the gradient through time as a product of slopes, weight count `d * H + H * H + H` (+ H in PyTorch); `nn.RNN` read only |
| 11.3 LSTM and GRU | Gates (forget, input, output; update, reset) with sigmoid, the cell state, the GRU in PyTorch's form, the gates side by side in PyTorch's order i, f, g, o; weight counts `H * (d + H + 2)` per set, also for stacked layers (section 1); `nn.LSTM`, `nn.GRU` read only |
| 11.4 Electricity demand forecast | Scaling with the training hours only, windows, baselines (last hour, linear with scikit-learn's `LinearRegression`), MAE in MW (taught in 11.1), a temperature feature, forecasting several hours ahead, an honest results table; the honest near-tie (section 1); the forecaster `nn.LSTM(1, 32)` + `nn.Linear(32, 1)` (4,513 weights) read only |
| 12.1 Tokens | The course rule `text.lower().replace(",", " ").split()`, a vocabulary (`<pad>` 0, `<unk>` 1, then new training words in order), token ids with `vocab.get(w, 1)`, padding at the end and cutting to L, letter pieces `word[i:i + k]`, a word-count review sorter (baseline); `pad_sequence` read only |
| 12.2 Word embeddings | An embedding table (`E[ids]`, equal to one-hot vectors times E), cosine similarity between words, averaging the real word vectors (a mask on `<pad>`), a sigmoid score; a training step changes only the rows of the batch's words (`np.add.at`); `nn.Embedding(V, d, padding_idx=0)` read only |
| 12.3 Review sentiment with an LSTM | Reviews data: tokens, embeddings, an LSTM step with the four gates from `np.split`, the state at the last real word `H[np.arange(n), lengths - 1]`, a sigmoid, accuracy per language next to baselines (always one label, word counts); our own PyTorch runs reported as such; `nn.LSTM`, `pack_padded_sequence` read only |
| 13.1 Attention idea | A query compared with keys by dot product (`keys @ query`), softmax of the scores into weights, a weighted average of the values (`weights @ values`); a soft lookup vs a dict's hard lookup; a closeness score `-(q - k) ** 2` for single numbers; sharper scores give a near hard lookup; attention pooling of a review's word vectors; one query unscaled (scaling in 13.2); `torch.softmax(..., dim=0)` read only |
| 13.2 Self-attention step by step | Every word attends to every word: `Q K.T / np.sqrt(d)`, row softmax with `keepdims=True` (row max subtracted), `weights @ V`; Q, K, V from three matrices; `F.scaled_dot_product_attention` read only |
| 13.3 Multi-head attention | Splitting d into h heads with `reshape(n, h, dh).transpose(1, 0, 2)` (never `reshape(h, n, dh)`), attention per head scaled by `np.sqrt(dh)`, joining with `transpose(1, 0, 2).reshape(n, d)`, the output matrix Wo; weight count `4 x (d x d + d)` whatever h is; `nn.MultiheadAttention` read only |
| 13.4 The transformer block | Attention, add and layer norm, feed-forward, add and layer norm (`x1 = LN(X + MHA(X))`, `out = LN(x1 + FFN(x1))`); layer norm by hand per row (axis=1, eps 1e-5, gamma and beta); the residual (10.1's skip); the feed-forward part `ReLU(x @ W1 + b1) @ W2 + b2` per word; weight counts and the 3,152,384 count (section 1); `nn.TransformerEncoderLayer` read only |
| 13.5 Positional encoding | Why attention alone ignores order (`X[::-1]` gives the same mean); sine and cosine positions (`pos / 10000 ** (2i / d)`, sin in even columns, cos in odd columns), adding them to word vectors; nearby positions look alike (dot products); learned positions (`nn.Embedding(512, d)`) read only |
| 14.1 BERT and GPT families | Encoder vs decoder (which word may see which: all ones vs `np.tril`), masked word vs next word; the causal mask with `np.where(mask, S, -1e9)`; fill-mask shares as a softmax over the whole vocabulary; greedy next-word writing and beam search with log shares; WordPiece-style pieces with `##`; fluent is not true (section 1); `pipeline("fill-mask")` and `pipeline("text-generation")` read only |
| 14.2 Hugging Face pipelines | A pipeline as tokenizer, model and post-processing; logits to label and score in numpy (row softmax, argmax, `id2label`); a confidence threshold that sends unsure answers to a person; a sure answer can be wrong (sarcasm, section 1); accuracy per language (Telugu letters are Unicode 0C00 to 0C7F); `pipeline("sentiment-analysis")`, `AutoTokenizer`, `AutoModelForSequenceClassification` read only |
| 14.3 Fine-tuning for Telugu reviews | A small labelled set, train / test, a new random classification head trained in numpy (the head only, like 10.2), before vs after, a letter-piece baseline that ties (section 1); what one test review is worth (100 / m) and the chance `p ** m` of m of m; `AutoModelForSequenceClassification(..., num_labels=2)` and `AdamW` read only |
| 15.1 Autoencoders | Encoder to a small code, decoder back, the rebuild error `np.mean((x - rebuilt) ** 2)` (per row with axis=1) and anomaly flags; PCA as the best linear squeeze with `np.linalg.svd` (`P = Vt[:k].T`); a linear autoencoder trained by gradient descent ties PCA at best; errors compared on the same scale (pixels / 16); compared with PCA (section 1); an autoencoder in `nn.Sequential` read only |
| 15.2 GANs idea | Generator and discriminator, the two binary cross-entropy losses (discriminator `-mean(log D(real)) - mean(log(1 - D(fake)))`, generator `-mean(log D(fake))`, not the saturating `log(1 - D(fake))`), a game in turns, the balance point (1.386 and 0.693), the best discriminator `real / (real + fake)`, mode collapse by mean pairwise distance; deepfake warning; PyTorch training code read only |
| 15.3 Diffusion models idea | Adding noise step by step (`sqrt(1 - beta) x + sqrt(beta) eps`), the noise schedule `np.linspace` and `alpha_bar = np.cumprod(1 - betas)`, one jump to step t, the model guesses the noise (MSE), rebuilding x0 from a guess, one reverse step; fake photo warning; PyTorch read only |
| 16.1 Inference vs training | Training vs inference, eval mode (no dropout, batch norm with running mean and variance), `torch.no_grad()` and memory; timing with `time.perf_counter()`, latency as the median and the 95th percentile (`np.percentile`), throughput in rows per second; `model.eval()`, `model.train()` read only |
| 16.2 A prediction API | JSON request and response (`json.loads`, `json.dumps`), input checks (present, a number but not bool, in range), status codes 200 / 400 (422 in FastAPI), the forward pass in a function with saved scaling, batch requests with errors by index, a request log health report; FastAPI, pydantic `Field` and `TestClient` read only |
| 16.3 Making models smaller | 8-bit quantisation by hand (scale `(hi - lo) / 255` with 0 in the range, zero point, round, clip, back to floats), the rounding error at most scale / 2, n-bit levels, one scale per output column, outliers, size in bytes (`nbytes`, count x bytes per number), accuracy before and after (section 1); `quantize_dynamic` read only |
| 17.1 Project - crop disease app | End to end on leaves: class balance, standardising with the training mean and std (a std of 0 becomes 1) kept with the weights, a softmax classifier, per-class right answers and the confusion table, an always-the-same baseline, a confidence threshold, a hidden layer compared; the app's answer with the agriculture office rule (section 2) |
| 17.2 Project - review sentiment | End to end on reviews, Telugu and English: tokens and ids with an unknown token, a word-score baseline and a letter-piece baseline, one sigmoid neuron on word counts, right answers per language, never scoring on training reviews; the model next to a simple baseline; the 12.3 model counted, `nn.LSTM` read only |
| 17.3 Project - demand forecast | End to end on power with temperature: days with `reshape(-1, 24)`, day-ahead rows with only known features, the yesterday baseline, linear + weather, a time-ordered split, holidays, peak hours, a small network next to the line; the video's day-ahead numbers and what they assumed (section 1) |
| 17.4 Deep learning interview questions | Short model answers; numpy coding tasks (stable softmax, cross-entropy, a backprop step with a gradient check, convolution, self-attention, multi-head attention, a 2-layer network with mini-batches and early stopping); Keras once, next to PyTorch, for comparison (read only, not run here) |

Conventions every lesson keeps (13.2 depends on them):

- Shapes are written (rows, columns): X is (n, d), a weight matrix is (in, out), so a layer is `X @ W + b`.
- Softmax always subtracts the row max first and sums with `axis=1, keepdims=True` (3.3, 13.2).
- Attention scores are divided by `np.sqrt(d)` (13.2 onwards); in 13.1 a single query may be unscaled, and the text
  says so.
- Cross-entropy uses the natural log; `np.clip(p, 1e-12, 1)` before `np.log`.
- Random numbers always come from a seeded generator, `rng = np.random.default_rng(0)` (checked).
- Never glue a comma or `%` to a printed number (`12.3,` or `45%`): the tolerance check splits the output on spaces.
  Write the word percent, and put no comma after a number.
- The step-through's `goal` is one line of at most 240 characters (checked).

## 4. The course datasets (`content/dlcourse/datasets.json`)

Five small made-up datasets, used across the whole course. Practice problems make their own rows with the **same file
name and the same columns** (a subset is fine; checked).

| File | Rows are | Columns | Target |
| --- | --- | --- | --- |
| `digits.csv` | 8 x 8 handwritten digit pictures | `p0` ... `p63` (0 to 16), `digit` | `digit` 0 to 9 |
| `leaves.csv` | Measured leaf photos from made-up farms | `crop, green_mean, yellow_share, spot_count, spot_size_mm, dry_edge, label` | `label` healthy / leaf_spot / blight |
| `flats.csv` | The ML course's flats | `area_sqft, bedrooms, age_years, locality, price_lakh` | `price_lakh` |
| `reviews.csv` | Product reviews, half Telugu, half English | `review_id, lang, text, label` | `label` positive / negative |
| `power.csv` | Hourly electricity demand of a made-up town | `time, demand_mw, temp_c, holiday` | `demand_mw` |

Every value is made up with a fixed seed. Text with a comma is quoted in the CSV. Tokenise review text the same way
everywhere until 12.1 says otherwise: `text.lower().replace(",", " ").split()`.

## 5. Where things live

| What | File |
| --- | --- |
| Course order (Start here, chapters, lessons, numbers, exam rules) | `content/dlcourse/order.json` |
| The 71 video file names | `content/dlcourse/videos.txt` |
| The five datasets | `content/dlcourse/datasets.json` |
| Step-through (Understand) and new words | `content/courses/dl/lessons/<id>.json` |
| Cheat sheet and 5 MCQs | `content/courses/dl/extras/<id>.json` |
| Intro card, 10 practice problems, the assignment | `content/dlcourse/lessons/<id>.json` |
| Chapter quiz of chapter n | `content/courses/dl/quizzes/dl-q<n>.json` (answers: `backend/app/lessons/quiz_keys.json`) |
| Start here (0.1 to 0.4, four videos with read-along pages) | `content/dlcourse/start/*.json` |

Chapter 0 of the syllabus is Start here: 0.1 to 0.4 (`dl-start-what`, `dl-start-vsml`, `dl-start-india`,
`dl-start-tools`) are videos with a read-along page, no practice and no quiz. Then Chapters 1 to 17, 67 lessons (71
video slots in all). Lesson ids are `dl-<chapter>-<n>` (`dl-13-2` is 13.2). There is no quick check and there are no
grand assignments. A lesson is finished when its course file has `"finished": true`; then all three of its files are
checked. When a chapter is finished, add `"quiz": "dl-q<n>"` to that chapter in `content/courses/dl/course.json`, and
run `cd backend && uv run python scripts/dsacourse_keys.py --course dl` so the server knows the new lessons.

## 6. Lesson anatomy (every lesson, in this order)

1. **Intro card** (course file `intro`): a picture (`caption`), a one-line `example`, the `name` and a one-line
   `definition`, and `usedIn` with Indian uses.
2. **Watch**: the video (until it is uploaded, the step-through stands in).
3. **Understand** (step-through, 4 to 7 steps). Together the steps cover: what it is (picture), why it is needed,
   where it is used (Indian examples in the text), how it works step by step (code steps), 2 to 3 worked examples
   with numpy code that the step text explains line by line, one `guess` step (the check question), one `mistake`
   step (the common mistake and its fix), and the last step names the idea. Then `keyPoints` and `recap`.
4. **Cheat sheet** and **5-question quiz** (extras).
5. **Practise**: 10 problems, 4 Easy, 4 Medium, 2 Hard.
6. **Assignment**: 1 bigger problem (Medium or Hard) that joins this lesson with earlier ones, usually on a course
   dataset.

Easy = one idea, a few lines, one formula. Medium = a loop, two ideas together, or a decision from numbers. Hard = a
small workflow on a course CSV with careful output.

## 7. Practice: Python with numpy in the browser, never PyTorch

PyTorch, Hugging Face and Keras do not run in the browser's Python (Pyodide: numpy 2.4, pandas 3.0, scikit-learn
1.8). So every practice problem and assignment is a Python program that works a deep learning step out by hand with
numpy: a forward pass, softmax, cross-entropy, a gradient step, a convolution, an output size, attention.

- `"packages": ["numpy"]`, plus `"pandas"` when a test reads a course CSV (checked), scikit-learn only when a lesson
  compares with an ML model. The solution starts `import numpy as np` (and `import pandas as pd`). Imports: these
  packages and the Python standard library only; never `torch`, `tensorflow`, `keras` or `transformers` (checked).
- **Every test gives its own data**: input lines read with `input()` (numbers, small matrices, one row per line) or a
  course CSV in the test's `files`. Other numbers in every test, so a program that prints a fixed answer fails the
  hidden tests (checked: printing the first example's answer must fail). The problem's `files` are the first test's.
- **Numbers with decimals need a `tolerance`** (absolute: `0.01` for 2 decimals, `0.001` for 3). Say the rounding in
  the prompt. Words, labels and line counts must match exactly.
- **Random numbers are seeded** (`np.random.default_rng(0)`, checked).
- Print plain values (f-strings, `round`, `int`). Never a dtype, a numpy repr (`np.float64(3.0)`), a tensor, `nan`
  or `inf` (checked). Choose test data with no ties and no answers on a rounding edge.
- Problem fields are the Machine learning course's. Ids `<lesson>-q1` to `-q10`, the assignment `<lesson>-q11`;
  display `13.2.1` ... `13.2.10`, the assignment `Assignment 13.2`. We write 6 tests, the first 3 are the examples,
  each with a `why` that walks through the numbers. Hints: idea, approach, outline. Tutorial: 2 to 6 steps and a why.
- **Every number is computed by running code**, never typed: a generator script builds the rows, runs the solution
  on each test and fills `out` and the example `why` texts.
- `lib/dlcourse/solutions.test.js` runs every solution, starter and "printed answer" in python3 with numpy and
  pandas 3 and the browser's harness. The solution must pass every test; the starter and a printed first answer must
  fail; no cheat sheet example may pass a problem.

## 8. PyTorch and Hugging Face code: to read, and run before it is committed

The course's framework is PyTorch (Keras appears once, in 17.4, for comparison). The step-through and the cheat sheet
show PyTorch and Hugging Face code **as comments** inside a program that runs in plain Python, after a line
`# PyTorch, to read (try it in Google Colab):`, so the step still runs in the browser (checked: a step-through
program imports only the standard library, numpy, pandas and sklearn, and a step that shows PyTorch says "Google
Colab").

- **Run every PyTorch snippet before you commit it**, with the checking interpreter that has torch installed
  (`/tmp/claude-0/s/766412343598/scratchpad/torchenv/bin/python`, torch 2.16 CPU, transformers installed; or any
  python with torch). Confirm every shape and every printed value you write in a comment. Hugging Face model
  downloads are blocked there, so `pipeline(...)` and `from_pretrained(...)` code can only be import- and
  shape-checked: say so in the pull request, and report the video's numbers (section 1) as the video's results.
- Write a print line's output in its comment: `# print(out[0, 0])   # tensor([0.8022, 0.5989])`.
  `lib/dlcourse/solutions.test.js` uncomments each step's PyTorch block and checks those outputs when
  `NM7_TORCH_PYTHON` names a torch python:
  `NM7_TORCH_PYTHON=/tmp/claude-0/s/766412343598/scratchpad/torchenv/bin/python npx vitest run src/lib/dlcourse`.
- Every step-through program (numpy part) must print exactly its `answer` in python3 (checked).

## 9. The step-through (`content/courses/dl/lessons/<id>.json`)

4 to 7 steps with stages in order `picture`, `code`, `name` (the last step is `name`), exactly one `guess` and one
`mistake` step, 1 to 6 new words (Telugu first), 3 to 6 key points and 2 to 4 recap lines. Every step is
`"program": true`: `prompt` is the code (data built inline with `np.array` so it is on screen; at most 40 lines) and
`answer` what it really prints (the generator runs it). `frames` and `revealFrames` are written by
`node scripts/dl-steps.mjs <id>`; never by hand. Step text at most 700 characters: explain the code line by line there.

## 10. Cheat sheet and quiz (`content/courses/dl/extras/<id>.json`)

3 to 6 key points, 1 to 5 Python examples (`{ code, note }`; a PyTorch example is comments only, with the Colab
note), 1 to 3 mistakes, and exactly 5 MCQs with 3 or 4 options, one right answer (vary its position) and an
`explain`. **A cheat sheet example never solves a practice problem of the same lesson** (checked twice:
`lib/lessons/cheatSheetLeak.test.js` and `lib/dlcourse/solutions.test.js`).

## 11. Chapter quizzes and the exam

- Chapter quiz: `{ "id": "dl-q13", "course": "dl", "chapter": 13, "title": "Chapter 13 quiz: Attention and
  transformers", "questions": [{ "q": "...", "options": [...] }] }`, exactly 5 questions spread over the chapter's
  lessons, no answers in the file. The answers go in `backend/app/lessons/quiz_keys.json` under `quizzes.dl-q13`.
  Until a chapter's quiz is written, the chapter lists no quiz.
- The final exam (`content/courses/dl/exam.json`): it opens only when every chapter is done, 85 percent to pass, 3
  tries, 24 hours between. Passing it earns the course certificate "Deep learning, step by step". The bank has 51
  multiple-choice questions, 3 per chapter (ids `dl-ch<n>-m1` to `-m3`); a try takes 34 of them in 80 minutes, 2 from
  every chapter (`settings.mix`, one rule per chapter). The answers are in the file but no browser code imports it:
  `scripts/lesson_extras.py` copies it to `backend/app/lessons/course_tests.json` and the server marks the paper. Every
  number in a question is computed and checked by a script, like the chapter quizzes, and no exam question repeats a
  chapter quiz question.

## 12. Checks

```
node scripts/dl-steps.mjs && node scripts/dl-steps.mjs --check
NM7_TORCH_PYTHON=/tmp/claude-0/s/766412343598/scratchpad/torchenv/bin/python npx vitest run src/lib/dlcourse \
  src/lib/lessons/cheatSheetLeak.test.js src/pages/me/courses/mode/DlCourseMode.test.jsx
cd ../backend && uv run python scripts/dsacourse_keys.py --course dl && uv run python scripts/lesson_extras.py
uv run pytest -q tests/test_dlcourse.py
```
