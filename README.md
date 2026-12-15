# Kenya Agriculture Spatial Intelligence Dashboard

A Streamlit prototype built from the supplied county-level agriculture files.

## Included data
- `data/food_crops_2024_2025.csv`
- `data/livestock_and_hives.csv`
- `data/kenya_counties.geojson` (extracted from `Kenya County.zip`)

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the dashboard:

   ```bash
   streamlit run app.py
   ```

## Deploy
Push the complete folder to a GitHub repository and deploy it using Streamlit Community Cloud. Set the main file path to `app.py`.

## Data handling notes
- The two CSV tables each contain 47 county records.
- County names are matched to the county GeoJSON after trimming whitespace and normalizing case.
- Numeric strings with comma separators are converted to numbers; `Ha`, `T`, and `Tons` suffixes are stripped.
- `.` and blank cells are preserved as missing values rather than converted to zero.
- Crop indicators include maize, beans and Irish potato area and production for 2024 and 2025.
- The livestock and beehive table does not state a reference year in the supplied file; the dashboard therefore does not assign one.

## Important validation
The source CSV labels for beans area are retained as supplied, including the 2025 heading `Area in Ha Under Beans Production in 2025`. Confirm this label and the units with the data owner before formal release. Also validate the livestock and hive indicator definitions and reference period.
