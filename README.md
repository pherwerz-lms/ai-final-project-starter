# Starter for the AI engineering final project

Clone this **beside** your own repository, not inside it.

## `template/`: copy it into your repository

| File | What it is |
| --- | --- |
| `.gitignore`, `.env.example` | Copy them first. They keep your key out of Git |
| `pyproject.toml` | Python 3.13, FastAPI and the development tools. Change the name, and keep the line of your vendor |
| `.github/workflows/checks.yml` | Tests and evaluation on every pull request |
| `product/replay.py` | Records replies of a live model, and plays them back. You need not change it |

## `tools/`: copy the folder too

They need nothing but Python 3.13. Run all of them in the main folder of your repository.

| Script | When | What it does |
| --- | --- | --- |
| `check_core.py` | milestone 2 | Asks your running product the 15 questions of the proposal |
| `plant.py` | milestone 3 | Plants the fault that your evaluation must catch |
| `check_plan.py` | milestone 4 | Reads the plan of Terraform before anything is built |
| `send_requests.py` | milestone 4 | Sends 50 questions to the deployed function, and saves the traces |
| `leftovers.sh` | milestone 4 | Counts what is left after `destroy` |
| `handin.py` | milestone 5 | Makes the folder `handin/` for the course page |

The scripts were tried on Linux only. On Windows, use WSL 2, as in the Linux course.

## Licence

The code and the invented data in this repository are under the MIT licence: see `LICENSE`. You may copy, change and publish them, as long as the notice stays.
