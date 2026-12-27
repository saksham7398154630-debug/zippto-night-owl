# Zippto Night Owl
1. Unzip the dataset into `data/raw/`.
2. `pip install -r requirements.txt`
3. Edit `config.json`: the three costs (gross_margin_pct as a fraction), column names, file patterns, city aliases.
4. `python pipeline.py`, then `streamlit run app.py`.
5. Fill the TODOs in `docs/`.

## Verify before trusting numbers
- Order statuses and test-order markers: inspect the raw values.
- Unmarked timestamps are assumed IST. Check the hourly distribution.
- City names in outputs: add any leftover variants to `city_aliases`.
- Net revenue formula matches the cost sheet.
- Cities stored in the orders file are replaced by the store's city; count spelling variants there if present.

## Submit
Push to a new public GitHub repo (keep `outputs/orders_clean.parquet` if the data terms allow), deploy `app.py` on share.streamlit.io, export the report as PDF.
