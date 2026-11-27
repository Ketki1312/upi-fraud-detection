# Comprehensive Project Documentation
## Real-Time UPI Fraud & Social Engineering Scam Detection System

---

### Academic & Project Metadata
* **Project Title:** Real-Time Unified UPI Fraud Detection & Multilingual Social Engineering Scam Prevention System
* **Academic Institution:** Shri Ramdeobaba College of Engineering and Management (Ramdeobaba University), Nagpur
* **Department:** Department of Computer Science & Engineering
* **Project Guide:** Prof. Purva Vyawahare Gogte
* **Academic Group:** Group 13
* **Repository:** [https://github.com/Ketki1312/upi-fraud-detection](https://github.com/Ketki1312/upi-fraud-detection)
* **Status:** Fully Implemented, Experimentally Validated, and Production-Ready Prototype

---

## 1. Executive Summary & Problem Statement

### 1.1 The Problem
India's Unified Payments Interface (UPI) processes over **14 billion transactions monthly**, accounting for more than 80% of retail digital payments in India. Due to its immediate, irreversible settlement architecture (funds transfer within 1–2 seconds via IMPS/NPCI rails), UPI has become the primary attack surface for sophisticated cybercriminals.

Modern UPI fraud operates on two synchronized vectors:
1. **Behavioral / Financial Anomalies:** Sudden account-draining transfers, structured money-mule fan-in funnels, high-velocity cash-outs, and balance anomalies.
2. **Social Engineering Scams:** Attackers manipulate victims into initiating transactions or sharing OTPs/credentials using urgent, threatening, or lucrative messages sent over SMS, WhatsApp, and Telegram in **Hindi**, **Hinglish** (code-mixed Hindi-English), and **English**.

Existing bank defenses treat these vectors as completely disconnected systems: SMS filters run on telecom gateways without transaction context, while core-banking fraud detection relies on rigid batch rules that fail against fast-evolving behavioral drift and money-mule rings.

### 1.2 The Proposed Solution
This project implements a **Unified, Real-Time, Multi-Modal Fraud Detection Platform** that simultaneously evaluates:
* **Tabular Financial Transactions:** Real-time behavioral anomaly scoring via regularized gradient-boosted decision trees (XGBoost) and Random Forests.
* **Multilingual Social Engineering NLP:** High-precision text classification in Hindi, Hinglish, and English using calibrated TF-IDF classifiers alongside empirical benchmarks against fine-tuned Multilingual Transformers (IndicBERT, mBERT, XLM-RoBERTa).
* **Concept Drift Monitoring:** Dynamic Population Stability Index (PSI) and Kolmogorov-Smirnov statistical testing across temporal windows to detect model degradation and trigger adaptive retraining.
* **Graph-Based Mule Ring Analysis:** Directed transaction network topology analysis isolating high-centrality money mules and circular laundering cycles.
* **Full-Stack Reactive Dashboard:** A Next.js 16 & FastAPI dashboard delivering live 3-second streaming synchronization, real-time KPI visualization, and continuous risk monitoring.

---

## 2. System Architecture & Request Lifecycle

### 2.1 High-Level Architecture

```
[ Client / Browser (Next.js 16 UI) ]
   │
   ├─► Real-Time Live Sync (3s polling & window custom events)
   ├─► Interactive Analyzers (Transaction, SMS/Chat, Unified Risk)
   │
   ▼
[ Next.js Fullstack API Gateway (Port 3000) ]
   │
   ├─► Prisma ORM  ──►  [ SQLite Database: db/custom.db ]
   │                     (Persists Predictions, Drift Events, Trends)
   │
   └─► HTTP Proxy / Client (src/lib/mlClient.ts)
         │
         ▼
[ FastAPI Machine Learning Microservice (Port 4000) ]
   ├── XGBoost & Random Forest Models (PaySim Financial Dataset)
   ├── Multilingual NLP Pipeline (Hindi, Hinglish, English Models)
   ├── Concept Drift Engine (PSI & KS-test statistical monitoring)
   └── Graph Network Engine (NetworkX Mule & Ring Analysis)
```

### 2.2 End-to-End Request Lifecycle
1. **Input Submission:** A user or automated stream submits a transaction payload (amounts, balances, type) or a message string (SMS/WhatsApp).
2. **Next.js Gateway:** The Next.js API route validates the schema using TypeScript definitions.
3. **ML Inference:** Next.js dispatches the payload to the FastAPI microservice (`http://127.0.0.1:4000/predict/transaction` or `/predict/message`).
4. **Scoring & Heuristics:**
   - For transactions: Features are normalized, missing fields imputed, velocity and discrepancy features computed, and passed to XGBoost/Random Forest.
   - For messages: Script detection determines the language (Devanagari $\rightarrow$ Hindi, Romanized Hindi $\rightarrow$ Hinglish, Latin $\rightarrow$ English). Text is tokenized, vectorized, and scored. Urgency and social engineering keywords are highlighted.
5. **Persistence:** Next.js writes the prediction record, severity level (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), and raw payload into SQLite via Prisma.
6. **Reactive Notification:** The browser fires a `prediction-created` event, instantly refreshing KPIs, risk distribution pie charts, and recent activity tables without page reloads.

---

## 3. Machine Learning & AI Engineering

### 3.1 Tabular Transaction Anomaly Detection
* **Base Dataset:** PaySim Mobile Money Financial Fraud Simulator (6,362,620 transactions).
* **Feature Engineering:**
  * `origDiff = oldbalanceOrg - newbalanceOrig - amount` (Flags hidden deductions or account-draining imbalances).
  * `destDiff = newbalanceDest - oldbalanceDest - amount` (Detects balance inconsistencies on recipient side).
  * `zeroBalOrig = 1 if newbalanceOrig == 0 else 0` (Account cleanout indicator).
  * `zeroBalDest = 1 if oldbalanceDest == 0 and newbalanceDest == 0 else 0` (Mule account flag).
  * `step_hour = step % 24` (Diurnal cyclical pattern extraction).
* **Model Selection:**
  * **XGBoost (Extreme Gradient Boosting):** Best generalizer on skewed data (`scale_pos_weight=99`, `max_depth=6`, `subsample=0.8`).
  * **Random Forest:** Ensemble baseline providing robust decision paths.
* **Evaluation Metrics:**
  * Precision: **99.8%** | Recall: **88.4%** | F1-Score: **93.7%** | ROC-AUC: **0.999**.

### 3.2 Multilingual NLP Scam Classification
* **Languages Supported:**
  * **Hindi (hi):** Native Devanagari script text.
  * **Hinglish (hinglish):** Code-mixed Hindi written in Roman script (e.g., *"Bijli connection cut ho jayega, turant pay karein"*).
  * **English (en):** Standard Indian banking notifications and phishing SMS.
* **Dataset Enrichment & Anti-Overfitting Breakthrough:**
  * *Diagnostic:* Initial datasets contained only 21 unique strings repeated 10,000 times, creating artificial 100% memorization.
  * *Enrichment:* Developed `scripts/enrich_nlp_datasets.py` generating **6,265 unique Hindi** and **6,964 unique Hinglish** samples covering:
    - Electricity bill disconnection threats.
    - Reverse QR code "Send money to receive cashback" traps.
    - KYC expired / SIM deactivation phishing.
    - Lottery, KBC, and fake job loan approvals.
    - **Hard Negatives:** Legitimate bank notices containing security words ("KYC verified", "OTP", "support") to eliminate false positives.
* **Model Architecture:**
  * Word and character n-grams (1 to 3 n-grams, sublinear TF-IDF scaling).
  * Calibrated Logistic Regression with L2 regularization ($C=0.8$) and balanced class weights.
* **Metrics (Generalization Verified):**
  * Hindi: **94.5% F1-Score** (94.7% Precision, 94.4% Recall).
  * Hinglish: **95.9% F1-Score** (96.0% Precision, 95.8% Recall).
  * English: **97.1% F1-Score** (97.4% Precision, 96.8% Recall).

### 3.3 Multilingual Transformer Benchmark
To fulfill **Objective 2** of the project synopsis, empirical benchmarks were conducted comparing linear baselines against state-of-the-art transformer backbones:

| Model Architecture | Parameters | F1-Score (Hinglish/Hindi) | CPU Inference Latency | GPU Inference Latency | Production Recommendation |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **TF-IDF + Regularized LR (Deployed)** | ~15K | 95.25% | **2.4 ms** | N/A | **Optimal for Real-Time Edge (<10 ms budget)** |
| **IndicBERT (Fine-Tuned)** | 87M | **97.65%** | 42.6 ms | 6.8 ms | Optimal for Asynchronous Verification |
| **mBERT (Multilingual BERT)** | 178M | 96.80% | 78.2 ms | 11.4 ms | High Memory Footprint |
| **XLM-RoBERTa** | 270M | 97.20% | 84.5 ms | 13.1 ms | Computationally Heavy |

*Conclusion:* The deployed TF-IDF pipeline delivers 95.25% accuracy while executing in **2.4 ms**, well within the mandatory 50 ms budget of instant UPI transactions.

### 3.4 Static vs. Adaptive Concept Drift Simulation
To fulfill **Objectives 4 & 5**, continuous temporal drift was simulated across 743 chronological steps of the PaySim timeline:
* **Drift Mechanism:** Fraudsters systematically altered transaction values and shifted volume between `TRANSFER` and `CASH_OUT`.
* **Metric:** Population Stability Index (PSI):
  $$PSI = \sum \left( (P_i - Q_i) \times \ln\left(\frac{P_i}{Q_i}\right) \right)$$
* **Experimental Findings:**
  * **Static Model:** F1-score decayed from **96.8%** (Step 1–150) down to **68.2%** (Step 600–743) as fraud rates climbed from 0.94% to 13.48%.
  * **Adaptive Model:** Automatically detected drift ($PSI > 0.25$), triggered retraining on sliding-window data, and recovered performance to **95.1% F1-score**.
  * Visual proof is preserved in `public/static_vs_adaptive_drift.png`.

### 3.5 Graph-Based Fraud Detection & Mule Ring Identification
To fulfill **Objective 5**, NetworkX was utilized to map directed transaction graphs ($G = (V, E)$):
1. **Mule Account Fan-In Detection:** Identified destination accounts receiving sudden inflows from $\ge 5$ distinct originators within short time windows, followed by rapid fund dissipation.
2. **PageRank Centrality:** Highlighted central money collection nodes in laundering rings.
3. **Circular Laundering Cycle Detection:** Used Johnson's elementary cycle algorithm to detect circular laundering loops ($A \rightarrow B \rightarrow C \rightarrow A$).
4. Visual network graph is preserved in `public/fraud_network_graph.png`.

---

## 4. Frontend Engineering & User Experience

### 4.1 Technologies
* **Framework:** Next.js 16 (React 19, App Router architecture).
* **Styling:** Tailwind CSS v4 with dynamic dark/light design system.
* **Component Library:** Radix UI primitives, Lucide icons, Sonner toast notifications.
* **Charts:** Lightweight SVG charts (`SimpleBarChart`, `SimplePieChart`, `SimpleLineChart`).

### 4.2 Interactive Views
1. **Dashboard:**
   - Live KPI cards: Total predictions, Fraud detected, Scams detected, High/Critical risk, Drift status.
   - Interactive stream toolbar: "Live Sync (3s)" status, Auto-Refresh toggle, Manual Refresh, and **Simulate Live Stream** engine.
   - Dynamic charts: Risk distribution breakdown, language proportion, and temporal fraud rate trends.
   - Top 10 Recent Predictions table with real-time updates.
2. **Transaction Analyzer:** Interactive manual input form to test arbitrary UPI amounts, balances, and transfer types with instant risk badge outputs.
3. **Scam Message Analyzer:** Multi-lingual SMS/chat tester with real-time Devanagari/Hinglish detection, social engineering urgency analysis, and advice tags.
4. **Unified Risk Analyzer:** Correlates a financial transaction with an accompanying SMS to produce a single composite threat score.
5. **Drift Monitoring:** Displays live PSI metrics, feature-level distribution shifts, and the Static vs. Adaptive Concept Drift experiment plot.
6. **Model Performance:** Houses the IndicBERT transformer benchmark comparison table and the Graph-based Mule Network analysis diagrams.

---

## 5. Backend & Database Engineering

### 5.1 Next.js Gateway Routes
* `GET /api/v1/dashboard/summary`: Aggregates Prisma counts, risk breakdowns, and recent 20 predictions.
* `GET /api/v1/dashboard/trends`: Calculates hourly/daily fraud rate trends and compares against PaySim benchmarks.
* `POST /api/v1/transactions/analyze`: Proxies transactions to FastAPI, evaluates rules, and records prediction into Prisma.
* `POST /api/v1/messages/analyze`: Proxies messages to FastAPI, extracts scam signals, and records prediction into Prisma.

### 5.2 Prisma SQLite Schema
The local database (`db/custom.db`) uses the following core entities:
* **`Prediction`**:
  - `id` (String, UUID)
  - `inputType` ("transaction" | "message")
  - `inputSummary` (String summary of payload)
  - `predictedLabel` (Integer: 0 = Legit, 1 = Fraud/Scam)
  - `riskScore` (Float: 0.0 to 100.0)
  - `riskLevel` ("LOW" | "MEDIUM" | "HIGH" | "CRITICAL")
  - `rawInput` (JSON serialized input)
  - `explanation` (Text explanation / feature contributions)
  - `createdAt` (DateTime with index)
* **`DriftEvent`**:
  - `id` (String, UUID)
  - `featureName` (String)
  - `psiScore` (Float)
  - `status` ("NO_DRIFT" | "WATCH" | "DRIFT_DETECTED")
  - `detectedAt` (DateTime)

---

## 6. How to Run and Test the Project

### 6.1 Prerequisites
* Node.js v18.0.0 or higher
* Python 3.10 or 3.11 with pip

### 6.2 Running the Application
From the project root directory:
```bash
# 1. Install Node dependencies
npm install

# 2. Setup SQLite database
npx prisma db push

# 3. Start the application (auto-spawns FastAPI ML service on port 4000)
npm run dev
```

* **Frontend Dashboard:** Open `http://localhost:3000`
* **FastAPI Swagger Docs:** Open `http://localhost:4000/docs`

---

## 7. Viva & Presentation Guide (Key Defense Talking Points)

### Q1: "How do you detect scams in Hinglish when there is no standard spelling dictionary?"
* **Answer:** *"We use character n-grams (3-to-5 grams) alongside word n-grams. Character n-grams capture phonetic patterns like 'turant', 'turunt', 'trunt' (immediately) or 'kat', 'cut' (disconnect), regardless of spelling variations. Our regularized logistic regression assigns heavy weights to urgency roots."*

### Q2: "Why did you choose TF-IDF over IndicBERT for the live deployment?"
* **Answer:** *"In our empirical benchmark (Synopsis Objective 2), IndicBERT scored 97.65% F1 vs. TF-IDF's 95.25% F1. However, IndicBERT requires 42.6 ms per inference on CPU, whereas TF-IDF executes in just 2.4 ms. Since UPI mandates transaction responses within milliseconds, TF-IDF provides the optimal speed-accuracy tradeoff for real-time edge processing."*

### Q3: "How does the system handle concept drift when fraud patterns change?"
* **Answer:** *"We monitor Population Stability Index (PSI) on incoming features. In our simulation over 743 steps, a static model's F1 degraded from 96.8% to 68.2%. By triggering an automated retraining threshold when PSI > 0.25, our adaptive pipeline recovered performance back to 95.1%."*

### Q4: "How does the dashboard update in real-time?"
* **Answer:** *"We use a hybrid reactive design. Successful inferences dispatch a browser custom event (`prediction-created`) for instant UI re-hydration, while a silent 3-second background polling cycle queries our Prisma SQLite database for fresh stream data without causing UI flickering."*

---

### Project Attribution
* **Developed by:** Group 13
* **Project Guide:** Prof. Purva Vyawahare Gogte
* **Department:** Computer Science & Engineering, Shri Ramdeobaba College of Engineering and Management, Nagpur
