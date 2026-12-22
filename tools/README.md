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
- The big flowages were too shallow on the flats (the 5 ft line hugs shore and was lost where the old sheet and GPS shoreline disagree). All five are retraced as of Dec 21 2026 and the `flat` notes are gone from levels.json. If another flowage needs it, add `flat:[app mean, DNR mean]` to its levels.json entry until it's fixed.
- Rice River Flowage: tools/rice/. seg2 splits each sheet into areas between lines, cls labels each area's depth band, build_w bends each sheet onto the GPS shoreline and merges, solve/fin interpolate with a flat-bottom shape matched to the DNR's printed depth-volume curve, chan re-runs the river channel. Mean 3.7 -> 8.0 ft.
- Nokomis, Bridge, Spirit, Willow: tools/flowages/. rt lines sheets up by section corners; labels reads the printed numbers; solveb splits areas and picks every area's 5 ft band from the numbers plus hand anchors in spec.py (narrow gaps in lines are split at the neck between anchors); mk bends and merges; dep interpolates to match the printed depth-volume curve; chan4 routes the river channel along the drawn river bed and rebuilds the caution zones. Full-pool mean: Nokomis 8.8 -> 11.8 (DNR 11.4), Bridge 5.2 -> 7.3 (7.7), Spirit 7.1 -> 10.5 (9.2 including two shallow upstream sheets outside our outline), Willow 5.2 -> 13.0 (10.3 over 6,306 ac; our outline is the drawn-down shoreline, 4,402 ac, and the volume below each 5 ft level from 10 ft down matches the DNR's within 2%).
- The DNR's GPS outline for Willow is the drawn-down shoreline, so depth there is not 0 at full pool.
- Deer Lake was retraced Dec 21 2026 (tools/deer/retrace.py): several depth lines in the south half had the wrong value, which turned the trough into a ridge. Mean depth 23.0 ft, DNR 23.1.
