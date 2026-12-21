# Lake-building tools

**After changing any app file, run `python3 tools/make_sw.py` before committing.** It rebuilds `sw.js` (never edit that by hand; edit `sw_template.js`). Skip it and phones will not get the update.

Scripts used to turn DNR scanned lake maps into the app's depth grids (expects a work folder at /home/claude/work with pdf/, hydro/, img/, out/ subfolders).

1. `run.py georef <id>` – download the DNR map and shoreline, line the scan up with the shoreline (`init` in the lake's cfg gives a rough outline box for hard maps).
2. `bend.py <id>` – for old hand-drawn maps, bend the scan onto the true shoreline.
3. `run2.py tiles <id>` – numbered images of every depth line; `zoom.py` highlights chosen lines.
4. `setv.py` – record each line's printed depth (and pins/spot soundings) into `cfg/<id>.json`.
5. `run2.py make <id>` then `integrate.py <ids>` – build the grid, landings, dams, fish and clarity, and copy into the app.

`tomahawk_survey.json` lists every lake over 40 acres within 20 miles of Tomahawk and whether the DNR has a map for it.

## Where we left off (Dec 20 2026)
- 42 lakes live (Prairie, Mercer and Julia added Dec 21 2026; Mercer needed an `init` box and merged shore lines split by distance from shore in mercer_fix.py). Not done: Tomahawk Lake (3 sheets; sheets 1 and 3 pinned by section corners in cfg/tomahawklake.json, sheet 2 has no clear corners), Squirrel and Katherine (multi-sheet), Carrol, Twin, Garth, Currie, Birch (georef + bend done, lines merged with weed-bed dots and shore hatching; needs hand splitting like Mercer), Swamp, Emma, Oneida, McCormick.
- Surveys: tomahawk_survey.json, minocqua_survey.json. Skip Lac du Flambeau reservation lakes (tribal rules).
- Each season: run stocking.py and regs.py to refresh stocking.json and regs.json; lakestats.py after adding lakes; channels.py for new river flowages.

## Water levels (Dec 21 2026)
- `levels.json` ties each WVIC lake to its dam gauge and the water elevation its DNR map was drawn at. Refresh `last` from the Weekly Reservoir Reports on wvic.com; the app also asks the live feed from the phone.
- Known problem: bottoms of the big flowages are too shallow on the flats. Mean depth, app vs the volume/area printed on the DNR map: Willow 5.2 vs 10.3, Nokomis 8.8 vs 11.4, Bridge 5.2 vs 7.7, Spirit 7.1 vs 9.2 (Deer matches, 23.2 vs 23.1). Cause: the 5 ft line hugs shore and was lost where the old sheet and GPS shoreline disagree, so the flats were filled as under 5 ft. When fixed, drop the matching `flat` entry in levels.json.
- Rice River Flowage was retraced this way (tools/rice/): seg2 splits each sheet into areas between lines, cls labels each area's depth band, build_w bends each sheet onto the GPS shoreline and merges, solve/fin interpolate with a flat-bottom shape matched to the DNR's printed depth-volume curve, chan re-runs the river channel. Mean depth 3.7 -> 8.0 ft (DNR 7.6 over a larger area). Do Nokomis, Willow, Spirit and Bridge the same way.
