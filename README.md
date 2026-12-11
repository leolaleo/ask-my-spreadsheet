# Ask My Spreadsheet

Ask a question about a CSV in plain English. A small language model writes a SQL query, and SQLite runs it on your data in the browser. Open the query, see which rows it counted, and check whether it answered the question you meant to ask.

**[Try the interactive demo](https://leolaleo.github.io/ask-my-spreadsheet/) · [Download the model](https://github.com/leolaleo/ask-my-spreadsheet/releases/tag/v1.0.0) · [Read the training notebook](notebooks/askmyspreadsheet.ipynb)**

In the demo, choose **Regional sales**, select **Top 2 regions by total revenue**, and click **Run example**. East leads with **644,000**, followed by North with **574,500**. Open **Compare the released model’s SQL** to see a subtle mistake. The model picked the same two regions by sorting individual sales records. A different quarter could change that ranking. The reference query adds up all four quarters first.

![The live demo shows a regional sales question, its reference SQL, and the resulting chart and table for East and North.](assets/sample-answer.png)

## How it works

The browser imports one CSV at a time as a table named `sheet`. Only the column names, types and question go to the selected model. Cell values stay in the browser unless you include them in the question yourself. SQLite computes the answer, and the app displays a number, a chart or a table according to the result.

```mermaid
flowchart TD
    A["CSV file"] --> B["SQLite in the browser"]
    B --> C["Column names and types"]
    C --> D["Language model"]
    Q["Your question"] --> D
    D --> E["Proposed SQL"]
    E --> F["Read-only query on the CSV"]
    B --> F
    F --> G["Result rows and chart"]
```

**Guided examples** run checked reference queries on the three sample CSVs. You can replay the released model’s recorded answer beside each one without installing anything. **Your computer (Ollama)** generates new SQL with the downloaded model. **Cloud API key** uses the provider and model you select.

## Model architecture

![Qwen decoder with 24 blocks, grouped-query attention and a gated feed-forward network. Rank-16 LoRA adapters are trained on the SQL responses, merged and exported to Q8_0 GGUF.](assets/model-architecture.png)

The training notebook starts with Qwen2.5-Coder-0.5B-Instruct, freezes its base weights, and trains LoRA adapters on 4,000 question, schema and SQL examples. Only the assistant’s SQL tokens contribute to the training loss. After two epochs, the notebook merges the adapters and exports an eight-bit GGUF checkpoint. [Model card and training settings](model/README.md)

## Results and what I learned

| Metric on 300 held-out questions | Base model | Fine-tuned | Change |
| --- | ---: | ---: | ---: |
| Execution match | 48.3% | 85.7% | +37.4 percentage points |
| Queries flagged invalid | 8.3% | 3.7% | −4.6 percentage points |

These are the **recorded notebook results before GGUF export**. The evaluator compares predicted and reference query results on up to three small, generated databases per question. It can miss errors when both queries return empty rows. It also skips database instances where the reference query fails and can award a match if all reference executions fail. [Saved results and 12 paired predictions](results.json)

- **A valid query can answer the wrong question.** In a separate CPU run of the released GGUF, 28 of the 30 spreadsheet questions produced SQL that ran. Asked for the top expense categories, the model included Salary because it omitted the expense filter. The checked answer is Rent (4,350), Groceries (1,606) and Utilities (555).
- **A benchmark gain can hide regressions.** On a held-out question asking “How many laps,” the tuned model found the right time filter but returned the individual lap values. The reference counted the rows. Keeping the SQL beside the score makes this visible.
- **The definition of a metric belongs in the example.** Revenue per unit here means total revenue divided by total units. Averaging revenue by region, as the released model did, answers a different business question. [All 30 model attempts, including errors](examples/gguf-run.json)

For a quick live model check, load the sales CSV and ask **“What is the highest revenue?”** The released GGUF generated `SELECT MAX(revenue) FROM sheet` and returned **178,400**. Asked **“What is the sum of all units?”**, it returned **12,010**. These two checks are separate from the 30 questions below.

## Limitations and next steps

- **A query can run and still answer the wrong question.** For the top-revenue example, the model selected individual rows instead of summing revenue by region. Check generated filters, grouping and calculations against the question.
- **Charts depend on the returned data.** The app charts supported result shapes with numeric values. A query that returns only text is shown as a table. A chart also needs its underlying SQL to be correct.
- **Guided examples and live questions work differently.** Guided mode runs checked reference SQL and can replay a recorded model response. New questions require a configured Ollama model or a cloud provider.
- **Data and evaluation have limits.** The app loads one CSV at a time. The saved benchmark uses 300 held-out questions and generated databases, with evaluator edge cases described above. The score does not establish accuracy on every spreadsheet.

A possible next step is to test few-shot prompts on a separate set of questions and strengthen the evaluator before claiming an improvement. The effect of those prompts has not yet been measured here.

## Run your own questions

1. Clone or download this repository. Install [Ollama](https://ollama.com/download) and start it. Download **askmysheet.gguf** from the [release](https://github.com/leolaleo/ask-my-spreadsheet/releases/tag/v1.0.0) and place it beside `model/Modelfile`.
2. From the repository root, register the model once and check that Ollama lists it.

   ```sh
   cd model
   ollama create askmysheet -f Modelfile
   ollama list
   cd ..
   ```

3. Serve the app on your own machine.

   ```sh
   python -m http.server 8000 --bind 127.0.0.1
   ```

4. Open **http://127.0.0.1:8000**, choose **Your computer (Ollama)**, upload a CSV, and ask a question. Leave the model name as `askmysheet`. To check the model separately, run the command below.

   ```sh
   ollama run askmysheet "Schema: CREATE TABLE sheet (region TEXT, revenue INTEGER). Question: What is the total revenue by region?"
   ```

<details>
<summary>Ollama setup on Windows, macOS and Linux</summary>

A *model not found* message means the model name in the app must match the name in `ollama list`. The Modelfile uses `FROM ./askmysheet.gguf`, so keep those two files in the same directory.

If the browser reports an origin or CORS error, allow **http://127.0.0.1:8000** and restart Ollama. Use the same address when opening the app.

| System | If an origin setting is needed |
| --- | --- |
| Windows PowerShell | Run `setx OLLAMA_ORIGINS "http://127.0.0.1:8000"`, quit Ollama from the system tray, then reopen it. |
| macOS app | Run `launchctl setenv OLLAMA_ORIGINS "http://127.0.0.1:8000"`, quit the app, then reopen it. |
| Linux, manual server | Stop the current Ollama process, then start it with `OLLAMA_ORIGINS=http://127.0.0.1:8000 ollama serve`. |
| Linux, systemd service | In `sudo systemctl edit ollama.service`, add `Environment="OLLAMA_ORIGINS=http://127.0.0.1:8000"` under `[Service]`. Run `sudo systemctl daemon-reload` and `sudo systemctl restart ollama`. |

[Ollama configuration guide](https://docs.ollama.com/faq) · [GGUF import guide](https://docs.ollama.com/import)

</details>

## Questions to try

Each group contains ten questions. The demo uses the same files and runs the reference SQL against their rows. [Reference SQL and expected answers](examples/questions.json)

<details>
<summary><strong>Budget</strong> · 26 transactions · January through March 2026</summary>

[Download the budget CSV](data/budget.csv)

1. Total expenses by category where the total is more than 500
2. Top 3 categories by total expense
3. Net balance of total income minus total expenses
4. Categories where average expense is above 200
5. Percentage of total expenses spent on rent
6. Total expenses for each month ordered by month
7. The category with the highest single expense
8. Average expense per transaction by category ordered descending
9. Count of expense transactions by category having more than two
10. Difference between total income and total expenses

Expense amounts are positive. Net balance subtracts expenses from income, so questions 3 and 10 should agree.

</details>

<details>
<summary><strong>Regional sales</strong> · 20 records · five regions × four quarters</summary>

[Download the regional sales CSV](data/sales.csv)

1. Average revenue per unit by region
2. Top 2 regions by total revenue
3. Regions where total revenue exceeds 500000
4. The quarter with the highest total revenue across all regions
5. Percentage of total revenue contributed by each region
6. Region with the best revenue per unit ratio
7. Total revenue and total units by region having units over 2000
8. The single region and quarter with the highest revenue
9. Average units per region ordered by total revenue descending
10. Regions whose total revenue is above the overall average

For question 10, the overall average means the mean of the five regional totals.

</details>

<details>
<summary><strong>Student grades</strong> · 24 grades · eight students across three subjects</summary>

[Download the student grades CSV](data/students.csv)

1. Students whose average grade is above 85
2. Top 3 students by average grade
3. The subject with the highest average grade
4. Students who scored above 90 in at least one subject
5. Average grade by subject for year 2026 only
6. The highest and lowest grade for each subject
7. Students ranked by total grade across all subjects
8. Subjects where the average grade is below 80
9. Difference between each student's best and worst grade
10. Number of students scoring above 85 in each subject

Ranking uses dense ranks. Question 8 returns no rows because every subject average is at least 80.

</details>

Built by [Abhirami Kathirvel](https://github.com/leolaleo). App and notebook under [MIT](LICENSE). Model and bundled dependency notices are listed in the [model card](model/README.md#credits).
