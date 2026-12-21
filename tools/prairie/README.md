Prairie Lake (WBIC 1013000) from Bud Chippewa's sonar chart screenshots (north to south as p1..p5.jpg, not stored here).
fit4/fit5: pieces 2-5 as one continuous strip; fit6: piece 1 pinned to Lylas Road (OSM GPS) -> pl6.json (scale m/px, x, y on a 1 m canvas = DNR bbox - 60 m).
depth.py counts 1 ft lines in from shore using the chart's blue shading for up/down; surface.py fills a smooth bottom on the app grid; pins.py checks printed depths; final.py corrects to them, blends the seams and writes prairie.png/.json/_u.png.
