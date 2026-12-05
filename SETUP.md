# Run CTHULHU locally

## Replay a saved run

From the repo folder, use Python 3.12. In Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS or Linux, use `python3.12 -m venv .venv` and `.venv/bin/python` in the last two commands.

Open the URL Streamlit prints. Click **Saved runs → Gate B closes**. Replay works without model weights.

## Send a live update

On the prepared Windows laptop, open **Present.cmd** and click **Send to agents**. The launcher starts or reuses local Qwen. To submit your own text, click **Write your own message**.

<details>
<summary>Set up Qwen on another Windows computer</summary>

Install llama.cpp and obtain `Qwen3.8-27B-UD-Q4_K_M.gguf`. Set `CTHULHU_LLAMA_SERVER` to the full path to `llama-server.exe` and `CTHULHU_GGUF` to the full path to the GGUF. Then open **Present.cmd**. The launcher expects the model on port 9931.

</details>

## Verify the results

With the project’s Python environment active:

| What to check | Command |
|---|---|
| Inspect a recorded model review | `python -m cthulhu.football_trace --step 1 --json` |
| Rerun the counting baseline offline | `python -m cthulhu.football_eval --methods vote` |
| Rerun all three methods with local Qwen | `python -m cthulhu.football_eval` |

Use `--output` to choose where to save new evaluation results. The Windows default is under `%LOCALAPPDATA%\CTHULHU\football-v1`.

For tests, install `requirements-dev.txt` and run `python -m pytest -q`. With Chrome installed, `python tests/football_offline_browser.py` checks all 103 map areas and saved replay with model connections blocked.
