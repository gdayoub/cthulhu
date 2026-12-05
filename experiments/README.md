# Earlier experiments

The research started with a fictional Northbridge Terminal report packet. Several messages repeated the same count, so tallying every report could overweight one source. That motivated checking where a stadium bulletin came from and whether it was newer than the information already on the board.

- **Northbridge** includes the original and repeated-message input packets, recorded counting and source-aware results for both, and the earlier four-case live comparison. [Packets and results](northbridge)
- **Paired repetition** is the earlier 20-case rules benchmark. Counting was right on 13 of 20 cases and changed its answer on all four eligible pairs. Source-aware counting was right on 16 of 20 and changed its answer on none of the four eligible pairs. [Metrics](paired-repetition.csv) · [Full aggregate](paired-repetition.json)

These scores measure report interpretation on different inputs. The [football results](../beaver_runs/football/scores.json) measure the location board and gate-to-destination plans.
