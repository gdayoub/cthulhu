# CTHULHU
### Beaver Stadium gate drill · George Dayoub and Atharv Madne · CMPSC 448

**Can a staff message change a stadium’s exit plan without overbooking the next gate or the building beyond it?** Follow one section on the football map, send a simulated radio message, and see the route update on both maps.

[58-second live recording](report/Football-demo.mp4) · [Final report (PDF)](report/REPORT.pdf) · [In-person demo guide](report/DEMO.md)

![Gate B closes. The previous path is dashed red. Section WB’s new path through Gate E to Ag Arena is solid teal.](report/football-maps-1.png)

## Try the map without model weights

Use Python 3.12. In this repository on Windows, run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS or Linux, use `python3.12 -m venv .venv` and replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`. Open the local URL Streamlit prints. Choose **Saved runs → 1 · Gate B closes** to open the first recorded review. Choose **3 · Reception fills up** to see why an open Gate C loses its assignment. Both replays use the original model responses.

## Run it live

On the prepared Windows laptop, run `.\Present.cmd`. It starts or reuses llama.cpp with **Qwen3.8-27B-UD-Q4_K_M.gguf**. On another Windows computer with the same model and a compatible llama.cpp installation, set `CTHULHU_LLAMA_SERVER` to the absolute path of `llama-server.exe` and `CTHULHU_GGUF` to the GGUF. Open the URL printed by the launcher. The model server listens on port 9931 and serves the OpenAI-compatible API. Model weights are external to this repository.

Start on yellow **Section WB**. Click **Send to agents** as each message appears. The live map keeps the previous assignment visible during the review. This is the route seen in the recorded run:

| Update | WB’s gate | After exiting |
|---|---|---|
| Opening roster | B | Bryce Jordan Center |
| Gate B closes | E | Ag Arena |
| Gate E fills up | C | IM Building |
| IM Building fills up | F | Multi-Sport Indoor Facility |

Click the supervisor’s quote to see RAVEN’s extraction and OMEN’s review. **Why this route?** shows which pair failed and why. **Write your own message** accepts a new closure or capacity in plain English.

## Where the work happens

| Step | Implementation |
|---|---|
| RAVEN extracts the status and exact quote. OMEN receives the original message and RAVEN’s findings to audit the result. | [Agent prompts and validation](cthulhu/football_agents.py) · [Model HTTP client](cthulhu/llm.py) |
| Python checks source authority and time, then allocates one slot at a gate and one at its receiving site for every section group. | [Allocation](cthulhu/football.py) |
| Streamlit keeps the map visible while the agents work. Both maps redraw from the completed assignment. | [Session state](cthulhu/football_view.py) · [Map renderer](ui/stadium.js) |

## Measured results

All three methods received the same prior board and the same seven reports. A correct board requires all statuses and limits to match. A correct plan requires all section assignments to match the answer key.

| Method | Exact boards | Exact plans | Model calls | Total time |
|---|---:|---:|---:|---:|
| Counting rules | 4/7 | 5/7 | 0 | 0.035 s |
| Single Qwen | 7/7 | 7/7 | 7 | 45.0 s |
| Two agents | 7/7 | 7/7 | 14 | 89.0 s |

Each method left zero locations unconfirmed and held zero groups on these seven inputs. The second reader provided a visible audit and matched the accuracy of the single-call model in this set. [Score file](beaver_runs/football/scores.json) · [Recorded benchmark calls](beaver_runs/football/benchmarks) · [Earlier Northbridge and repetition experiments](experiments/README.md)

With the project interpreter active, run `python -m cthulhu.football_trace --step 1 --json` to inspect a saved review. `python -m cthulhu.football_eval --methods vote` reruns the counting baseline offline. Run the same module without `--methods vote` for the full three-method evaluation on the prepared local model. New evaluation records go to the local state folder unless you provide `--output`. On Windows that folder defaults to `%LOCALAPPDATA%\CTHULHU\football-v1`.

For local verification, install `requirements-dev.txt` and run `python -m pytest -q`. With Chrome installed, `python tests/football_offline_browser.py` starts a fresh app and checks all 103 sections and replay while blocking connections to the model server.

## Map sources

The drill uses section labels and colors from Penn State Athletics and a local campus map derived from OpenStreetMap. Indoor routes are schematic and each mapped area represents one simulated group. Messages, capacities and alternate assignments are fictional. [Penn State Athletics stadium guide](https://gopsusports.com/beaver-stadium-a-z-guide) · [Campus data attribution](data/README.md)
