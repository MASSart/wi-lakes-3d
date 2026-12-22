# WISice

Wisconsin ice fishing: 3D lake bottoms from DNR maps. (Formerly WI Lakes 3D.)

A phone web app for iPhone and Android (add it to your Home Screen from Safari on iPhone, or Chrome's ⋮ menu → Install app on Android) for ice fishing on Wisconsin lakes:

- **3D Bottom**: spin and zoom a 3D model of the lake bottom. Shorelines, 5 ft depth lines and shading are drawn per screen pixel, so they stay sharp when you zoom in. Shadows are worked out once per lake so spinning stays light on the phone, 10 ft lines are bolder, and the near bank is see-through so it never hides the bottom. The 3D shape is lightly smoothed for display; tapped and GPS depths still read the map itself.
- **Depth Map**: color depth map with 5 ft lines; tap to read the depth, GPS dot shows where you are.
- **Ice**: estimated ice thickness from recent weather (modified Stefan equation, USACE coefficients), caution zones for current, and a way to calibrate with your own drilled measurement. **An estimate only — always drill and check.**
- **Best lakes for a fish**: on the Fish tab, pick a species and get the top 5 lakes, ranked by DNR abundance, how much of each lake sits at that fish's winter depths, drop-offs vs flats, and (with 📍 Me on) distance. Tap Open to jump to a lake.
- **Stocking history**: the Fish tab lists the DNR's stocking records for each lake (year, species, size, number). Lakes stocked with your fish in the last 6 years get a boost in the Best-lakes ranking. Refresh with `tools/stocking.py`.
- **Regulations**: the Fish tab shows each lake's DNR seasons and limits, marked open or closed for today (musky is closed once there's ice), plus winterkill warnings. The Best-lakes ranking drops lakes with a closed season or winterkill history. Regulations were checked Dec 20 2026; refresh `regs.json` each season.
- **Where am I**: tap 📍 Me and a panel on every tab shows the depth under you, whether you're on a drop-off, getting deeper or shallower as you walk, the estimated ice at your spot, caution zones, and how far you are from the nearest landing. If you're on a different lake it offers to switch. Tap the panel to shrink it.
- **Fish under you and a better spot nearby**: with 📍 Me on, the panel rates each of the lake's fish at your spot (likely / good / fair / low, compared with the rest of the lake right now). Tap a fish to target it and the panel gives the distance and direction to a better spot within 1,000 ft, starred on the Depth Map and Fish map. It only offers a spot when the whole straight walk is at least 4 in by the low-end ice estimate, over surveyed water, and clear of the caution zones, old river channel and dams. Closed-season fish are never targeted, and it pauses when the saved weather is more than 3 days old. The "Better spot nearby" button in the panel turns it on or off, and the phone remembers the choice. **An estimate only — always drill and check.**
- **Breadcrumb trail**: off until you tap **👣 Trail** (3D Bottom, Depth Map, or the 📍 Me panel). It records your path and draws it on the Depth Map and Fish map with a flag at the start. **Take me back** leads you along the same path, with distance left, an arrow relative to the way you're moving, and a warning (buzz on Android) if you drift more than about 65 ft off. Loops are only cut where the trail really meets itself. The trail is kept on the phone only, survives the app closing, and is dropped after a day. **It can't record while the screen is locked or another app is open** (a web app limit), so the app keeps the screen awake and marks missed stretches as dotted gaps. Ice can change after you walked it: keep checking.
- **Water level**: on the dam-controlled flowages run by Wisconsin Valley Improvement Co. (Nokomis, Rice River, Bridge, Deer, Spirit, Willow and the Minocqua chain) every depth is shifted to the current water level. The app asks the operator's live feed and falls back to the weekly report saved in `levels.json`. On any lake, a depth measured in a drilled hole can set the correction (About tab).
- **Proximity warnings**: with 📍 Me on, the panel warns (and Android phones buzz) when you're within about 200 ft of the old river channel or a caution zone, when you're on one, and within about 400 ft of a dam. Rough GPS widens the warning distance.
- **River channel**: on the 6 river flowages the old river channel is drawn as a pink dashed line on the depth, fish and ice maps and as a pink band on top of the water in 3D with arrows running downstream (direction checked against the DNR stream layer and the dams; `channel.down` in each lake's json). The arrows move for 12 seconds after a touch, then hold still to save battery; they show direction, not speed (a "River channel" switch on every view hides it everywhere; it always comes back on when you change lakes or reopen the app, and the thin-ice warnings stay on either way). Tapping on it or standing on it says so.
- **River flow**: on the 6 river flowages the Ice tab shows live flow from the USGS gauges (Wisconsin River at Merrill; Spirit River at Spirit Falls when not ice-affected) against the normal range for the date. Above-normal flow shades the channel and current areas thinner.
- **Ice map**: estimated ice thickness across the whole lake, colored by safety band, with a slider to step day by day from freeze-up into the 7-day forecast. Deep water starts later, current and dam areas grow slower.
- **Fish**: the fish the DNR lists for each lake, and a live map of where each species is most likely to be right now (depth, drop-offs vs flats, sun height, cloud, pressure trend, days of ice). Drag the time slider to see them move through the day. A habitat model to pick where to drill first, not a fish finder.
- **Lake type**: the DNR's hydrologic type (spring, seepage, drainage or drained) on the About tab.
- **Landings & dams**: DNR public boat landings and the dam on each lake, on the Depth Map and Fish maps. Tap one for details; the About tab lists them with directions.
- **Live bait**: for each fish, which live baits work, how to rig them and what the bite looks like.
- **Works with no signal**: every lake is saved on the phone, saved files open instantly without waiting on the network, and an update only takes over once it has fully downloaded. The About tab says whether the phone is ready.

## Lakes
| Lake | DNR survey | Acres (DNR / model) | Max depth (DNR / model) |
|---|---|---|---|
| Lake Nokomis | 1974, 5 sheets (retraced Dec 21 2026) | 2,274 / 2,286 | 33 / 31 ft |
| Lake Mohawksin | 1969, 3 sheets | 1,515 / 1,686* | 25 / 23 ft |
| Spirit River Flowage | 1982, 6 sheets, first 4 used (retraced Dec 21 2026) | 1,220 / 1,221 | 25 / 25 ft |
| Bridge Lake | 1971, 1 sheet (retraced Dec 21 2026, false holes in the south bay removed) | 419 / 424 | 15 / 15 ft |
| Crystal Lake | 1974, 1 sheet | 105 / 106 | 22 / 22 ft |
| Halfmoon Lake | 1972, 1 sheet | 102 / 104 | 14 / 14 ft |
| Lake Clara | 1939, 1 sheet | 84 / 84 | 37 / 37 ft |
| Deer Lake | 1977, 1 sheet (retraced Dec 21 2026) | 150 / 151 | 62 / 62 ft |
| Manson Lake | 1939, 1 sheet | 236 / 238 | 54 / 54 ft |
| Crescent Lake | 1975, 1 sheet | 616 / 625 | 32 / 32 ft |
| Squash Lake | 1975, 1 sheet | 398 / 404 | 74 / 70 ft |
| Seven Island Lake | 1972, 1 sheet | 132 / 135 | 31 / 30 ft |
| Bearskin Lake | 1969, 1 sheet | 403 / 409 | 26 / 25 ft |
| Little Bearskin Lake | 1969, 1 sheet | 184 / 187 | 27 / 27 ft |
| Lake Pesobic | 1968, 1 sheet | 147 / 147 | 11 / 10 ft |
| McNaughton Lake | 1970, 1 sheet | 121 / 123 | 9 / 9 ft |
| Virgin Lake | 1968, 1 sheet | 38 / 39 | 30 / 30 ft |
| Pine Lake | 1969, 1 sheet | 132 / 133 | 17 / 17 ft |
| Wood Lake | 1969, 1 sheet | 62 / 63 | 33 / 33 ft |
| Jersey City Flowage | 1971, 2 sheets | 423 / 436 | 20 / 15 ft |
| Rice River Flowage | 1974, 3 sheets (retraced Dec 21 2026) | 764 / 769 | 26 / 25 ft |
| Muskellunge Lake | 1938, 1 sheet | 160 / 162 | 26 / 26 ft |
| Silver Lake | 1940, 1 sheet | 80 / 80 | 39 / 38 ft |
| Clear Lake | 1941, 1 sheet | 259 / 260 | 45 / 45 ft |
| Willow Flowage | 1983, 4 sheets (retraced Dec 21 2026) | 4,217 / 4,402 | 30 / 30 ft |
| East Horsehead Lake | 1941, 1 sheet | 191 / 195 | 27 / 27 ft |
| West Horsehead Lake | 1941, 1 sheet | 145 / 148 | 23 / 23 ft |
| Washburn Lake | 1940, 1 sheet | 85 / 86 | 27 / 27 ft |
| Minocqua Lake | 1972, 1 sheet | 1,339 / 1,375 | 60 / 55 ft |
| Mid Lake | 1976, 1 sheet | 221 / 225 | 12 / 12 ft |
| Big Arbor Vitae Lake | 1971, 1 sheet | 1,070 / 1,094 | 41 / 40 ft |
| Booth Lake | 1941, 1 sheet | 204 / 209 | 34 / 30 ft |
| Madeline Lake | 1969, 1 sheet | 172 / 175 | 17 / 17 ft |
| Kawaguesaga Lake | 1972, 1 sheet | 700 / 714 | 44 / 40 ft |
| Little Tomahawk Lake | 1971, 1 sheet | 163 / 166 | 48 / 45 ft |
| Blue Lake | 1972, 1 sheet | 441 / 450 | 49 / 45 ft |
| Gunlock Lake | 1970, 1 sheet | 264 / 271 | 26 / 26 ft |
| Little Arbor Vitae Lake | 1976, 1 sheet | 480 / 552 | 32 / 30 ft |
| Prairie Lake | Bud Chippewa sonar chart (no DNR map) | 59 / 60 | 10 / 12 ft |
| Mercer Lake | 1974, 1 sheet | 255 / 260 | 23 / 23 ft |
| Lake Julia | 1938, 1 sheet | 241 / 244 | 19 / 19 ft |

Lake Alice: built from the Lake Alice Association's depth chart (1 ft lines), lined up to the GPS positions of the DNR boat landings and checked against the DNR shoreline. About 180 acres at the far east end weren't on the chart and are hatched as rough estimates.

Prairie Lake (Oneida County): the DNR has no depth map for it. Built from Bud Chippewa's sonar depth chart (1 ft lines, 5 screenshots), lined up to the DNR shoreline and the GPS position of Lylas Road at the north tip, with every printed depth checked (within 0.3 ft on average). About 7 acres the chart didn't reach (a stretch below the north tip and a thin strip along the east shore) are hatched as rough estimates.

\*Model includes connected backwaters mapped on the DNR sheets.

## How the depths were made
The 1938–41 hand-drawn WPA maps (Muskellunge, Silver, Clear and others) were lined up by matching the whole lake shape drawn on the map to the GPS outline, then gently bent so the old shoreline lands on today's.

Multi-sheet flowages (Jersey City, Rice River, Willow) were lined up using the section corners printed on the DNR sheets, matched to their GPS positions in the DNR's Public Land Survey section layer, so every sheet lands in its true place.

Lakes added Dec 20 2026 (Bridge, Crystal, Deer, Halfmoon, Clara, Manson): the scanned DNR map was lined up to the DNR shoreline automatically (and, for the 1939 WPA maps of Lake Clara and Manson Lake, gently bent to it, since those hand-drawn maps are stretched in places). Each printed depth line was then given its printed value, and the bottom between lines was filled with a smooth surface. Spot soundings on the maps (like "X 14'") set the deepest points. For the bigger lakes with many tightly packed lines (Crescent, Squash, Seven Island, Bearskin, Little Bearskin, Pesobic), line values were assigned by counting lines in from the shore and checked against the printed labels, so small areas may be off by one line (5 ft).

DNR scanned lake survey maps were lined up to the DNR 1:24,000 hydrography shoreline (true size and position), the depth lines were traced and read at their printed values, and the bottom between lines was interpolated. Expect ±2–3 ft between lines. Not for navigation.

## Hosting
Serve the folder with GitHub Pages (Settings → Pages → Deploy from branch `main`, folder `/`). Location, offline mode and the live weather need a real https address like GitHub Pages.

## Data files
`<lake>.png` – depth grid (grayscale value / 5 = feet, 255 = land); `data/<lake>.json` – georeferencing (EPSG:3857 origin + pixel size) and facts; `_c.png` caution zones; `fish.json` DNR fish lists and assumed weed depth per lake; `_u.png` areas not covered by the DNR sheets; `landmarks.json` boat landings and dams (lat/lon) per lake.
