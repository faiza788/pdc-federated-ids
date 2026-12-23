# Submission Guide

## Requirement checklist

| Requirement | File | Status |
| --- | --- | --- |
| Paper in PDF | `docs/base_paper.pdf` (download from https://www.mdpi.com/1999-5903/18/1/2/pdf) | Download and add |
| Implementation code and steps | `src/`, `run_experiments.py`, `run_improvement.py`, `docs/STEPS.md`, `README.md` | Done |
| Output files | `results/results_summary.csv`, `results/local_history.csv`, `results/improvement_summary.csv`, `results/figures/` | Done, including `results/network_fp32_history.csv` and `results/network_int8_history.csv` |
| IEEE format submission | `report/PDC_Project_Report_IEEE.docx` and `.pdf` | Done, Table IV filled with the 2-laptop results |
| Improvement proposed | Weight compression: `src/compression.py`, report Section V-E, slides 11 and 12 | Done |
| Demo video | Record using the script below | To record |
| Slides | Slides artifact (download as PowerPoint or PDF from its Export menu) | Done, slide 13 filled with the 2-laptop results |

## The 2-laptop run (done on 23 Dec 2026)

1. Both laptops on the same Wi-Fi. Both have this repo and have run `1_setup.bat`.
2. Laptop 1: run `3_server.bat`, press Enter for fp32. Use the Wi-Fi IPv4 address it shows (ignore VMware addresses such as 192.168.220.1).
3. Laptop 2: run `4_client.bat` with client number 0, then run it again in a second window with client number 1.
4. Repeat with `int8` on the server.
5. Results: fp32 0.9877 accuracy, 113.4 KB per round; int8 0.9879 accuracy, 35.9 KB per round (68% less).

## Demo video script (about 5 minutes)

Record the screen with OBS Studio or the Windows Snipping Tool video mode. Keep each part short.

| Time | Show | Say |
| --- | --- | --- |
| 0:00-0:30 | Slide 1, then slide 3 | Who we are, the problem, and one line on how federated learning works. |
| 0:30-1:00 | GitHub repo page | Where the code is, and what we added: the measuring server, compression and scripts. |
| 1:00-2:00 | Double-click `2_run_experiments.bat`, then open `experiments_log.txt` | Phase 1 and 2: our accuracy next to the paper's numbers. |
| 2:00-3:30 | The 2-laptop run: server window on laptop 1, two client windows on laptop 2 | Clients join over Wi-Fi; the server prints accuracy, round time and traffic every round. |
| 3:30-4:30 | Run again with `int8`, then compare the two server windows | Same accuracy, about 70% less traffic per round. |
| 4:30-5:00 | Slide 15 | The four findings and future work. |

Tips: zoom the terminal text to at least 16 pt, close other apps, and say each number out loud as it appears.
