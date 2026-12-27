# AI judgment
- AI (Claude) wrote the pipeline, SQL and dashboard before seeing the dataset, so column names, the cost formula and city aliases were guesses.
- It was tested only on made-up data, which checks that the code runs, not that answers are right.
- TODO how I checked it (hand-check a few orders, row counts, one margin calculation).
- One place it was wrong: the first draft left out night store cost for city-weeks with no night orders. A warning in the made-up-data test exposed it; the cost is now spread over that city's other night orders.
