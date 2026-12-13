# 八八艦隊 読込検査

Blender 4.3.2 / headless

全ファイルで埋込長、境界、有限座標、索引、材質参照、原点、読込後の面数と面積を検査。寸法はゲーム単位（概算）。

|glTF|長×幅×総高|三角形|固定外観グループ|結果|
|---|---|---:|---|---|
|[amagi.gltf](amagi.gltf)|250×30×38.5|1288|hull, bridge, funnels, spars, deck-relief, boats|OK|
|[ataka.gltf](ataka.gltf)|68×11×11.3|924|hull, bridge, funnels, spars, houses, boats|OK|
|[jingei.gltf](jingei.gltf)|125×17×27.1|1232|hull, bridge, funnels, spars, houses, derricks, boats|OK|
|[kaga.gltf](kaga.gltf)|230×32×44.8|1316|hull, bridge, funnels, spars, deck-relief, boats|OK|
|[kamikaze.gltf](kamikaze.gltf)|100×10×16.7|1036|hull, bridge, funnels, spars, deck-relief, boats|OK|
|[kamoi.gltf](kamoi.gltf)|150×21×24.1|1064|hull, bridge, funnels, spars, houses, walkway, boats|OK|
|[kii.gltf](kii.gltf)|250×34×51.7|1400|hull, bridge, funnels, spars, deck-relief, boats|OK|
|[large-cruiser-plan.gltf](large-cruiser-plan.gltf)|185×18×27.6|1120|hull, bridge, funnels, spars, deck-relief, boats|OK|
|[medium-destroyer-plan.gltf](medium-destroyer-plan.gltf)|85×9×15.3|840|hull, bridge, funnels, spars, boats|OK|
|[minelayer-plan.gltf](minelayer-plan.gltf)|100×14×19.2|1036|hull, bridge, funnels, spars, houses, boats|OK|
|[minesweeper-1.gltf](minesweeper-1.gltf)|75×9×14.3|840|hull, bridge, funnels, spars, boats|OK|
|[nagato.gltf](nagato.gltf)|210×30×44.8|1400|hull, bridge, funnels, spars, deck-relief, boats|OK|
|[number-13.gltf](number-13.gltf)|270×36×57.9|1484|hull, bridge, funnels, spars, deck-relief, boats|OK|
|[repair-ship-plan.gltf](repair-ship-plan.gltf)|160×23×30.3|1232|hull, bridge, funnels, spars, houses, derricks, boats|OK|
|[sendai.gltf](sendai.gltf)|160×15×24.5|1232|hull, bridge, funnels, spars, deck-relief, boats|OK|
|[seta.gltf](seta.gltf)|55×8×8.2|840|hull, bridge, funnels, spars, houses, boats|OK|
|[shokaku-plan.gltf](shokaku-plan.gltf)|175×24×23.6|588|hull, gallery, flight-deck|OK|
|[submarine-plan.gltf](submarine-plan.gltf)|77×8×13.9|320|hull, sail|OK|
