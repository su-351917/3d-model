# ソ連海軍の代表艦と構想案

右手系、Y上、+Z艦首。原点は浮上時の水線中央。数値はゲーム内の外接範囲（概寸、m）。
各ファイルは色付き単一メッシュ。船体、上甲板、艦橋、煙突、マスト、固定の凸部、潜水艦のセイルなどを抽象化。内部・可動部・機能設定なし。

* commissioned は就役した艦・級の代表。戦時中の特定の改装状態や塗装を再現していない。
* unfinished-if は起工後に未成となった艦の架空の完成姿。実際の建造進捗を表すものではない。
* planned-if は計画段階の構想。Project 24 は複数案のうち特定の案や艦名を採用していない。
* 外形の差はゲームで見分けるための創作。煙突や楼の形状、配置、配色に史実の裏付けはない。大型巡洋艦は巡洋戦艦とも表記される。

| 艦・級（計画番号） | 区分 | 長 × 幅 × 全高 | 造形の目印 |
|---|---|---|---|
| [ソビエツキー・ソユーズ（23）戦艦](unfinished-if/sovetsky-soyuz-23.gltf) | unfinished-if | 270.0 × 39.0 × 56.4 | 広い甲板と太い二本煙突 |
| [クロンシュタット（69）大型巡洋艦](unfinished-if/kronshtadt-69.gltf) | unfinished-if | 250.0 × 31.0 × 46.6 | 低めの艦橋と寄せた二本煙突 |
| [スターリングラード（82）大型巡洋艦・戦後](unfinished-if/stalingrad-82.gltf) | unfinished-if | 275.0 × 33.0 × 53.8 | 細長い船体と高い塔、離れた煙突 |
| [Project 24 戦艦構想](planned-if/project-24.gltf) | planned-if | 290.0 × 43.0 × 67.2 | 幅広の船体と集合煙突に見立てた中央の大きな塊 |
| [マラート（ガングート級）戦艦](commissioned/marat-gangut.gltf) | commissioned | 185.0 × 28.0 × 37.6 | 前後に分かれた楼と平たい中央甲板 |
| [キーロフ（26）巡洋艦](commissioned/kirov-26.gltf) | commissioned | 190.0 × 18.0 × 34.9 | 細い塔と左右に張る艦橋翼 |
| [マクシム・ゴーリキー（26-bis）巡洋艦](commissioned/maxim-gorky-26-bis.gltf) | commissioned | 190.0 × 18.0 × 37.6 | 幅のある段状艦橋 |
| [チャパエフ（68K）軽巡洋艦・戦後竣工](commissioned/chapayev-68k.gltf) | commissioned | 200.0 × 20.0 × 37.6 | 前後の高い甲板と中央寄りの煙突 |
| [レニングラード（1）嚮導駆逐艦](commissioned/leningrad-1.gltf) | commissioned | 130.0 × 12.0 × 23.3 | 尖った艦尾と高い前楼 |
| [ミンスク（38）レニングラード級嚮導駆逐艦](commissioned/minsk-38.gltf) | commissioned | 130.0 × 12.0 × 21.5 | 広い艦尾と低い前楼 |
| [タシュケント 嚮導駆逐艦](commissioned/tashkent.gltf) | commissioned | 140.0 × 14.0 × 26.8 | 青みの強い舷側と後傾した煙突 |
| [グネフヌイ（7）駆逐艦](commissioned/gnevny-7.gltf) | commissioned | 110.0 × 11.0 × 20.4 | 単煙突 |
| [ソオブラジーテリヌイ（7U）駆逐艦](commissioned/soobrazitelny-7u.gltf) | commissioned | 112.0 × 11.0 × 20.4 | 二本煙突と後部の小楼 |
| [シチューカ級 潜水艦](commissioned/shchuka-class.gltf) | commissioned | 58.0 × 7.4 × 8.7 | 短いセイルと丸い船首 |
| [S級 潜水艦](commissioned/s-class.gltf) | commissioned | 78.0 × 8.7 × 11.2 | 前寄りの二段セイル |
| [K級 潜水艦](commissioned/k-class.gltf) | commissioned | 98.0 × 9.9 × 14.1 | 長い上甲板と高いセイル |

## 艦名・分類・時期の照合先

[戦艦](https://en.wikipedia.org/wiki/List_of_battleships_of_Russia_and_the_Soviet_Union)・[計画番号](https://en.wikipedia.org/wiki/List_of_ships_of_Russia_by_project_number)・[未成艦](https://russia-history.narod.ru/sovships.htm)・[戦後計画](https://cnrs-scrn.org/northern_mariner/vol07/tnm_7_3_51-61.pdf)・[キーロフ級](https://en.wikipedia.org/wiki/Kirov-class_cruiser)・[68K](https://www.kchf.ru/eng/ship/cruisers/kuybyshev.htm)・[嚮導駆逐艦](https://en.wikipedia.org/wiki/Leningrad-class_destroyer)・[潜水艦](https://uboat.net/allies/warships/types.html?navy=USSR&type=Submarine)

## 再生成・検査

このフォルダで `python3 generate.py`、次に `blender -b --factory-startup --python-exit-code 1 -P verify.py` を実行。結果は [validation.md](validation.md) に出力。ゲームエンジン内での表示や衝突判定は未確認。
