# AI & Data Lab

**Ten working AI and data science tools in one Python app.**

Project edition by **Shreyjeetsinh Dodiya**. Each tool has its own Python module, JSON API, sample data and browser view. It runs on your own machine without an API key.

**[Hire me on Upwork](https://www.upwork.com/freelancers/~0174fc6747ced24bc1)** · **[LinkedIn](https://in.linkedin.com/in/shreyjeetsinh)** · **[GitHub](https://github.com/Shreyjeetsinh)**

![Demand forecast comparing predicted and actual sales](docs/images/demand.png)

`Python 3.12` `FastAPI` `scikit-learn` `SciPy` `NumPy` `SQLite` `JavaScript` `Docker` `GitHub Actions`

## What is inside

### AI engineering

| Tool | What it does | Code |
| --- | --- | --- |
| Document answers | Finds the passage that answers a question and shows its source | [library.py](projects/library.py) |
| Research briefs | Plans, searches your notes, writes a cited brief and checks the citations | [brief.py](projects/brief.py) |
| Crossing counter | Tracks bright objects in a clip and counts line crossings in each direction | [vision.py](projects/vision.py) |
| Order desk | Looks up an order and asks for confirmation before it requests a return | [support.py](projects/support.py) |
| Product matching | Ranks products from browsing history and descriptions, then tests the ranking | [match.py](projects/match.py) |

### Data science

| Tool | What it does | Code |
| --- | --- | --- |
| Demand forecast | Compares three models on past sales and plans the next period | [demand.py](projects/demand.py) |
| Churn drivers | Scores accounts and shows what pushed each score up or down (SHAP) | [churn.py](projects/churn.py) |
| Customer segments | Groups buyers by how recently, how often and how much they buy | [segments.py](projects/segments.py) |
| A/B test | Measures conversion lift and plans the size of the next test | [experiment.py](projects/experiment.py) |
| NSE backtest | Compares two trading rules with buy and hold on sample prices | [markets.py](projects/markets.py) |

By default, the document, brief and order tools use text matching and rules, not a language model. You can connect an OpenAI-compatible chat model in private mode. All sample data is made up.

<img src="docs/images/churn-mobile.png" alt="Churn drivers on a phone" width="280">

## Getting started

You need Python 3.12. The first run installs the packages.

**macOS or Linux**

```bash
sh start.command
```

**Windows**

```bat
start.bat
```

Then open [http://127.0.0.1:8175](http://127.0.0.1:8175/). Pick a tool, select **Change inputs** and run it with your own data. Press Ctrl+C to stop.

## Use it from the command line

Run these from an environment with `requirements.txt` installed.

```bash
python cli.py demand < examples/demand.json
python cli.py experiment --example
```

Or call the API while the app is running:

```bash
curl --fail-with-body -H 'X-Lab: 1' -H 'Content-Type: application/json' \
  --data-binary @examples/experiment.json http://127.0.0.1:8175/api/experiment
```

The crossing counter also reads a live grayscale stream through FFmpeg:

```bash
ffmpeg -loglevel error -i clip.mp4 -vf fps=8,scale=128:72 -pix_fmt gray -f rawvideo - \
  | python cli.py vision --stream --fps 8 --line 64
```

## Project structure

```text
projects/     one Python module per tool
web/          browser interface, no build step
examples/     sample input for each tool
tests/        Python and interface tests
docs/         methods, deployment guide and test record
server.py     FastAPI app, login, limits and request checks
catalog.py    tool names, forms and sample data
cli.py        command line runner
```

## Tests

You need Python 3.12 and Node 22 or later.

```bash
python -m unittest discover -s tests -v
sh tests/check.sh
```

GitHub Actions is set up to run both on every push and build the Docker image.

## Limits

- This is a demo for local use. Read the [deployment guide](docs/OPERATIONS.md) before putting it on a server.
- Scans need OCR before the document tools can read them.
- The crossing counter follows bright shapes. It does not recognise people or objects.
- The backtest is for learning only and places no trades.

[Methods and limits](docs/PROJECTS.md) covers each tool in detail, and the [test record](docs/VERIFICATION.md) lists what has and has not been checked.

## Credits

The ten project ideas follow the public portfolio of [Uttam Pipaliya](https://github.com/Uttampatel1). The project notes state that the code, interface and sample data here were written independently. [Methods and limits](docs/PROJECTS.md) links each original idea.
