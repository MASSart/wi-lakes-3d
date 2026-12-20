# Lake-building tools

Scripts used to turn DNR scanned lake maps into the app's depth grids (expects a work folder at /home/claude/work with pdf/, hydro/, img/, out/ subfolders).

1. `run.py georef <id>` – download the DNR map and shoreline, line the scan up with the shoreline (`init` in the lake's cfg gives a rough outline box for hard maps).
2. `bend.py <id>` – for old hand-drawn maps, bend the scan onto the true shoreline.
3. `run2.py tiles <id>` – numbered images of every depth line; `zoom.py` highlights chosen lines.
4. `setv.py` – record each line's printed depth (and pins/spot soundings) into `cfg/<id>.json`.
5. `run2.py make <id>` then `integrate.py <ids>` – build the grid, landings, dams, fish and clarity, and copy into the app.

`tomahawk_survey.json` lists every lake over 40 acres within 20 miles of Tomahawk and whether the DNR has a map for it.
