# Ask My Spreadsheet model card

**askmysheet** translates a table definition and an English question into SQLite. It was adapted by Abhirami Kathirvel from Qwen2.5-Coder-0.5B-Instruct. The web app executes the query on the loaded CSV and displays the rows so readers can inspect its interpretation.

[Download the GGUF checkpoint](https://github.com/leolaleo/ask-my-spreadsheet/releases/tag/v1.0.0) · [Ollama Modelfile](Modelfile) · [Full app setup](../README.md#run-your-own-questions)

![Diagram of the Qwen transformer, LoRA training and Q8_0 export.](../assets/model-architecture.png)

## Training

| Setting | Value |
| --- | --- |
| Starting model | Qwen2.5-Coder-0.5B-Instruct, decoder-only causal language model |
| Network | 24 blocks, width 896, feed-forward width 4,864, 14 query heads and 2 key/value heads |
| Data | The notebook shuffles the training split of `b-mc2/sql-create-context` with seed 7. It reserves the first 300 rows for evaluation and the next 4,000 for training. |
| Fine-tuning | Supervised fine-tuning in FP16. Rank-16 LoRA, alpha 32, dropout 0.05 on attention Q/K/V/O and feed-forward gate/up/down projections |
| Optimization | 2 epochs, learning rate 0.0002, cosine schedule, warmup ratio 0.03, batch size 8 with 2 accumulation steps, maximum 512 tokens per training example |
| Training target | The assistant’s SQL answer, using a chat template and completion-only masking |
| Export | The adapter is merged into the base weights, then converted with llama.cpp to GGUF v3, Q8_0. The file contains 494,032,768 parameters. |

## Input and output

The app sends the schema and question as one user message. The Modelfile supplies the system instruction and sets the temperature to zero. The response is SQL text. For example, the sales CSV has this prompt format.

```text
Schema:
CREATE TABLE sheet (region TEXT, quarter TEXT, revenue INTEGER, units INTEGER)

Question: Top 2 regions by total revenue
```

The intended query groups by region and sums all four quarters before ranking. In the release check, the model sorted individual records and returned the right two labels by coincidence. Examine filters, grouping and denominators before using a result for a decision.

## Evaluation and reproduction

The saved notebook run reports 48.3% execution match for the base model and 85.7% after tuning. The invalid-query rate went from 8.3% to 3.7%. These figures describe the 300 held-out dataset prompts at training precision. The split is by shuffled row. Similar schemas and question patterns can occur on both sides. Three short generated SQLite instances give limited coverage of ties, empty results and unseen values. The scoring function skips failed reference executions, including cases where no reference succeeds. [Original score file](../results.json) · [Evaluator code](../notebooks/askmyspreadsheet.ipynb)

A separate CPU run used the released GGUF, ChatML, temperature 0, a 160-token generation limit and the exact `sheet` schema used by the app. Of 30 questions, 28 queries executed on the corresponding CSV. A missing expense filter, grouping by date instead of month, and averaging revenue instead of dividing revenue by units all produced plausible-looking rows. This count measures execution only. On a strict comparison of ordered rows and projected values, none of the 30 attempts reproduced its full reference table. Extra columns, sort order and rounding also affect this strict comparison. Separate single-aggregate checks on sales returned the correct maximum revenue (178,400) and sum of units (12,010). Question wording, prompts, runtime and quantization can change results. [Recorded SQL and rows](../examples/gguf-run.json) · [Checked reference SQL and rows](../examples/questions.json)

To reproduce that CPU run, start in the repository root with the model file in `model/`. The Python binding may require a C++ build toolchain. The app itself uses Ollama for live local inference.

```sh
python -m pip install llama-cpp-python==0.3.16
python scripts/evaluate_examples.py model/askmysheet.gguf --output local-gguf-results.json
```

To train another adapter or repeat the original benchmark, open the notebook in a GPU environment and run the cells in order. Training and conversion download the base model, dataset and dependencies. The last cells export the model, its Modelfile, the score file and the browser app.

## Files and integrity

The release checkpoint is **531,068,032 bytes**. Its SHA-256 digest is listed in [SHA256SUMS.txt](SHA256SUMS.txt).

- macOS or Linux, from the `model` directory: `shasum -a 256 -c SHA256SUMS.txt`
- Windows PowerShell, from the `model` directory: `Get-FileHash .\askmysheet.gguf -Algorithm SHA256`

## Credits

- [Qwen model card](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct) and [configuration](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct/blob/main/config.json). The redistributed checkpoint includes Abhirami Kathirvel’s merged task-specific LoRA updates and Q8_0 conversion. The upstream model uses [Apache License 2.0](../licenses/Qwen-Apache-2.0.txt).
- [b-mc2/sql-create-context](https://huggingface.co/datasets/b-mc2/sql-create-context) provides question, schema and reference SQL triples derived from WikiSQL and Spider. The notebook downloads this dataset from its publisher.
- [sql.js](https://github.com/sql-js/sql.js) provides the SQLite WebAssembly engine bundled in the standalone HTML. [sql.js license](../licenses/sql.js-MIT.txt)
- The application and training notebook use the [MIT License](../LICENSE).
