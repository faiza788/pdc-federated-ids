# Submission Guide

## Requirement checklist

| Requirement | File | Status |
| --- | --- | --- |
| Paper in PDF | `docs/base_paper.pdf` (download from https://www.mdpi.com/1999-5903/18/1/2/pdf) | Download and add |
| Implementation code and steps | `src/`, `run_experiments.py`, `run_improvement.py`, `docs/STEPS.md`, `README.md` | Done |
| Output files | `results/results_summary.csv`, `results/local_history.csv`, `results/improvement_summary.csv`, `results/figures/` | Done; add the 3-laptop CSVs |
| IEEE format submission | `report/PDC_Project_Report_IEEE.docx` and `.pdf` | Done; fill Table IV after the 3-laptop run |
| Improvement proposed | Weight compression: `src/compression.py`, report Section V-E, slides 11 and 12 | Done |
| Demo video | Record using the script below | To record |
| Slides | Slides artifact (download as PowerPoint or PDF from its Export menu) | Done; fill slide 13 after the 3-laptop run |

## Before recording: the 3-laptop run

1. All 3 laptops: install Python 3.11, download this repo, run `1_setup.bat`, install Tailscale and join the same Tailscale network.
2. Server laptop: allow port 8080 once (PowerShell as Administrator):
   `New-NetFirewallRule -DisplayName "Flower FL" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow`
3. Server: run `3_server.bat`, press Enter for fp32. Clients: run `4_client.bat`, enter the server's 100.x.x.x address and client number 0 or 1.
4. Repeat with `int8` on the server.
5. Copy `outputs/network_fp32_history.csv` and `outputs/network_int8_history.csv` into `results/`, and fill Table IV in the report and slide 13.

## Demo video script (about 5 minutes)

Record the screen with OBS Studio or the Windows Snipping Tool video mode. Keep each part short.

| Time | Show | Say |
| --- | --- | --- |
| 0:00-0:30 | Slide 1, then slide 3 | Who we are, the problem, and one line on how federated learning works. |
| 0:30-1:00 | GitHub repo page | Where the code is, and what we added: the measuring server, compression and scripts. |
| 1:00-2:00 | Double-click `2_run_experiments.bat`, then open `experiments_log.txt` | Phase 1 and 2: our accuracy next to the paper's numbers. |
| 2:00-3:30 | The 3-laptop run: server window plus a Zoom or WhatsApp screen share from the clients | Clients join over Tailscale from Pakistan; the server prints accuracy, round time and traffic every round. |
| 3:30-4:30 | Run again with `int8`, then compare the two server windows | Same accuracy, about 70% less traffic per round. |
| 4:30-5:00 | Slide 15 | The four findings and future work. |

Tips: zoom the terminal text to at least 16 pt, close other apps, and say each number out loud as it appears.
