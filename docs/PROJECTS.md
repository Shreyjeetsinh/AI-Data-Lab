# Data contracts and scope

The project list and public repository descriptions in Uttam Pipaliya’s portfolio provided the functional references. The implementation, interface, synthetic examples and tests here were written independently. Original screenshots, source code, datasets, branding and performance figures are excluded. Do not present the reference work as client delivery or these examples as customer outcomes.

The ten modules cover the primary workflows. They have different algorithms, limits and interfaces from the reference repositories. Links below identify the source concepts and distinguish extensions still open.

## 01 · [Document answers](https://github.com/Uttampatel1/rag-knowledge-assistant)

Supply a question and text. Word and character TF-IDF scores are blended 80/20 and reranked to reduce redundant passages. IDs identify page, paragraph and overlapping part. Local mode quotes the top match. Optional model mode sends only the question and selected passages to the configured chat provider. A draft with missing or unknown citation IDs falls back to an excerpt. Matching tokens can still lead to irrelevant passages. There is no embedding service, OCR, persistent index or conversation memory. A follow-up must include its own context.

## 02 · [Research briefs](https://github.com/Uttampatel1/multi-agent-task-automation)

Supply a goal and source notes. Four stages plan up to three queries, retrieve two passages each, assemble a brief and check citation IDs and numeric support. One revision is allowed before returning extracts. With a provider the planner and writer call the model. Search and review stay deterministic. Local mode creates an extractive brief. Research is limited to the supplied notes. Review cannot prove that a number applies to the right subject. No live web search or independent autonomous workers are running.

## 03 · [Crossing counter](https://github.com/Uttampatel1/realtime-vision-analytics-api)

The browser decodes a clip locally and submits up to 120 base64 luminance frames of 128 by 72 pixels, spanning at most 12 seconds. The API accepts 2–120 frames or generates a reproducible scene. The CLI processes a continuous stream. Connected components and minimum-cost centroid matching track bright shapes. Events fire when a centroid changes sides. Motion over 16 pixels per sample, crowding, changing backgrounds and occlusions can corrupt IDs. The shaded zone extends 12 pixels on either side. Speed is in analysis pixels per second. This is not a learned detector, identity recognizer or calibrated physical measurement.

## 04 · [Order desk](https://github.com/Uttampatel1/llm-support-chatbot)

Local mode is a sample account with a durable SQLite return ledger. In private mode the account mapping determines customer identity. Keywords or a model classify the message. Only the server can request an order or initiate a return. A five-minute confirmation, ownership and eligibility checks precede a return. The handoff creates text for a human to review. No support ticket, email, cash refund, product inventory lookup or conversation history service is included. Connect a compatible order service before testing real operations.

## 05 · [Product matching](https://github.com/Uttampatel1/hybrid-recommendation-engine)

Supply unique item descriptions and chronological shopper events. Combine item co-occurrence cosine similarity with character-level TF-IDF similarity. Exclude viewed items. Apply a greedy diversity penalty to the top five and use popularity for new shoppers. A separate evaluation holds back the final event for shoppers with at least two events. It scores the first 300 eligible unseen targets. Repeated targets are omitted. A hit means the target appears in the first five. MRR averages reciprocal rank with misses scored zero. Use a time-based production evaluation before drawing revenue conclusions.

## 06 · [Demand forecast](https://github.com/Uttampatel1/demand-forecasting)

Provide consecutive dates and nonnegative daily totals, at most 2,500 days, at least 28 plus three horizons. The horizon ranges from 7 to 56 days. Three expanding windows compare repeating the last week, ridge regression with calendar terms, and a random forest. Lowest average absolute error wins. Refit on all observations for a forward forecast. Bands are empirical error ranges. The last chart is a model-selection window, not an untouched performance estimate. Promotions, holidays and inventory constraints need separate modeling.

## 07 · [Churn drivers](https://github.com/Uttampatel1/churn-prediction-shap)

Provide an account ID, tenure in months, support ticket count, inactive days, monthly fee and annual contract indicator. Optional training CSV replaces ID with a final churn column. Use the same observation period, outcome horizon and currency. Both indicators use 0/1 and training requires at least ten rows per outcome. The default training distribution is synthetic. A standardized logistic model holds out 25% for ROC AUC and Brier loss. Exact interventional linear SHAP values are coefficient times centered standardized input in log odds. They sum with the intercept to the prediction logit. Suggested actions use the strongest positive driver, with no causal claim. Validate calibration, subgroup behavior and a future holdout before outreach.

## 08 · [Customer segments](https://github.com/Uttampatel1/customer-segmentation-rfm)

One positive completed order per CSV row. Aggregate days since last order relative to the latest input date, order count and spend. Standardize log-transformed features. Auto-selection compares silhouette for feasible group counts from two to six, sampling large datasets. Names use relative recency and frequency. Numbers rank groups by revenue. They can change between runs on different populations. No prospective lifetime value or historical migration is inferred.

## 09 · [A/B test](https://github.com/Uttampatel1/ab-testing-toolkit)

Use independent, equally randomized groups with binary outcomes at a fixed stop. Estimates include percentage-point lift, a Newcombe interval using Wilson bounds, a two-sided pooled z-test or Fisher test for sparse data, and posterior probability from 50,000 seeded beta draws. An exact binomial allocation check flags p below 0.001. The equal-arm planning approximation targets 80% power at 5% significance with an increase from the observed baseline. It requires a possible planning lift. This is unsuitable for repeated peeking, multiple treatments or correlated visits.

## 10 · [NSE backtest](https://github.com/Uttampatel1/nse-trading-backtester)

Import aligned, positive, adjusted close histories from a source you can use. Samples are fictional. Equal starting sleeves drift independently. A decision at one close is filled at the next close. Only returns after the fill count. Costs apply to entry and changes. Trend compares fast and slow averages. Reversion holds below 98% of the slow average. Final positions are marked without forced liquidation. Sharpe uses zero cash yield and 252 sessions per year. No brokerage, live quotes, taxes, separate slippage, exchange calendar, index membership or survivorship handling is provided. For educational simulations only.
